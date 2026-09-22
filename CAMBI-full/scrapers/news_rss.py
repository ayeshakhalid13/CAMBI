"""
News/RSS Scraper — competitor press and announcements.

Scrapes news articles, press releases, and blog posts.
P0/P1 source: tracks competitor launches, funding, partnerships.

Sources:
- RSS feeds (TechCrunch, VentureBeat, company blogs)
- HTML scraping for non-RSS sites
- Company newsrooms

Target: <5% error rate via RSS (most reliable) + HTML fallback.
"""

import time
import re
import logging
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Optional
from html import unescape

from selectolax.parser import HTMLParser

from .base import BaseScraper
from .config import ScraperConfig
from .models import NewsArticle, ScrapeResult, ScrapeStatus

logger = logging.getLogger(__name__)


class NewsScraper(BaseScraper):
    """Scrape news articles from RSS feeds and news sites."""

    name = "news_rss"

    async def scrape(
        self,
        target: str,
        company: str = "",
        keywords: Optional[list[str]] = None,
        **kwargs,
    ) -> ScrapeResult:
        """
        Scrape news for a company.

        Args:
            target: RSS feed URL or news site URL
            company: Company name to filter for
            keywords: Additional keywords to filter articles
        """
        start = time.monotonic()
        parsed_url = target.lower()

        if parsed_url.endswith("/feed") or parsed_url.endswith("/rss") or "/feed/" in parsed_url or "/rss/" in parsed_url or parsed_url.endswith(".xml"):
            result = await self._scrape_rss(target, company, keywords)
        else:
            result = await self._scrape_news_page(target, company, keywords)

        result.duration_ms = (time.monotonic() - start) * 1000
        return result

    async def _scrape_rss(
        self, url: str, company: str, keywords: Optional[list[str]] = None
    ) -> ScrapeResult:
        """Parse RSS/Atom feed for articles."""
        resp = await self._fetch(url, rate_limit=1.0)

        if not resp:
            return self._make_result(
                url, ScrapeStatus.FAILED, [], error="Failed to fetch RSS feed"
            )

        articles = []
        try:
            root = ET.fromstring(resp.text)
        except ET.ParseError as e:
            return self._make_result(
                url, ScrapeStatus.FAILED, [], error=f"RSS parse error: {e}"
            )

        # Handle both RSS and Atom formats
        ns = {"atom": "http://www.w3.org/2005/Atom"}

        # Try RSS 2.0 format
        items = root.findall(".//item")
        if not items:
            # Try Atom format
            items = root.findall(".//atom:entry", ns)

        for item in items:
            article = self._parse_rss_item(item, company, ns)
            if article:
                # Filter by company/keywords if provided
                if self._matches_filter(article, company, keywords):
                    articles.append(article)

        status = ScrapeStatus.SUCCESS if articles else ScrapeStatus.PARTIAL
        return self._make_result(url, status, articles)

    def _parse_rss_item(self, item, company: str, ns: dict) -> Optional[NewsArticle]:
        """Parse a single RSS/Atom item into a NewsArticle."""
        # Title
        title = self._get_text(item, ["title"], ns)
        if not title:
            return None

        # URL
        url = ""
        link_el = item.find("link")
        if link_el is not None:
            url = link_el.text or link_el.get("href", "")
        if not url:
            guid = self._get_text(item, ["guid", "id"], ns)
            if guid and guid.startswith("http"):
                url = guid

        if not url:
            return None

        # Description/summary
        description = self._get_text(item, ["description", "summary", "content"], ns)
        if description:
            # Strip HTML tags
            description = re.sub(r"<[^>]+>", "", unescape(description))
            description = description.strip()[:500]  # cap length

        # Published date
        pub_date = self._get_text(
            item, ["pubDate", "published", "updated", "dc:date"], ns
        )

        # Author
        author = self._get_text(
            item, ["author", "dc:creator", "atom:author/atom:name"], ns
        )

        # Categories/tags
        tags = []
        for cat in item.findall("category"):
            tag = cat.text or cat.get("term", "")
            if tag:
                tags.append(tag)

        return NewsArticle(
            title=title.strip(),
            url=url.strip(),
            source="rss",
            published_date=pub_date,
            summary=description,
            author=author,
            tags=tags,
        )

    def _get_text(self, element, tag_names: list[str], ns: dict) -> Optional[str]:
        """Get text content from first matching tag."""
        for tag in tag_names:
            if ":" in tag:
                el = element.find(tag, ns)
            else:
                el = element.find(tag)
            if el is not None:
                return el.text
        return None

    async def _scrape_news_page(
        self, url: str, company: str, keywords: Optional[list[str]] = None
    ) -> ScrapeResult:
        """Scrape a news site HTML page."""
        resp = await self._fetch(url, rate_limit=2.0)

        if not resp:
            return self._make_result(
                url, ScrapeStatus.FAILED, [], error="Failed to fetch news page"
            )

        tree = self._parse_html(resp.text)
        articles = []

        # Common article card selectors
        article_selectors = [
            "article",
            "[class*='article'], [class*='post'], [class*='story']",
            "[class*='news-item'], [class*='blog-post']",
            ".entry, .item, .card",
        ]

        for selector in article_selectors:
            for card in tree.css(selector):
                article = self._extract_article_from_card(card, company)
                if article and self._matches_filter(article, company, keywords):
                    articles.append(article)
            if articles:
                break

        status = ScrapeStatus.SUCCESS if articles else ScrapeStatus.PARTIAL
        return self._make_result(url, status, articles)

    def _extract_article_from_card(self, card, company: str) -> Optional[NewsArticle]:
        """Extract article data from an HTML card element."""
        # Title
        title = None
        for sel in ["h1, h2, h3, h4", "a[class*='title'], a[class*='heading']", "[class*='title']"]:
            title_el = card.css_first(sel)
            if title_el:
                title = title_el.text(strip=True)
                if title and len(title) > 5:
                    break
                title = None

        if not title:
            return None

        # URL
        link_el = card.css_first("a[href]")
        url = link_el.attributes.get("href", "") if link_el else ""
        if url and not url.startswith("http"):
            from urllib.parse import urljoin
            url = urljoin("", url)

        if not url:
            return None

        # Summary
        summary = None
        for sel in ["p", "[class*='summary'], [class*='excerpt'], [class*='description']"]:
            summary_el = card.css_first(sel)
            if summary_el:
                summary = summary_el.text(strip=True)[:500]
                break

        # Date
        date = None
        time_el = card.css_first("time, [class*='date'], [class*='time']")
        if time_el:
            date = time_el.attributes.get("datetime") or time_el.text(strip=True)

        return NewsArticle(
            title=title,
            url=url,
            source="web",
            published_date=date,
            summary=summary,
            companies_mentioned=[company] if company else [],
        )

    def _matches_filter(
        self,
        article: NewsArticle,
        company: str,
        keywords: Optional[list[str]] = None,
    ) -> bool:
        """Check if article matches company/keyword filters."""
        if not company and not keywords:
            return True

        text = f"{article.title} {article.summary or ''}".lower()

        if company and company.lower() in text:
            return True

        if keywords:
            return any(kw.lower() in text for kw in keywords)

        # If company specified but not found in text, still include
        # (might be a relevant industry article)
        return True if not company else False
