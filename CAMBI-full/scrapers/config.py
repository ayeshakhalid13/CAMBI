"""Scraper configuration and rate limiting."""

from dataclasses import dataclass, field


@dataclass
class ScraperConfig:
    """Per-scraper configuration."""

    max_retries: int = 3
    retry_delay_seconds: float = 2.0
    request_timeout_seconds: float = 30.0
    rate_limit_delay_seconds: float = 1.0
    max_concurrent_requests: int = 5
    user_agent: str = (
        "CompetitorIntelBot/1.0 (+https://competitorintel.com/bot; "
        "respectful-scraper; contact: bot@competitorintel.com)"
    )
    respect_robots_txt: bool = True
    max_response_bytes: int = 10 * 1024 * 1024  # 10MB


# Default source configurations for priority scrapers
JOB_BOARD_SOURCES = {
    "linkedin_jobs": {
        "base_url": "https://www.linkedin.com/jobs/search",
        "rate_limit": 2.0,
        "type": "api",
    },
    "indeed": {
        "base_url": "https://www.indeed.com",
        "rate_limit": 3.0,
        "type": "html",
    },
    "glassdoor": {
        "base_url": "https://www.glassdoor.com",
        "rate_limit": 3.0,
        "type": "html",
    },
    "builtin": {
        "base_url": "https://builtin.com",
        "rate_limit": 2.0,
        "type": "html",
    },
}

NEWS_SOURCES = {
    "techcrunch_rss": {
        "url": "https://techcrunch.com/feed/",
        "type": "rss",
        "rate_limit": 1.0,
    },
    "venturebeat_rss": {
        "url": "https://venturebeat.com/feed/",
        "type": "rss",
        "rate_limit": 1.0,
    },
    "producthunt": {
        "url": "https://www.producthunt.com",
        "type": "html",
        "rate_limit": 2.0,
    },
}
