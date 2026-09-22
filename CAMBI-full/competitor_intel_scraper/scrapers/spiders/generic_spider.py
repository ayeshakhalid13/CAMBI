"""
Generic spider — dynamically selects adapter based on target domain.
"""
import scrapy
from scrapers.adapters.registry import AdapterRegistry


class GenericSpider(scrapy.Spider):
    """
    One spider to crawl many sources. Uses the adapter registry to select
    the correct parser for each domain.

    Usage:
        scrapy crawl generic -a source=example
        scrapy crawl generic -a url=https://target.com/pricing
    """

    name = "generic"
    custom_settings = {}

    def __init__(self, source: str = None, url: str = None, **kwargs):
        super().__init__(**kwargs)
        self.target_source = source
        self.target_url = url

        if source:
            adapter_cls = AdapterRegistry.get(source)
        elif url:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc
            adapter_cls = AdapterRegistry.get_for_domain(domain)
        else:
            adapter_cls = None

        if adapter_cls is None:
            raise ValueError(
                f"No adapter found for source={source} url={url}. "
                f"Available: {AdapterRegistry.list_sources()}"
            )

        self.adapter = adapter_cls()
        self.custom_settings.update(self.adapter.get_custom_settings())
        self.start_urls = self.adapter.get_start_urls()

    def parse(self, response):
        raw = self.adapter.parse(response)
        yield raw
