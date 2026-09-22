"""
FastAPI endpoints for scraper metrics and pipeline control.

Endpoints:
    GET  /metrics        — Prometheus-format metrics
    GET  /metrics/json   — JSON-format metrics
    GET  /health         — Scraper health check
    POST /pipeline/run   — Trigger a pipeline run
    GET  /pipeline/status — Current pipeline status
"""

import asyncio
import logging
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .metrics import metrics
from .pipeline import CompetitorTarget, ScrapingPipeline
from .storage import ScrapeStorage

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/scrapers", tags=["scrapers"])

# Shared state
_storage: Optional[ScrapeStorage] = None
_pipeline_status = {
    "running": False,
    "last_run": None,
    "last_report": None,
}


def get_storage() -> ScrapeStorage:
    global _storage
    if _storage is None:
        _storage = ScrapeStorage()
    return _storage


class MetricsResponse(BaseModel):
    timestamp: str
    uptime_seconds: float
    counters: dict
    gauges: dict
    histograms: dict


class PipelineRunRequest(BaseModel):
    competitors: list[CompetitorTarget]
    scraper_types: Optional[list[str]] = None


@router.get("/metrics")
async def metrics_prometheus():
    """Prometheus text format metrics."""
    from fastapi.responses import PlainTextResponse

    return PlainTextResponse(
        content=metrics.to_prometheus(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


@router.get("/metrics/json", response_model=MetricsResponse)
async def metrics_json():
    """JSON format metrics."""
    import json

    return json.loads(metrics.to_json())


@router.get("/health")
async def health():
    """Scraper health check."""
    storage = get_storage()
    return {
        "status": "healthy",
        "competitors_scraped_24h": storage.get_competitor_count(days=1),
        "items_stored_24h": storage.get_item_count(days=1),
        "data_loss_rate_24h": storage.get_data_loss_rate(days=1),
        "pipeline_running": _pipeline_status["running"],
        "last_run": _pipeline_status["last_run"],
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.post("/pipeline/run")
async def trigger_pipeline_run(request: PipelineRunRequest):
    """Trigger a one-off pipeline run."""
    if _pipeline_status["running"]:
        raise HTTPException(status_code=409, detail="Pipeline already running")

    _pipeline_status["running"] = True

    try:
        pipeline = ScrapingPipeline(
            storage=get_storage(),
        )
        report = await pipeline.run_all(
            request.competitors,
            scraper_types=request.scraper_types,
        )
        _pipeline_status["last_run"] = datetime.utcnow().isoformat()
        _pipeline_status["last_report"] = report.to_dict()
        return report.to_dict()
    finally:
        _pipeline_status["running"] = False


@router.get("/pipeline/status")
async def pipeline_status():
    """Current pipeline status and last run report."""
    return _pipeline_status
