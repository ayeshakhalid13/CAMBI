"""
Base adapter — defines the interface all source adapters must implement.
"""
from abc import ABC, abstractmethod
from typing import Any
import scrapy


class BaseAdapter(ABC):
    """
    Adapter pattern: each data source (website, API, directory) gets its own
    adapter that normalizes raw scraped data into our standard item schema.

    Lifecycle:
        1. Spider calls adapter.parse(response) to extract raw fields
        2. Adapter normalizes field names, types, and units
        3. Spider yields the normalized item
    """

    source_name: str = "base"
    allowed_domains: list[str] = []
    start_urls: list[str] = []

    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}

    @abstractmethod
    def parse(self, response: scrapy.http.Response) -> dict[str, Any]:
        """
        Parse a Scrapy response and return normalized raw fields.
        Subclasses must implement this.
        """

    @abstractmethod
    def get_start_urls(self) -> list[str]:
        """Return the start URLs for this adapter's crawl."""

    def get蜘蛛_args(self) -> dict[str, Any]:
        """Extra kwargs to pass to the spider (headers, cookies, etc.)."""
        return {}

    def get_custom_settings(self) -> dict[str, Any]:
        """Per-adapter Scrapy settings overrides."""
        return {}
