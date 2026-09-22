"""Data normalization layer for scraped data."""
from datetime import datetime
from typing import Any, Optional
import re
import logging

logger = logging.getLogger(__name__)


class DataNormalizer:
    """Normalize and standardize scraped competitor data."""

    def normalize_competitor_name(self, name: str) -> str:
        """Standardize competitor name format."""
        if not name:
            return ""
        name = name.strip()
        name = re.sub(r"\s+", " ", name)
        return name.title()

    def normalize_pricing(
        self,
        price: Optional[float],
        currency: str = "USD",
        billing_period: str = "monthly",
    ) -> dict[str, Any]:
        """Normalize pricing data to standard format."""
        if price is None:
            return {"price": None, "currency": currency, "period": billing_period}

        # Convert to cents for precision
        price_cents = int(round(price * 100))

        return {
            "price": price_cents / 100,
            "currency": currency.upper(),
            "period": billing_period.lower(),
        }

    def normalize_date(self, date_str: Optional[str]) -> Optional[datetime]:
        """Parse various date formats into datetime."""
        if not date_str:
            return None

        formats = [
            "%Y-%m-%d",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S%z",
            "%d/%m/%Y",
            "%m/%d/%Y",
            "%B %d, %Y",
            "%b %d, %Y",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt)
            except ValueError:
                continue

        logger.warning(f"Could not parse date: {date_str}")
        return None

    def normalize_product_features(self, features: Any) -> list[str]:
        """Normalize feature list to consistent format."""
        if not features:
            return []
        if isinstance(features, str):
            return [f.strip() for f in features.split(",") if f.strip()]
        if isinstance(features, list):
            return [str(f).strip() for f in features if f]
        return []
