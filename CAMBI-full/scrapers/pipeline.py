"""
Pipeline orchestrator — runs all scrapers, normalizes, deduplicates, stores.

Coordinates the three priority scrapers (pricing, job boards, news) across
a configurable list of targets. Tracks success/failure per source and
aggregates metrics for monitoring.

Usage:
    pipeline = ScrapingPipeline(config)
    report = await pipeline.run_all(competitors)
    print(f"Scraped {report.total_items} items, {report.error_rate:.1f}% errors")
"""

import asyncio
import hashlib
import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from .base import BaseScraper
from .config import ScraperConfig
from .job_boards import JobBoardScraper
from .models import ScrapeResult, ScrapeStatus
from .news_rss import NewsScraper
from .pricing import PricingScraper

logger = logging.getLogger(__name__)


@dataclass
class CompetitorTarget:
    """A competitor and its scrape targets."""

    name: str
    pricing_url: Optional[str] = None
    careers_url: Optional[str] = None
    news_feed_url: Optional[str] = None
    news_keywords: list[str] = field(default_factory=list)
    location: str = ""


@dataclass
class PipelineReport:
    """Aggregated results from a pipeline run."""

    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    competitors_scraped: int = 0
    total_items: int = 0
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    blocked_requests: int = 0
    duplicates_dropped: int = 0
    errors: list[dict] = field(default_factory=list)
    source_stats: dict = field(default_factory=dict)
    duration_ms: float = 0.0
    cost_estimate_usd: float = 0.0

    @property
    def error_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return (self.failed_requests + self.blocked_requests) / self.total_requests * 100

    @property
    def data_loss_rate(self) -> float:
        """Percentage of attempted scrapes that returned no data."""
        if self.total_requests == 0:
            return 0.0
        return self.failed_requests / self.total_requests * 100

    def to_dict(self) -> dict:
        return {
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "competitors_scraped": self.competitors_scraped,
            "total_items": self.total_items,
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "blocked_requests": self.blocked_requests,
            "duplicates_dropped": self.duplicates_dropped,
            "error_rate": round(self.error_rate, 2),
            "data_loss_rate": round(self.data_loss_rate, 2),
            "duration_ms": round(self.duration_ms, 0),
            "cost_estimate_usd": round(self.cost_estimate_usd, 4),
            "source_stats": self.source_stats,
            "errors": self.errors[:20],  # cap error list
        }


class ScrapingPipeline:
    """Orchestrate scraping across all competitors and sources."""

    def __init__(
        self,
        config: Optional[ScraperConfig] = None,
        storage=None,
        max_concurrent_competitors: int = 10,
        cost_budget_usd: float = 500.0,
    ):
        self.config = config or ScraperConfig()
        self.storage = storage
        self.max_concurrent = max_concurrent_competitors
        self.cost_budget = cost_budget_usd
        self._seen_hashes: set[str] = set()

        # Initialize scrapers
        self._scrapers: dict[str, BaseScraper] = {
            "pricing": PricingScraper(self.config),
            "job_boards": JobBoardScraper(self.config),
            "news": NewsScraper(self.config),
        }

    async def run_all(
        self,
        targets: list[CompetitorTarget],
        scraper_types: Optional[list[str]] = None,
    ) -> PipelineReport:
        """
        Run all scrapers across all competitor targets.

        Args:
            targets: List of competitors with their scrape URLs
            scraper_types: Filter to specific scraper types (None = all)
        """
        report = PipelineReport()
        start = time.monotonic()
        types_to_run = scraper_types or ["pricing", "job_boards", "news"]

        logger.info(
            f"Pipeline starting: {len(targets)} competitors, "
            f"scrapers={types_to_run}, concurrency={self.max_concurrent}"
        )

        semaphore = asyncio.Semaphore(self.max_concurrent)

        async def _scrape_competitor(target: CompetitorTarget):
            async with semaphore:
                return await self._scrape_one(target, types_to_run, report)

        results = await asyncio.gather(
            *[_scrape_competitor(t) for t in targets],
            return_exceptions=True,
        )

        # Count exceptions
        for r in results:
            if isinstance(r, Exception):
                report.errors.append({"error": str(r), "type": "pipeline_exception"})

        report.completed_at = datetime.utcnow()
        report.duration_ms = (time.monotonic() - start) * 1000

        # Aggregate source stats
        for scraper_name, scraper in self._scrapers.items():
            report.source_stats[scraper_name] = scraper.stats

        # Estimate cost (rough: ~$0.001 per HTTP request for bandwidth)
        report.cost_estimate_usd = report.total_requests * 0.001

        logger.info(
            f"Pipeline complete: {report.total_items} items from "
            f"{report.competitors_scraped} competitors in "
            f"{report.duration_ms:.0f}ms, error_rate={report.error_rate:.1f}%"
        )

        return report

    async def _scrape_one(
        self,
        target: CompetitorTarget,
        scraper_types: list[str],
        report: PipelineReport,
    ) -> list[ScrapeResult]:
        """Scrape all sources for one competitor."""
        all_results = []

        tasks = []
        if "pricing" in scraper_types and target.pricing_url:
            tasks.append(
                self._run_scraper("pricing", target.pricing_url, company=target.name)
            )
        if "job_boards" in scraper_types and target.careers_url:
            tasks.append(
                self._run_scraper(
                    "job_boards",
                    target.careers_url,
                    company=target.name,
                    location=target.location,
                )
            )
        if "news" in scraper_types and target.news_feed_url:
            tasks.append(
                self._run_scraper(
                    "news",
                    target.news_feed_url,
                    company=target.name,
                    keywords=target.news_keywords,
                )
            )

        if not tasks:
            return []

        results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in results:
            if isinstance(result, Exception):
                report.errors.append({
                    "competitor": target.name,
                    "error": str(result),
                })
                report.failed_requests += 1
                continue

            all_results.append(result)
            report.total_requests += 1

            if result.status == ScrapeStatus.SUCCESS:
                report.successful_requests += 1
                report.total_items += result.item_count
                report.competitors_scraped += 1
            elif result.status == ScrapeStatus.PARTIAL:
                report.successful_requests += 1
                report.total_items += result.item_count
            elif result.status == ScrapeStatus.BLOCKED:
                report.blocked_requests += 1
            else:
                report.failed_requests += 1
                if result.error:
                    report.errors.append({
                        "competitor": target.name,
                        "source": result.source,
                        "error": result.error,
                    })

            # Dedup and store
            deduped = self._dedup_items(result.items)
            report.duplicates_dropped += len(result.items) - len(deduped)
            result.items = deduped

            if self.storage and deduped:
                await self.storage.store(target.name, result)

        return all_results

    async def _run_scraper(self, scraper_type: str, url: str, **kwargs) -> ScrapeResult:
        """Run a single scraper with error handling."""
        scraper = self._scrapers[scraper_type]
        try:
            return await scraper.scrape(url, **kwargs)
        except Exception as e:
            logger.error(f"Scraper {scraper_type} failed on {url}: {e}")
            return ScrapeResult(
                source=scraper_type,
                url=url,
                status=ScrapeStatus.FAILED,
                error=str(e),
            )

    def _dedup_items(self, items: list) -> list:
        """Drop duplicate items via content hash."""
        deduped = []
        for item in items:
            item_data = item.model_dump() if hasattr(item, "model_dump") else str(item)
            h = hashlib.sha256(json.dumps(item_data, sort_keys=True, default=str).encode()).hexdigest()
            if h not in self._seen_hashes:
                self._seen_hashes.add(h)
                deduped.append(item)
        return deduped
