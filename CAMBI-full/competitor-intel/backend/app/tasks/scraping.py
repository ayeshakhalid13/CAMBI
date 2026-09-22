"""Celery tasks for data scraping — wired to the real pipeline."""
import logging
import sys
import os
from typing import Optional

from celery import shared_task

logger = logging.getLogger(__name__)

# Ensure scrapers package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def scrape_competitor_task(
    self,
    competitor_id: str,
    competitor_name: str = "",
    pricing_url: Optional[str] = None,
    careers_url: Optional[str] = None,
    news_feed_url: Optional[str] = None,
    scraper_type: str = "all",
) -> dict:
    """Scrape data for a specific competitor using the pipeline.

    Args:
        competitor_id: UUID of the competitor
        competitor_name: Company name for context
        pricing_url: URL of pricing page (optional)
        careers_url: URL of careers page (optional)
        news_feed_url: URL of RSS/news feed (optional)
        scraper_type: Type of scraper to use (all, pricing, jobs, news)
    """
    import asyncio
    from scrapers.pipeline import CompetitorTarget, ScrapingPipeline
    from scrapers.storage import ScrapeStorage

    async def _scrape():
        target = CompetitorTarget(
            name=competitor_name,
            pricing_url=pricing_url,
            careers_url=careers_url,
            news_feed_url=news_feed_url,
        )

        scraper_types = None
        if scraper_type != "all":
            type_map = {"pricing": ["pricing"], "jobs": ["job_boards"], "news": ["news"]}
            scraper_types = type_map.get(scraper_type, [scraper_type])

        storage = ScrapeStorage()
        pipeline = ScrapingPipeline(storage=storage)
        report = await pipeline.run_all([target], scraper_types=scraper_types)
        storage.close()
        return report.to_dict()

    try:
        result = asyncio.run(_scrape())
        logger.info(
            "Scraping completed for %s: %d items, %.1f%% error rate",
            competitor_name or competitor_id,
            result["total_items"],
            result["error_rate"],
        )
        return {
            "status": "success",
            "competitor_id": competitor_id,
            "report": result,
        }
    except Exception as exc:
        logger.error("Scraping failed for %s: %s", competitor_name or competitor_id, exc)
        self.retry(exc=exc)


@shared_task(bind=True, max_retries=2)
def daily_scrape_all_task(self) -> dict:
    """Run the full daily scrape pipeline across all competitors.

    Reads targets from targets.json and runs all scrapers.
    Acceptance: 50+ competitors/day, <2% data loss, < $500/month.
    """
    import asyncio
    import json
    from datetime import datetime
    from scrapers.pipeline import CompetitorTarget, ScrapingPipeline
    from scrapers.storage import ScrapeStorage
    from scrapers.metrics import metrics

    async def _run_daily():
        targets_file = os.path.join(os.path.dirname(__file__), "..", "..", "..", "targets.json")

        targets = []
        if os.path.exists(targets_file):
            with open(targets_file) as f:
                data = json.load(f)
            targets = [
                CompetitorTarget(
                    name=t["name"],
                    pricing_url=t.get("pricing_url"),
                    careers_url=t.get("careers_url"),
                    news_feed_url=t.get("news_feed_url"),
                    news_keywords=t.get("news_keywords", []),
                    location=t.get("location", ""),
                )
                for t in data
            ]

        if not targets:
            logger.warning("No targets found, skipping daily scrape")
            return {"status": "skipped", "reason": "no targets"}

        storage = ScrapeStorage()
        pipeline = ScrapingPipeline(storage=storage, cost_budget_usd=500.0)
        report = await pipeline.run_all(targets)
        metrics.record_pipeline_run(report)

        today = datetime.utcnow().strftime("%Y-%m-%d")
        for source, stats in report.source_stats.items():
            await storage.store_daily_stats(today, source, stats)

        storage.close()
        return report.to_dict()

    try:
        result = asyncio.run(_run_daily())
        logger.info("Daily scrape complete: %s", result.get("status"))
        return {"status": "success", "report": result}
    except Exception as exc:
        logger.error("Daily scrape failed: %s", exc)
        self.retry(exc=exc)


@shared_task(bind=True, max_retries=2, time_limit=120, soft_time_limit=110)
def generate_report_task(
    self,
    report_id: str,
    competitor_ids: list[str],
    report_type: str = "comprehensive",
) -> dict:
    """Generate an AI-powered competitive intelligence report.

    Runs async DB operations inside a sync Celery worker via ``asyncio.run``.
    Target: < 2 min for 20 competitors.

    Args:
        report_id: UUID of the report
        competitor_ids: List of competitor UUIDs
        report_type: Type of report (comprehensive, pricing, product)
    """
    import asyncio
    from uuid import UUID
    from app.core.database import async_session_factory
    from app.services.report_service import generate_report_content

    async def _generate():
        async with async_session_factory() as db:
            result = await generate_report_content(
                db,
                report_id=UUID(report_id),
                competitor_ids=[UUID(c) for c in competitor_ids],
                report_type=report_type,
            )
            await db.commit()
            return {
                "status": "completed",
                "report_id": str(result.id),
                "processing_time_ms": result.processing_time_ms,
            }

    try:
        results = asyncio.run(_generate())
        logger.info("Report %s generated (%.1f ms)", report_id, results.get("processing_time_ms", 0))
        return results
    except Exception as exc:
        logger.error("Report generation failed for %s: %s", report_id, exc)
        self.retry(exc=exc)
