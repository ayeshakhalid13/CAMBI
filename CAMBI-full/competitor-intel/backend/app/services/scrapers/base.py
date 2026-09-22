"""Base scraper with retry logic."""
import asyncio
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

import httpx

logger = logging.getLogger(__name__)


class BaseScraper(ABC):
    """Abstract base scraper with retry logic and error handling."""

    def __init__(self, source_name: str, max_retries: int = 3, delay: float = 1.0):
        self.source_name = source_name
        self.max_retries = max_retries
        self.delay = delay
        self.client = httpx.AsyncClient(timeout=30.0)

    async def fetch(self, url: str, headers: dict | None = None) -> dict[str, Any]:
        """Fetch URL with retry logic."""
        for attempt in range(self.max_retries):
            try:
                response = await self.client.get(url, headers=headers or {})
                response.raise_for_status()
                return {"data": response.json() if "json" in response.headers.get("content-type", "") else response.text, "status": "success"}
            except httpx.HTTPStatusError as e:
                logger.warning(f"{self.source_name}: HTTP {e.response.status_code} on attempt {attempt + 1}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.delay * (2 ** attempt))
            except httpx.RequestError as e:
                logger.warning(f"{self.source_name}: Request error on attempt {attempt + 1}: {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.delay * (2 ** attempt))

        logger.error(f"{self.source_name}: All {self.max_retries} retries exhausted for {url}")
        return {"data": None, "status": "failed", "error": "Max retries exceeded"}

    @abstractmethod
    async def scrape(self) -> list[dict]:
        """Scrape data from source. Must be implemented by subclasses."""
        ...

    async def run(self) -> list[dict]:
        """Run scraper with error handling."""
        try:
            data = await self.scrape()
            logger.info(f"{self.source_name}: Scraped {len(data)} items")
            return data
        except Exception as e:
            logger.error(f"{self.source_name}: Scraper failed: {e}")
            return []

    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()

    def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        await self.close()
