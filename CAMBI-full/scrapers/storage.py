"""
SQLite storage for scraped data with deduplication.

Lightweight local store for the scraper process. Production Postgres
sync handled separately via the Celery tasks layer.

Tables:
- scrape_runs: per-run metadata (competitor, source, status, timestamps)
- scrape_items: individual scraped items with content hash for dedup
- scrape_stats: aggregated daily stats for monitoring
"""

import hashlib
import json
import logging
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from .models import ScrapeResult

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS scrape_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    competitor TEXT NOT NULL,
    source TEXT NOT NULL,
    status TEXT NOT NULL,
    item_count INTEGER DEFAULT 0,
    error TEXT,
    duration_ms REAL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS scrape_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    competitor TEXT NOT NULL,
    source TEXT NOT NULL,
    item_type TEXT NOT NULL,
    item_data TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (run_id) REFERENCES scrape_runs(id)
);

CREATE INDEX IF NOT EXISTS idx_scrape_items_hash ON scrape_items(content_hash);
CREATE INDEX IF NOT EXISTS idx_scrape_items_competitor ON scrape_items(competitor, source);
CREATE INDEX IF NOT EXISTS idx_scrape_items_created ON scrape_items(created_at);

CREATE TABLE IF NOT EXISTS scrape_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    source TEXT NOT NULL,
    total_runs INTEGER DEFAULT 0,
    successful_runs INTEGER DEFAULT 0,
    failed_runs INTEGER DEFAULT 0,
    total_items INTEGER DEFAULT 0,
    duplicates_dropped INTEGER DEFAULT 0,
    avg_duration_ms REAL DEFAULT 0,
    UNIQUE(date, source)
);
"""


class ScrapeStorage:
    """SQLite-backed storage for scrape results."""

    def __init__(self, db_path: str = "scrapes.db"):
        self.db_path = Path(db_path)
        self._conn: Optional[sqlite3.Connection] = None
        self._init_db()

    def _init_db(self):
        self._conn = sqlite3.connect(str(self.db_path))
        self._conn.row_factory = sqlite3.Row
        self._conn.executescript(SCHEMA)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.commit()

    async def store(self, competitor: str, result: ScrapeResult) -> int:
        """Store a scrape result and return the run_id."""
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO scrape_runs (competitor, source, status, item_count, error, duration_ms) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                competitor,
                result.source,
                result.status.value,
                result.item_count,
                result.error,
                result.duration_ms,
            ),
        )
        run_id = cur.lastrowid

        items_inserted = 0
        for item in result.items:
            item_data = item.model_dump() if hasattr(item, "model_dump") else str(item)
            content_hash = hashlib.sha256(
                json.dumps(item_data, sort_keys=True, default=str).encode()
            ).hexdigest()

            # Check for existing hash (cross-run dedup)
            existing = cur.execute(
                "SELECT 1 FROM scrape_items WHERE content_hash = ?",
                (content_hash,),
            ).fetchone()

            if existing:
                continue

            item_type = type(item).__name__
            cur.execute(
                "INSERT INTO scrape_items (run_id, competitor, source, item_type, item_data, content_hash) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (run_id, competitor, result.source, item_type, json.dumps(item_data, default=str), content_hash),
            )
            items_inserted += 1

        self._conn.commit()
        logger.debug(f"Stored run {run_id}: {items_inserted}/{result.item_count} new items")
        return run_id

    async def store_daily_stats(self, date_str: str, source: str, stats: dict):
        """Upsert daily aggregate stats."""
        self._conn.execute(
            "INSERT INTO scrape_stats (date, source, total_runs, successful_runs, failed_runs, total_items, duplicates_dropped, avg_duration_ms) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?) "
            "ON CONFLICT(date, source) DO UPDATE SET "
            "total_runs=excluded.total_runs, successful_runs=excluded.successful_runs, "
            "failed_runs=excluded.failed_runs, total_items=excluded.total_items, "
            "duplicates_dropped=excluded.duplicates_dropped, avg_duration_ms=excluded.avg_duration_ms",
            (
                date_str,
                source,
                stats.get("total", 0),
                stats.get("success", 0),
                stats.get("failed", 0),
                stats.get("items", 0),
                stats.get("duplicates", 0),
                stats.get("avg_duration_ms", 0),
            ),
        )
        self._conn.commit()

    def get_competitor_count(self, days: int = 1) -> int:
        """Count unique competitors scraped in the last N days."""
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        row = self._conn.execute(
            "SELECT COUNT(DISTINCT competitor) FROM scrape_runs WHERE created_at >= ?",
            (cutoff,),
        ).fetchone()
        return row[0] if row else 0

    def get_item_count(self, days: int = 1) -> int:
        """Count total items stored in the last N days."""
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        row = self._conn.execute(
            "SELECT COUNT(*) FROM scrape_items WHERE created_at >= ?",
            (cutoff,),
        ).fetchone()
        return row[0] if row else 0

    def get_data_loss_rate(self, days: int = 1) -> float:
        """Calculate data loss rate (failed / total runs)."""
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        row = self._conn.execute(
            "SELECT COUNT(*) as total, "
            "SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed "
            "FROM scrape_runs WHERE created_at >= ?",
            (cutoff,),
        ).fetchone()
        if not row or row["total"] == 0:
            return 0.0
        return (row["failed"] or 0) / row["total"] * 100

    def get_source_breakdown(self, days: int = 1) -> dict:
        """Get per-source stats for the last N days."""
        cutoff = (datetime.utcnow() - timedelta(days=days)).isoformat()
        rows = self._conn.execute(
            "SELECT source, COUNT(*) as runs, SUM(item_count) as items, "
            "AVG(duration_ms) as avg_ms "
            "FROM scrape_runs WHERE created_at >= ? GROUP BY source",
            (cutoff,),
        ).fetchall()
        return {
            row["source"]: {
                "runs": row["runs"],
                "items": row["items"] or 0,
                "avg_duration_ms": round(row["avg_ms"] or 0, 1),
            }
            for row in rows
        }

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None
