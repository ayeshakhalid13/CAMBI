"""
Base scraper with rate limiting, retries, robots.txt compliance, and error tracking.

All scrapers inherit from BaseScraper for consistent behavior.
Target: <5% error rate across all sources.
"""

import asyncio
import time
import logging
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Optional
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
from selectolax.parser import HTMLParser

from .config import ScraperConfig
from .models import ScrapeResult, ScrapeStatus

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Base class for all source scrapers."""

    name: str = "base"

    def __init__(self, config: Optional[ScraperConfig] = None):
        self.config = config or ScraperConfig()
        self._robot_parsers: dict[str, RobotFileParser] = {}
        self._last_request_time: dict[str, float] = {}
        self._stats = {"total": 0, "success": 0, "failed": 0, "blocked": 0}

    @property
    def error_rate(self) -> float:
        """Current error rate as percentage."""
        if self._stats["total"] == 0:
            return 0.0
        return (self._stats["failed"] + self._stats["blocked"]) / self._stats["total"] * 100

    @property
    def stats(self) -> dict:
        return {**self._stats, "error_rate": f"{self.error_rate:.1f}%"}

    async def _check_robots_txt(self, url: str) -> bool:
        """Check if URL is allowed by robots.txt."""
        if not self.config.respect_robots_txt:
            return True

        parsed = urlparse(url)
        base = f"{parsed.scheme}://{parsed.netloc}"

        if base not in self._robot_parsers:
            rp = RobotFileParser()
            robots_url = f"{base}/robots.txt"
            try:
                async with httpx.AsyncClient() as client:
                    resp = await client.get(
                        robots_url,
                        timeout=10.0,
                        headers={"User-Agent": self.config.user_agent},
                    )
                    if resp.status_code == 200:
                        rp.parse(resp.text.splitlines())
                    else:
                        # No robots.txt = everything allowed
                        rp.parse([])
            except Exception:
                # If robots.txt fetch fails, assume allowed
                rp.parse([])
            self._robot_parsers[base] = rp

        return self._robot_parsers[base].can_fetch(self.config.user_agent, url)

    async def _rate_limit(self, domain: str, delay: float):
        """Enforce per-domain rate limiting."""
        now = time.monotonic()
        last = self._last_request_time.get(domain, 0)
        wait = delay - (now - last)
        if wait > 0:
            await asyncio.sleep(wait)
        self._last_request_time[domain] = time.monotonic()

    async def _fetch(
        self, url: str, rate_limit: float = 1.0, **kwargs
    ) -> Optional[httpx.Response]:
        """Fetch URL with retries, rate limiting, and robots.txt check."""
        parsed = urlparse(url)
        domain = parsed.netloc

        # Robots.txt check
        if not await self._check_robots_txt(url):
            logger.warning(f"Blocked by robots.txt: {url}")
            self._stats["blocked"] += 1
            return None

        # Rate limit
        await self._rate_limit(domain, rate_limit)

        # Retry loop
        for attempt in range(self.config.max_retries):
            try:
                async with httpx.AsyncClient(
                    timeout=self.config.request_timeout_seconds,
                    follow_redirects=True,
                ) as client:
                    resp = await client.get(
                        url,
                        headers={"User-Agent": self.config.user_agent, **kwargs.pop("headers", {})},
                        **kwargs,
                    )
                    resp.raise_for_status()
                    return resp
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    # Rate limited — back off
                    wait = self.config.retry_delay_seconds * (2 ** attempt)
                    logger.warning(f"Rate limited on {url}, waiting {wait}s")
                    await asyncio.sleep(wait)
                elif e.response.status_code in (403, 451):
                    logger.warning(f"Access denied {e.response.status_code}: {url}")
                    self._stats["blocked"] += 1
                    return None
                else:
                    logger.error(f"HTTP {e.response.status_code} on {url}")
            except httpx.RequestError as e:
                logger.error(f"Request error on {url} (attempt {attempt + 1}): {e}")

            if attempt < self.config.max_retries - 1:
                await asyncio.sleep(self.config.retry_delay_seconds * (attempt + 1))

        self._stats["failed"] += 1
        return None

    def _parse_html(self, html: str) -> HTMLParser:
        """Parse HTML with Selectolax (10x faster than BeautifulSoup)."""
        return HTMLParser(html)

    def _make_result(
        self,
        url: str,
        status: ScrapeStatus,
        items: list,
        error: Optional[str] = None,
        duration_ms: float = 0.0,
        retry_count: int = 0,
    ) -> ScrapeResult:
        """Create a ScrapeResult and update stats."""
        self._stats["total"] += 1
        if status == ScrapeStatus.SUCCESS:
            self._stats["success"] += 1
        elif status == ScrapeStatus.PARTIAL:
            self._stats["success"] += 0.5  # partial credit
            self._stats["failed"] += 0.5
        else:
            self._stats["failed"] += 1

        return ScrapeResult(
            source=self.name,
            url=url,
            status=status,
            items=items,
            error=error,
            duration_ms=duration_ms,
            retry_count=retry_count,
        )

    @abstractmethod
    async def scrape(self, target: str, **kwargs) -> ScrapeResult:
        """Scrape a target URL or query. Must be implemented by subclasses."""
        ...

    async def scrape_batch(self, targets: list[str], **kwargs) -> list[ScrapeResult]:
        """Scrape multiple targets concurrently."""
        semaphore = asyncio.Semaphore(self.config.max_concurrent_requests)

        async def _limited_scrape(target: str):
            async with semaphore:
                return await self.scrape(target, **kwargs)

        return await asyncio.gather(*[_limited_scrape(t) for t in targets])
