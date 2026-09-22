"""
Competitor Intelligence SaaS — Scraping & Data Pipeline

Three priority scrapers for MVP data collection:
1. Job Board Scraper — competitor hiring signals
2. Pricing Scraper — competitor pricing intelligence
3. News/RSS Scraper — competitor press and announcements

Plus pipeline orchestration, storage, metrics, and scheduling.

All scrapers target <5% error rate via retries, validation, and fallbacks.
Pipeline targets: 50+ competitors/day, <2% data loss, < $500/month.
"""

from .job_boards import JobBoardScraper
from .pricing import PricingScraper
from .news_rss import NewsScraper
from .base import BaseScraper
from .models import ScrapeResult, JobPosting, PricingData, NewsArticle
from .pipeline import ScrapingPipeline, CompetitorTarget, PipelineReport
from .storage import ScrapeStorage
from .metrics import MetricsCollector, metrics
from .scheduler import ScrapingScheduler

__all__ = [
    "BaseScraper",
    "JobBoardScraper",
    "PricingScraper",
    "NewsScraper",
    "ScrapeResult",
    "JobPosting",
    "PricingData",
    "NewsArticle",
    "ScrapingPipeline",
    "CompetitorTarget",
    "PipelineReport",
    "ScrapeStorage",
    "MetricsCollector",
    "metrics",
    "ScrapingScheduler",
]
