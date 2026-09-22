# Competitor Intelligence Scraper

Modular Scrapy project with adapter pattern for collecting competitor data.

## Structure

```
competitor_intel_scraper/
├── scrapy.cfg
├── requirements.txt
├── pyproject.toml
├── README.md
└── scrapers/
    ├── __init__.py
    ├── settings.py
    ├── items.py
    ├── adapters/
    │   ├── __init__.py
    │   ├── base.py           # BaseAdapter ABC
    │   ├── registry.py       # AdapterRegistry — maps sources to adapters
    │   └── example_adapter.py # Template for new adapters
    ├── spiders/
    │   ├── __init__.py
    │   └── generic_spider.py # One spider, auto-selects adapter by domain
    ├── pipelines/
    │   ├── __init__.py
    │   ├── validation.py     # Drops items missing required fields
    │   └── dedup.py          # Deduplicates items by content hash
    └── middlewares/
        ├── __init__.py
        └── robots.py         # robots.txt compliance middleware
```

## Adding a New Data Source

1. Create `scrapers/adapters/<source>_adapter.py`
2. Subclass `BaseAdapter`, set `source_name`, `allowed_domains`, `start_urls`
3. Implement `parse(response) -> dict`
4. Decorate with `@AdapterRegistry.register` — auto-registers on import
5. Import the new adapter in `scrapers/adapters/__init__.py`

```python
@AdapterRegistry.register
class TechCrunchAdapter(BaseAdapter):
    source_name = "techcrunch"
    allowed_domains = ["techcrunch.com"]
    start_urls = ["https://techcrunch.com"]

    def parse(self, response):
        return {
            "company_name": ...,
            "url": response.url,
            ...
        }
```

## Running

```bash
# Crawl a specific source
scrapy crawl generic -a source=example

# Crawl a specific URL (adapter auto-detected)
scrapy crawl generic -a url=https://example.com/pricing

# List registered adapters
python -c "from scrapers.adapters import AdapterRegistry; print(AdapterRegistry.list_sources())"
```

## Architecture

- **Adapter pattern**: each data source is isolated in its own adapter class
- **Registry**: domain-to-adapter mapping, auto-discovered via decorators
- **Generic spider**: single spider, dynamic adapter selection
- **Pipelines**: validation → dedup → (future: DB persistence, ES indexing)
- **Middlewares**: robots.txt compliance, rate limiting, rotating user agents
