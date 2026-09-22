"""
Pricing Scraper — competitor pricing intelligence.

Scrapes competitor pricing pages for tier names, prices, and feature lists.
P0 source: pricing is the most valuable competitive intelligence signal.

Targets: public pricing pages (no auth required per ToS analysis).
Strategy: HTML parsing first, raw text fallback for AI-powered extraction.

Target: <5% error rate via retries + multi-strategy parsing.
"""

import time
import re
import logging
from typing import Optional

from selectolax.parser import HTMLParser

from .base import BaseScraper
from .config import ScraperConfig
from .models import PricingData, PricingTier, ScrapeResult, ScrapeStatus

logger = logging.getLogger(__name__)

# Common price patterns
PRICE_PATTERNS = [
    r"\$(\d+(?:\.\d{2})?)\s*/\s*(month|mo|year|yr|annual)",
    r"\$(\d+(?:\.\d{2})?)\s*(?:per|/)\s*(month|mo|year|yr|annual)",
    r"[€£](\d+(?:\.\d{2})?)\s*/\s*(month|mo|year|yr|annual)",
    r"(\d+(?:\.\d{2})?)\s*(?:USD|EUR|GBP)\s*/\s*(month|mo|year|yr)",
    r"From\s*\$(\d+(?:\.\d{2})?)",
    r"Starting\s*(?:at|from)\s*\$(\d+(?:\.\d{2})?)",
]

# Common tier name patterns
TIER_KEYWORDS = [
    "free", "starter", "basic", "standard", "pro", "professional",
    "business", "enterprise", "team", "growth", "scale", "premium",
    "plus", "advanced", "ultimate", "unlimited",
]


