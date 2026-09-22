"""
Lightweight metrics collector for scraping pipeline.

Tracks counters, histograms, and gauges in-memory. Exposes via
a /metrics endpoint (Prometheus text format) or JSON.

No external dependencies — stdlib only.
"""

import json
import logging
import threading
import time
from collections import defaultdict
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class MetricsCollector:
    """Thread-safe in-process metrics collector."""

    def __init__(self):
        self._lock = threading.RLock()
        self._counters: dict[str, int] = defaultdict(int)
        self._gauges: dict[str, float] = {}
        self._histograms: dict[str, list[float]] = defaultdict(list)
        self._labels: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self._started_at = datetime.utcnow()

    # ── Counters ──────────────────────────────────────────────────────

    def inc(self, name: str, value: int = 1, **labels):
        """Increment a counter."""
        key = self._key(name, labels)
        with self._lock:
            self._counters[key] += value

    def get_counter(self, name: str, **labels) -> int:
        key = self._key(name, labels)
        return self._counters.get(key, 0)

    # ── Gauges ────────────────────────────────────────────────────────

    def set_gauge(self, name: str, value: float):
        with self._lock:
            self._gauges[name] = value

    def get_gauge(self, name: str) -> float:
        return self._gauges.get(name, 0.0)

    # ── Histograms ────────────────────────────────────────────────────

    def observe(self, name: str, value: float):
        """Record a histogram observation."""
        with self._lock:
            self._histograms[name].append(value)

    def get_histogram(self, name: str) -> dict:
        with self._lock:
            values = self._histograms.get(name, [])
        if not values:
            return {"count": 0, "sum": 0, "avg": 0, "p50": 0, "p95": 0, "p99": 0}
        values_sorted = sorted(values)
        count = len(values)
        return {
            "count": count,
            "sum": round(sum(values), 2),
            "avg": round(sum(values) / count, 2),
            "p50": round(values_sorted[count // 2], 2),
            "p95": round(values_sorted[int(count * 0.95)], 2),
            "p99": round(values_sorted[int(count * 0.99)], 2),
        }

    # ── Labeled counters ─────────────────────────────────────────────

    def inc_label(self, name: str, label_name: str, label_value: str):
        with self._lock:
            self._labels[name][f"{label_name}={label_value}"] += 1

    def get_labels(self, name: str) -> dict:
        return dict(self._labels.get(name, {}))

    # ── Pipeline-specific helpers ─────────────────────────────────────

    def record_scrape(self, source: str, status: str, items: int, duration_ms: float):
        """Record a scrape result."""
        self.inc("scrape_total", source=source, status=status)
        self.inc("scrape_items_total", source=source)
        self.inc("scrape_items_count", source=source)  # gauge-like
        self.observe("scrape_duration_ms", duration_ms)

        if status == "failed":
            self.inc("scrape_errors_total", source=source)
        elif status == "blocked":
            self.inc("scrape_blocked_total", source=source)

    def record_pipeline_run(self, report):
        """Record a full pipeline run from a PipelineReport."""
        self.inc("pipeline_runs_total")
        self.set_gauge("pipeline_competitors_scraped", report.competitors_scraped)
        self.set_gauge("pipeline_total_items", report.total_items)
        self.set_gauge("pipeline_error_rate", report.error_rate)
        self.set_gauge("pipeline_data_loss_rate", report.data_loss_rate)
        self.observe("pipeline_duration_ms", report.duration_ms)
        self.set_gauge("pipeline_cost_estimate_usd", report.cost_estimate_usd)

    def check_budget(self, budget_usd: float) -> bool:
        """Return True if within budget."""
        current = self.get_gauge("pipeline_cost_estimate_usd")
        return current < budget_usd

    # ── Export ────────────────────────────────────────────────────────

    def to_json(self) -> str:
        """Export all metrics as JSON."""
        with self._lock:
            data = {
                "timestamp": datetime.utcnow().isoformat(),
                "uptime_seconds": (datetime.utcnow() - self._started_at).total_seconds(),
                "counters": dict(self._counters),
                "gauges": dict(self._gauges),
                "histograms": {k: self.get_histogram(k) for k in self._histograms},
                "labels": {k: dict(v) for k, v in self._labels.items()},
            }
        return json.dumps(data, indent=2, default=str)

    def to_prometheus(self) -> str:
        """Export metrics in Prometheus text format."""
        lines = []
        lines.append("# HELP scrape_total Total scrape attempts")
        lines.append("# TYPE scrape_total counter")
        for key, val in self._counters.items():
            if key.startswith("scrape_total"):
                labels = self._parse_key(key)
                label_str = ",".join(f'{k}="{v}"' for k, v in labels.items())
                lines.append(f'scrape_total{{{label_str}}} {val}')

        lines.append("# HELP scrape_duration_ms Scrape duration")
        lines.append("# TYPE scrape_duration_ms histogram")
        hist = self.get_histogram("scrape_duration_ms")
        for bucket in [100, 500, 1000, 5000, 10000, 30000]:
            count = sum(1 for v in self._histograms.get("scrape_duration_ms", []) if v <= bucket)
            lines.append(f'scrape_duration_ms_bucket{{le="{bucket}"}} {count}')
        lines.append(f'scrape_duration_ms_count {hist["count"]}')
        lines.append(f'scrape_duration_ms_sum {hist["sum"]}')

        for name, val in self._gauges.items():
            lines.append(f"# HELP {name}")
            lines.append(f"# TYPE {name} gauge")
            lines.append(f"{name} {val}")

        return "\n".join(lines) + "\n"

    def reset(self):
        """Reset all metrics."""
        with self._lock:
            self._counters.clear()
            self._gauges.clear()
            self._histograms.clear()
            self._labels.clear()
            self._started_at = datetime.utcnow()

    # ── Internal ──────────────────────────────────────────────────────

    @staticmethod
    def _key(name: str, labels: dict) -> str:
        if labels:
            label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
            return f"{name}|{label_str}"
        return name

    @staticmethod
    def _parse_key(key: str) -> dict:
        if "|" not in key:
            return {}
        name, label_str = key.split("|", 1)
        return dict(part.split("=", 1) for part in label_str.split(",") if "=" in part)


# Global instance
metrics = MetricsCollector()
