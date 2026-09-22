"""Pydantic models for scraped data validation."""

from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl


class ScrapeStatus(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"  # some items extracted, some failed
    FAILED = "failed"
    BLOCKED = "blocked"  # robots.txt or rate limit


class ScrapeResult(BaseModel):
    """Wrapper for any scraper output with error tracking."""

    source: str
    url: str
    status: ScrapeStatus
    items: list = Field(default_factory=list)
    error: Optional[str] = None
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    duration_ms: float = 0.0
    retry_count: int = 0

    @property
    def item_count(self) -> int:
        return len(self.items)


class JobPosting(BaseModel):
    """Extracted job posting from a career page."""

    company: str
    title: str
    location: Optional[str] = None
    department: Optional[str] = None
    url: Optional[str] = None
    posted_date: Optional[str] = None
    description_snippet: Optional[str] = None
    source_site: str = ""  # e.g. "linkedin", "indeed", "company_careers"


class PricingTier(BaseModel):
    """Single pricing tier from a competitor."""

    name: str
    price: Optional[float] = None
    currency: str = "USD"
    billing_period: str = "monthly"  # monthly, annual, one_time
    features: list[str] = Field(default_factory=list)
    is_popular: bool = False


class PricingData(BaseModel):
    """Pricing page scrape result."""

    company: str
    url: str
    tiers: list[PricingTier] = Field(default_factory=list)
    has_free_tier: bool = False
    enterprise_available: bool = False
    raw_text: Optional[str] = None  # fallback for AI parsing


class NewsArticle(BaseModel):
    """News article or press release."""

    title: str
    url: str
    source: str  # e.g. "techcrunch", "bloomberg", "company_blog"
    published_date: Optional[str] = None
    summary: Optional[str] = None
    author: Optional[str] = None
    tags: list[str] = Field(default_factory=list)
    companies_mentioned: list[str] = Field(default_factory=list)
