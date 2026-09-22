"""
Example adapter — template for implementing new data source adapters.
"""
from typing import Any
import scrapy
from scrapers.adapters.base import BaseAdapter
from scrapers.adapters.registry import AdapterRegistry


@AdapterRegistry.register
class ExampleAdapter(BaseAdapter):
    """
    Template adapter. Copy this file and rename for each new data source.

    Steps to create a new adapter:
    1. Copy this file to <source_name>_adapter.py
    2. Update source_name, allowed_domains, start_urls
    3. Implement parse() with source-specific selectors
    4. The adapter is auto-registered via the @AdapterRegistry.register decorator
    """

    source_name = "example"
    allowed_domains = ["example.com"]
    start_urls = ["https://example.com/pricing"]

    def parse(self, response: scrapy.http.Response) -> dict[str, Any]:
        """Parse example.com and return normalized fields."""
        return {
            "company_name": response.css("title::text").get("").strip(),
            "domain": response.url.netloc,
            "url": response.url,
            "collected_at": scrapy.utils.python.now_iso(),
            "source": self.source_name,
        }

    def get_start_urls(self) -> list[str]:
        return self.start_urls

    def get_custom_settings(self) -> dict:
        return {
            "DOWNLOAD_DELAY": 3,
        }
