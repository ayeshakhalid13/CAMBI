"""
CAMBI Database — SQLAlchemy engine, session factory, and table bootstrap.
"""

import sqlite3
from pathlib import Path
from contextlib import contextmanager
from typing import Generator

from app.config import get_config


def get_db_path() -> Path:
    cfg = get_config()
    return Path(cfg.project_root) / cfg.database.path


def get_connection() -> sqlite3.Connection:
    path = get_db_path()
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db() -> Generator[sqlite3.Connection, None, None]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create all tables if they do not exist."""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY,
    question TEXT NOT NULL,
    category TEXT,
    difficulty TEXT,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS executions (
    id TEXT PRIMARY KEY,
    task_id TEXT NOT NULL REFERENCES tasks(id),
    architecture_version TEXT DEFAULT 'V1',
    status TEXT DEFAULT 'running',
    final_answer TEXT,
    final_confidence REAL,
    quality_score REAL,
    total_iterations INTEGER,
    total_tool_calls INTEGER,
    total_latency_ms REAL,
    total_tokens INTEGER,
    total_cost_usd REAL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE TABLE IF NOT EXISTS plans (
    id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL REFERENCES executions(id),
    steps TEXT NOT NULL,
    current_step INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS tool_calls (
    id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL REFERENCES executions(id),
    iteration INTEGER,
    tool_name TEXT,
    query TEXT,
    result_summary TEXT,
    latency_ms REAL,
    tokens_used INTEGER,
    success INTEGER DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS evidence (
    id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL REFERENCES executions(id),
    fact TEXT NOT NULL,
    source TEXT,
    confidence REAL,
    verified INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS context_events (
    id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL REFERENCES executions(id),
    iteration INTEGER,
    event_type TEXT,
    tokens_before INTEGER,
    tokens_after INTEGER,
    compaction_occurred INTEGER DEFAULT 0,
    details TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS evaluations (
    id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL REFERENCES executions(id),
    correctness REAL,
    completeness REAL,
    evidence_quality REAL,
    answer_clarity REAL,
    quality_score REAL,
    latency_pass INTEGER,
    cost_pass INTEGER,
    overall_pass INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS hypotheses (
    id TEXT PRIMARY KEY,
    execution_id TEXT NOT NULL REFERENCES executions(id),
    claim TEXT NOT NULL,
    status TEXT DEFAULT 'active',
    confidence REAL DEFAULT 0.5,
    iteration_created INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""