class PricingScraper(BaseScraper):
    """Scrape competitor pricing pages."""

    name = "pricing"

    async def scrape(
        self,
        target: str,
        company: str = "",
        **kwargs,
    ) -> ScrapeResult:
        """
        Scrape a pricing page.

        Args:
            target: URL of the pricing page
            company: Company name for context
        """
        start = time.monotonic()

        resp = await self._fetch(target, rate_limit=1.0)
        if not resp:
            result = self._make_result(
                target, ScrapeStatus.FAILED, [],
                error="Failed to fetch pricing page"
            )
            result.duration_ms = (time.monotonic() - start) * 1000
            return result

        tree = self._parse_html(resp.text)

        # Strategy 1: Structured pricing card parsing
        pricing_data = self._parse_pricing_cards(tree, company, target)

        # Strategy 2: If no cards found, try table-based pricing
        if not pricing_data.tiers:
            pricing_data = self._parse_pricing_table(tree, company, target)

        # Strategy 3: Fallback — extract raw text for AI parsing
        if not pricing_data.tiers:
            pricing_data = self._extract_raw_pricing(tree, company, target)

        status = (
            ScrapeStatus.SUCCESS if pricing_data.tiers
            else ScrapeStatus.PARTIAL if pricing_data.raw_text
            else ScrapeStatus.FAILED
        )

        result = self._make_result(target, status, [pricing_data])
        result.duration_ms = (time.monotonic() - start) * 1000
        return result

    def _parse_pricing_cards(
        self, tree: HTMLParser, company: str, url: str
    ) -> PricingData:
        """Parse pricing from card-based layouts (most common)."""
        tiers = []
        has_free = False
        has_enterprise = False

        # Common pricing card selectors
        card_selectors = [
            "[class*='pricing-card'], [class*='price-card'], [class*='plan-card']",
            "[class*='tier'], [class*='package'], [class*='plan']",
            "[data-plan], [data-tier], [data-pricing]",
            ".pricing-col, .plan-col, .pricing-tier",
        ]

        for selector in card_selectors:
            cards = tree.css(selector)
            if len(cards) >= 2:  # Need at least 2 tiers to be a pricing page
                for card in cards:
                    tier = self._extract_tier_from_card(card)
                    if tier:
                        tiers.append(tier)
                        name_lower = tier.name.lower()
                        if "free" in name_lower or "trial" in name_lower:
                            has_free = True
                        if "enterprise" in name_lower or "custom" in name_lower:
                            has_enterprise = True
                if tiers:
                    break

        return PricingData(
            company=company,
            url=url,
            tiers=tiers,
            has_free_tier=has_free,
            enterprise_available=has_enterprise,
        )

    def _extract_tier_from_card(self, card) -> Optional[PricingTier]:
        """Extract tier data from a single pricing card element."""
        # Get tier name
        name = None
        for sel in ["h2, h3, h4", "[class*='name'], [class*='title']", "strong, b"]:
            name_el = card.css_first(sel)
            if name_el:
                name = name_el.text(strip=True)
                if name and len(name) < 50:
                    break
                name = None

        if not name:
            return None

        # Get price
        price = None
        currency = "USD"
        billing = "monthly"
        for sel in ["[class*='price'], [class*='amount']", ".price", ".amount"]:
            price_el = card.css_first(sel)
            if price_el:
                price_text = price_el.text(strip=True)
                price, currency, billing = self._parse_price_text(price_text)
                if price is not None:
                    break

        # Get features
        features = []
        for li in card.css("li, [class*='feature']"):
            text = li.text(strip=True)
            if text and len(text) > 3 and len(text) < 200:
                features.append(text)

        # Check for "popular" badge
        is_popular = bool(card.css("[class*='popular'], [class*='recommended'], [class*='best']"))

        return PricingTier(
            name=name,
            price=price,
            currency=currency,
            billing_period=billing,
            features=features,
            is_popular=is_popular,
        )

    def _parse_pricing_table(
        self, tree: HTMLParser, company: str, url: str
    ) -> PricingData:
        """Parse pricing from table-based layouts."""
        tiers = []

        for table in tree.css("table"):
            rows = table.css("tr")
            if len(rows) < 2:
                continue

            # First row often has tier names
            header_row = rows[0]
            headers = [th.text(strip=True) for th in header_row.css("th, td")]

            # Check if this looks like a pricing table
            if not any(kw in " ".join(headers).lower() for kw in TIER_KEYWORDS):
                continue

            # Extract tiers from headers
            for i, header in enumerate(headers):
                if not header or header.lower() in ("feature", "features", ""):
                    continue

                # Find price in subsequent rows
                price = None
                for row in rows[1:]:
                    cells = row.css("td, th")
                    if len(cells) > i:
                        cell_text = cells[i].text(strip=True)
                        parsed_price, currency, billing = self._parse_price_text(cell_text)
                        if parsed_price is not None:
                            price = parsed_price
                            break

                tiers.append(PricingTier(
                    name=header,
                    price=price,
                    currency=currency if price else "USD",
                    billing_period=billing if price else "monthly",
                ))

        return PricingData(
            company=company,
            url=url,
            tiers=tiers,
            has_free_tier=any("free" in t.name.lower() for t in tiers),
            enterprise_available=any("enterprise" in t.name.lower() for t in tiers),
        )

    def _extract_raw_pricing(
        self, tree: HTMLParser, company: str, url: str
    ) -> PricingData:
        """Fallback: extract raw text containing pricing signals."""
        # Remove scripts and styles
        for tag in tree.css("script, style, nav, footer, header"):
            tag.decompose()

        body = tree.body
        if not body:
            return PricingData(company=company, url=url)

        raw_text = body.text(separator="\n", strip=True)
        # Keep only lines with price signals
        price_lines = []
        for line in raw_text.split("\n"):
            line = line.strip()
            if not line or len(line) < 5:
                continue
            if re.search(r"\$\d+", line) or any(kw in line.lower() for kw in TIER_KEYWORDS):
                price_lines.append(line)

        return PricingData(
            company=company,
            url=url,
            raw_text="\n".join(price_lines[:50]),  # cap at 50 lines
        )

    def _parse_price_text(self, text: str) -> tuple[Optional[float], str, str]:
        """Parse a price string into (amount, currency, billing_period)."""
        if not text:
            return None, "USD", "monthly"

        for pattern in PRICE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                price = float(match.group(1))
                period = match.group(2).lower()

                # Normalize billing period
                if period in ("month", "mo"):
                    billing = "monthly"
                elif period in ("year", "yr", "annual"):
                    billing = "annual"
                else:
                    billing = "monthly"

                # Detect currency
                if "€" in text or "eur" in text.lower():
                    currency = "EUR"
                elif "£" in text or "gbp" in text.lower():
                    currency = "GBP"
                else:
                    currency = "USD"

                return price, currency, billing

        return None, "USD", "monthly"
