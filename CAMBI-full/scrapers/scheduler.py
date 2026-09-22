"""
Daily scraping scheduler with cost budget enforcement.

Runs the pipeline on a configurable schedule (default: daily at 06:00 UTC).
Tracks cumulative cost and pauses if budget exceeded.

Usage:
    # Run once
    python -m scrapers.scheduler --once

    # Run on schedule
    python -m scrapers.scheduler --schedule "0 6 * * *"

    # Dry run
    python -m scrapers.scheduler --once --dry-run
"""

import asyncio
import json
import logging
import signal
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from .config import ScraperConfig
from .metrics import metrics
from .pipeline import CompetitorTarget, PipelineReport, ScrapingPipeline
from .storage import ScrapeStorage

logger = logging.getLogger(__name__)

DEFAULT_SCHEDULE = "0 6 * * *"  # Daily at 06:00 UTC
BUDGET_USD = 500.0
COST_PER_REQUEST = 0.001  # rough bandwidth estimate


class ScrapingScheduler:
    """Manage scheduled scraping runs with budget enforcement."""

    def __init__(
        self,
        config: Optional[ScraperConfig] = None,
        storage_path: str = "scrapes.db",
        budget_usd: float = BUDGET_USD,
    ):
        self.config = config or ScraperConfig()
        self.storage = ScrapeStorage(storage_path)
        self.budget_usd = budget_usd
        self.pipeline = ScrapingPipeline(
            config=self.config,
            storage=self.storage,
            cost_budget_usd=budget_usd,
        )
        self._running = True
        self._run_count = 0

    def load_targets(self, targets_file: str = "targets.json") -> list[CompetitorTarget]:
        """Load competitor targets from JSON file.

        Expected format:
        [
            {
                "name": "Acme Corp",
                "pricing_url": "https://acme.com/pricing",
                "careers_url": "https://acme.com/careers",
                "news_feed_url": "https://techcrunch.com/feed/",
                "news_keywords": ["acme"],
                "location": "San Francisco"
            }
        ]
        """
        path = Path(targets_file)
        if not path.exists():
            logger.warning(f"Targets file not found: {targets_file}, using empty list")
            return []

        with open(path) as f:
            data = json.load(f)

        return [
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

    async def run_once(
        self,
        targets: Optional[list[CompetitorTarget]] = None,
        dry_run: bool = False,
    ) -> Optional[PipelineReport]:
        """Execute a single pipeline run."""
        if targets is None:
            targets = self.load_targets()

        if not targets:
            logger.warning("No targets configured, skipping run")
            return None

        # Budget check
        current_cost = metrics.get_gauge("pipeline_cost_estimate_usd")
        if current_cost >= self.budget_usd:
            logger.error(
                f"Budget exceeded: ${current_cost:.2f} >= ${self.budget_usd:.2f}. "
                "Skipping run."
            )
            return None

        self._run_count += 1
        logger.info(f"Run #{self._run_count}: {len(targets)} competitors")

        if dry_run:
            logger.info("Dry run — would scrape:")
            for t in targets:
                urls = []
                if t.pricing_url:
                    urls.append(f"pricing={t.pricing_url}")
                if t.careers_url:
                    urls.append(f"jobs={t.careers_url}")
                if t.news_feed_url:
                    urls.append(f"news={t.news_feed_url}")
                logger.info(f"  {t.name}: {', '.join(urls)}")
            return None

        report = await self.pipeline.run_all(targets)
        metrics.record_pipeline_run(report)

        # Store daily stats
        today = datetime.utcnow().strftime("%Y-%m-%d")
        for source, stats in report.source_stats.items():
            await self.storage.store_daily_stats(today, source, stats)

        # Log summary
        logger.info(
            f"Run complete: {report.total_items} items, "
            f"{report.error_rate:.1f}% error rate, "
            f"{report.data_loss_rate:.1f}% data loss, "
            f"~${report.cost_estimate_usd:.2f} estimated cost"
        )

        # Warn if data loss > 2%
        if report.data_loss_rate > 2.0:
            logger.warning(
                f"Data loss rate {report.data_loss_rate:.1f}% exceeds 2% target"
            )

        return report

    async def run_forever(self, schedule: str = DEFAULT_SCHEDULE):
        """Run on a cron-like schedule until interrupted."""
        logger.info(f"Scheduler started, schedule={schedule}")

        signal.signal(signal.SIGINT, self._handle_signal)
        signal.signal(signal.SIGTERM, self._handle_signal)

        while self._running:
            now = datetime.utcnow()
            next_run = self._next_run_time(schedule, now)

            if next_run is None:
                logger.error("Invalid schedule expression")
                break

            wait_seconds = (next_run - now).total_seconds()
            if wait_seconds > 0:
                logger.info(f"Next run at {next_run.isoformat()} ({wait_seconds:.0f}s)")
                await asyncio.sleep(wait_seconds)

            if not self._running:
                break

            await self.run_once()

        logger.info("Scheduler stopped")

    def _handle_signal(self, signum, frame):
        logger.info(f"Received signal {signum}, stopping...")
        self._running = False

    @staticmethod
    def _next_run_time(schedule: str, after: datetime) -> Optional[datetime]:
        """Simple cron parser for 'H M * * *' format."""
        parts = schedule.strip().split()
        if len(parts) != 5:
            return None

        hour, minute = int(parts[1]), int(parts[0])
        next_dt = after.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if next_dt <= after:
            from datetime import timedelta
            next_dt += timedelta(days=1)
        return next_dt


def _parse_args():
    import argparse

    parser = argparse.ArgumentParser(description="Competitor scraping scheduler")
    parser.add_argument("--once", action="store_true", help="Run once and exit")
    parser.add_argument("--dry-run", action="store_true", help="Show targets without scraping")
    parser.add_argument(
        "--schedule",
        default=DEFAULT_SCHEDULE,
        help=f"Cron schedule (default: {DEFAULT_SCHEDULE})",
    )
    parser.add_argument("--targets", default="targets.json", help="Targets file path")
    parser.add_argument("--db", default="scrapes.db", help="SQLite database path")
    parser.add_argument("--budget", type=float, default=BUDGET_USD, help="Monthly budget USD")
    parser.add_argument("--verbose", action="store_true")
    return parser.parse_args()


async def main():
    args = _parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(name)s %(levelname)s %(message)s",
    )

    scheduler = ScrapingScheduler(
        storage_path=args.db,
        budget_usd=args.budget,
    )

    targets = scheduler.load_targets(args.targets)

    if args.once:
        report = await scheduler.run_once(targets, dry_run=args.dry_run)
        if report:
            print(json.dumps(report.to_dict(), indent=2))
            sys.exit(0 if report.error_rate < 5.0 else 1)
    else:
        await scheduler.run_forever(args.schedule)


if __name__ == "__main__":
    asyncio.run(main())
