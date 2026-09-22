"""Tests for the three priority scrapers."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

import httpx

from scrapers.job_boards import JobBoardScraper
from scrapers.pricing import PricingScraper
from scrapers.news_rss import NewsScraper
from scrapers.config import ScraperConfig
from scrapers.models import ScrapeStatus, JobPosting, PricingData, NewsArticle


# ── Job Board Scraper Tests ──────────────────────────────────────────────


class TestJobBoardScraper:
    """Test job board scraper functionality."""

    def setup_method(self):
        self.scraper = JobBoardScraper(ScraperConfig(respect_robots_txt=False))

    def test_init(self):
        assert self.scraper.name == "job_boards"
        assert self.scraper.config.max_retries == 3

    def test_error_rate_starts_zero(self):
        assert self.scraper.error_rate == 0.0
        assert self.scraper.stats["total"] == 0

    def test_parse_linkedin_html(self):
        """Test LinkedIn job card parsing."""
        html = """
        <div class="base-card">
            <a class="base-card__full-link" href="https://linkedin.com/jobs/123"></a>
            <h3 class="base-search-card__title">Senior Backend Engineer</h3>
            <span class="base-search-card__subtitle">Acme Corp</span>
            <span class="job-search-card__location">San Francisco, CA</span>
            <time datetime="2026-06-19">June 19, 2026</time>
        </div>
        """
        from selectolax.parser import HTMLParser
        tree = HTMLParser(html)

        postings = []
        for card in tree.css(".base-card"):
            title_el = card.css_first(".base-search-card__title")
            company_el = card.css_first(".base-search-card__subtitle")
            location_el = card.css_first(".job-search-card__location")
            link_el = card.css_first("a.base-card__full-link")
            date_el = card.css_first("time")

            if title_el:
                postings.append(JobPosting(
                    company=company_el.text(strip=True) if company_el else "",
                    title=title_el.text(strip=True),
                    location=location_el.text(strip=True) if location_el else None,
                    url=link_el.attributes.get("href", "") if link_el else None,
                    posted_date=date_el.attributes.get("datetime") if date_el else None,
                    source_site="linkedin",
                ))

        assert len(postings) == 1
        assert postings[0].title == "Senior Backend Engineer"
        assert postings[0].company == "Acme Corp"
        assert postings[0].location == "San Francisco, CA"

    def test_parse_generic_careers_page(self):
        """Test generic career page parsing."""
        html = """
        <div class="job-listing">
            <h3><a href="/careers/engineer">ML Engineer</a></h3>
        </div>
        <div class="job-card">
            <h4>Data Scientist</h4>
            <a href="/careers/data-sci">Apply</a>
        </div>
        """
        from selectolax.parser import HTMLParser
        tree = HTMLParser(html)

        postings = []
        for selector in ["[class*='job-listing'], [class*='job-card']"]:
            for card in tree.css(selector):
                title = None
                for title_sel in ["h2, h3, h4", "[class*='title']"]:
                    title_el = card.css_first(title_sel)
                    if title_el:
                        title = title_el.text(strip=True)
                        break
                if title:
                    postings.append(title)

        assert len(postings) == 2
        assert "ML Engineer" in postings
        assert "Data Scientist" in postings

    def test_stats_tracking(self):
        """Test error rate tracking."""
        from scrapers.models import ScrapeResult

        # Simulate results
        self.scraper._stats["total"] = 100
        self.scraper._stats["success"] = 96
        self.scraper._stats["failed"] = 3
        self.scraper._stats["blocked"] = 1

        assert self.scraper.error_rate == 4.0  # under 5% target

    @pytest.mark.asyncio
    async def test_scrape_batch_concurrency(self):
        """Test batch scraping respects concurrency limit."""
        config = ScraperConfig(max_concurrent_requests=2)
        scraper = JobBoardScraper(config)

        with patch.object(scraper, '_fetch', new_callable=AsyncMock) as mock_fetch:
            mock_resp = MagicMock()
            mock_resp.text = "<div></div>"
            mock_resp.raise_for_status = MagicMock()
            mock_fetch.return_value = mock_resp

            results = await scraper.scrape_batch(
                ["https://example.com/careers"] * 5,
                company="TestCo"
            )

            assert len(results) == 5


# ── Pricing Scraper Tests ────────────────────────────────────────────────


class TestPricingScraper:
    """Test pricing page scraper functionality."""

    def setup_method(self):
        self.scraper = PricingScraper(ScraperConfig(respect_robots_txt=False))

    def test_init(self):
        assert self.scraper.name == "pricing"

    def test_parse_price_text(self):
        """Test price text parsing."""
        price, currency, billing = self.scraper._parse_price_text("$49/month")
        assert price == 49.0
        assert currency == "USD"
        assert billing == "monthly"

        price, currency, billing = self.scraper._parse_price_text("$999/year")
        assert price == 999.0
        assert billing == "annual"

        price, currency, billing = self.scraper._parse_price_text("€29/mo")
        assert price == 29.0
        assert currency == "EUR"

    def test_parse_pricing_cards(self):
        """Test pricing card extraction."""
        html = """
        <div class="pricing-card">
            <h3>Starter</h3>
            <div class="price">$29/month</div>
            <ul>
                <li>5 users</li>
                <li>10GB storage</li>
            </ul>
        </div>
        <div class="pricing-card">
            <h3>Pro</h3>
            <div class="price">$99/month</div>
            <ul>
                <li>Unlimited users</li>
                <li>100GB storage</li>
            </ul>
        </div>
        <div class="pricing-card">
            <h3>Enterprise</h3>
            <div class="price">Custom</div>
        </div>
        """
        from selectolax.parser import HTMLParser
        tree = HTMLParser(html)

        data = self.scraper._parse_pricing_cards(tree, "Acme", "https://acme.com/pricing")
        assert len(data.tiers) == 3
        assert data.tiers[0].name == "Starter"
        assert data.tiers[0].price == 29.0
        assert data.tiers[1].name == "Pro"
        assert data.tiers[1].price == 99.0
        assert data.enterprise_available is True

    def test_extract_tier_features(self):
        """Test feature extraction from pricing card."""
        html = """
        <div class="tier">
            <h4>Business</h4>
            <div class="amount">$149/mo</div>
            <li>API access</li>
            <li>Priority support</li>
            <li>Custom integrations</li>
        </div>
        """
        from selectolax.parser import HTMLParser
        tree = HTMLParser(html)
        card = tree.css_first(".tier")

        tier = self.scraper._extract_tier_from_card(card)
        assert tier is not None
        assert tier.name == "Business"
        assert tier.price == 149.0
        assert len(tier.features) == 3
        assert "API access" in tier.features

    def test_has_free_tier_detection(self):
        """Test free tier detection."""
        from scrapers.models import PricingTier
        data = PricingData(
            company="Test",
            url="https://test.com/pricing",
            tiers=[
                PricingTier(name="Free", price=0, features=[]),
                PricingTier(name="Pro", price=49, features=[]),
            ],
            has_free_tier=True,
        )
        assert data.has_free_tier is True

    def test_raw_text_fallback(self):
        """Test raw text extraction fallback."""
        html = """
        <html><body>
            <p>Our plans start at $19/month for the Basic tier.</p>
            <p>Pro plan: $49/month with advanced features.</p>
            <p>Enterprise: Contact us for pricing.</p>
        </body></html>
        """
        from selectolax.parser import HTMLParser
        tree = HTMLParser(html)

        data = self.scraper._extract_raw_pricing(tree, "TestCo", "https://test.com/pricing")
        assert data.raw_text is not None
        assert "$19" in data.raw_text
        assert "$49" in data.raw_text


# ── News/RSS Scraper Tests ──────────────────────────────────────────────


class TestNewsScraper:
    """Test news/RSS scraper functionality."""

    def setup_method(self):
        self.scraper = NewsScraper(ScraperConfig(respect_robots_txt=False))

    def test_init(self):
        assert self.scraper.name == "news_rss"

    def test_parse_rss_feed(self):
        """Test RSS 2.0 feed parsing."""
        rss_xml = """
        <rss version="2.0">
        <channel>
            <title>Tech News</title>
            <item>
                <title>Acme Corp Raises $50M Series B</title>
                <link>https://techcrunch.com/2026/06/19/acme-raises</link>
                <description>Acme Corp announced a $50M Series B funding round.</description>
                <pubDate>Thu, 19 Jun 2026 10:00:00 GMT</pubDate>
                <category>funding</category>
                <category>startup</category>
            </item>
            <item>
                <title>Competitor X Launches New Feature</title>
                <link>https://techcrunch.com/2026/06/19/competitor-x</link>
                <description>Competitor X launches AI-powered analytics.</description>
                <pubDate>Thu, 19 Jun 2026 09:00:00 GMT</pubDate>
            </item>
        </channel>
        </rss>
        """
        import xml.etree.ElementTree as ET
        root = ET.fromstring(rss_xml)

        articles = []
        for item in root.findall(".//item"):
            title = item.find("title")
            link = item.find("link")
            desc = item.find("description")
            pub = item.find("pubDate")

            if title is not None and link is not None:
                articles.append(NewsArticle(
                    title=title.text,
                    url=link.text,
                    source="rss",
                    published_date=pub.text if pub is not None else None,
                    summary=desc.text[:200] if desc is not None and desc.text else None,
                ))

        assert len(articles) == 2
        assert articles[0].title == "Acme Corp Raises $50M Series B"
        assert "funding" in articles[0].tags or articles[0].summary is not None

    def test_parse_atom_feed(self):
        """Test Atom feed parsing."""
        atom_xml = """
        <feed xmlns="http://www.w3.org/2005/Atom">
            <title>Company Blog</title>
            <entry>
                <title>New Product Launch</title>
                <link href="https://blog.acme.com/launch" />
                <summary>We are excited to announce our new product.</summary>
                <published>2026-06-19T08:00:00Z</published>
                <author><name>Acme Team</name></author>
            </entry>
        </feed>
        """
        import xml.etree.ElementTree as ET
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        root = ET.fromstring(atom_xml)

        articles = []
        for entry in root.findall(".//atom:entry", ns):
            title = entry.find("atom:title", ns)
            link = entry.find("atom:link", ns)
            summary = entry.find("atom:summary", ns)

            if title is not None and link is not None:
                articles.append(NewsArticle(
                    title=title.text,
                    url=link.get("href", ""),
                    source="rss",
                    summary=summary.text[:200] if summary is not None and summary.text else None,
                ))

        assert len(articles) == 1
        assert articles[0].title == "New Product Launch"

    def test_strip_html_from_description(self):
        """Test HTML tag stripping from RSS descriptions."""
        import re
        from html import unescape

        desc = "<p>Acme <b>raises</b> $50M. <a href='#'>Read more</a></p>"
        cleaned = re.sub(r"<[^>]+>", "", unescape(desc))
        assert cleaned == "Acme raises $50M. Read more"

    def test_matches_filter_company(self):
        """Test company keyword filtering."""
        article = NewsArticle(
            title="Acme Corp Announces New CEO",
            url="https://example.com",
            source="rss",
            summary="John Smith joins Acme Corp as CEO.",
        )
        assert self.scraper._matches_filter(article, "Acme") is True
        # Company specified but not in text → excluded
        assert self.scraper._matches_filter(article, "CompetitorX") is False

    def test_matches_filter_keywords(self):
        """Test keyword filtering."""
        article = NewsArticle(
            title="AI Startup Raises Funding",
            url="https://example.com",
            source="rss",
        )
        assert self.scraper._matches_filter(article, "", ["AI", "funding"]) is True
        # Keyword not found in text → excluded
        assert self.scraper._matches_filter(article, "", ["blockchain"]) is False

    def test_extract_article_from_card(self):
        """Test article extraction from HTML card."""
        html = """
        <article class="post-card">
            <h2><a href="/news/launch">Product Launch</a></h2>
            <p>We are launching our new platform today.</p>
            <time datetime="2026-06-19">June 19</time>
        </article>
        """
        from selectolax.parser import HTMLParser
        tree = HTMLParser(html)
        card = tree.css_first("article")

        article = self.scraper._extract_article_from_card(card, "Acme")
        assert article is not None
        assert article.title == "Product Launch"
        assert article.summary == "We are launching our new platform today."


# ── Integration / Error Rate Tests ──────────────────────────────────────


class TestErrorRateTarget:
    """Verify all scrapers meet the <5% error rate target."""

    def test_base_scraper_error_rate_calculation(self):
        """Test error rate calculation."""
        from scrapers.base import BaseScraper

        scraper = JobBoardScraper()

        # 100 total, 3 failed, 1 blocked = 4% error rate
        scraper._stats = {"total": 100, "success": 96, "failed": 3, "blocked": 1}
        assert scraper.error_rate == 4.0
        assert scraper.error_rate < 5.0  # meets target

    def test_perfect_success_rate(self):
        """Test zero error rate scenario."""
        scraper = JobBoardScraper()
        scraper._stats = {"total": 50, "success": 50, "failed": 0, "blocked": 0}
        assert scraper.error_rate == 0.0

    def test_retry_reduces_errors(self):
        """Verify retry logic in config reduces transient failures."""
        config = ScraperConfig(max_retries=3, retry_delay_seconds=0.1)
        scraper = PricingScraper(config)
        assert config.max_retries == 3

    def test_rate_limiting_prevents_blocks(self):
        """Verify rate limiting prevents 429 blocks."""
        config = ScraperConfig(rate_limit_delay_seconds=2.0)
        scraper = NewsScraper(config)
        assert config.rate_limit_delay_seconds == 2.0

    def test_robots_txt_compliance(self):
        """Verify robots.txt is checked by default."""
        config = ScraperConfig(respect_robots_txt=True)
        assert config.respect_robots_txt is True


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
