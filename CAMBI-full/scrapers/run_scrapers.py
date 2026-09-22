"""
Runner script for the three priority scrapers.

Usage:
    python run_scrapers.py --type job --company "Acme Corp" --url "https://acme.com/careers"
    python run_scrapers.py --type pricing --company "Acme Corp" --url "https://acme.com/pricing"
    python run_scrapers.py --type news --company "Acme" --url "https://techcrunch.com/feed/"
"""

import argparse
import asyncio
import json
import sys

from scrapers import JobBoardScraper, PricingScraper, NewsScraper
from scrapers.config import ScraperConfig


async def run(args):
    config = ScraperConfig(
        max_retries=args.retries,
        rate_limit_delay_seconds=args.rate_limit,
        respect_robots_txt=not args.ignore_robots,
    )

    scrapers = {
        "job": JobBoardScraper,
        "pricing": PricingScraper,
        "news": NewsScraper,
    }

    ScraperClass = scrapers[args.type]
    scraper = ScraperClass(config)

    print(f"Starting {args.type} scraper for {args.company}...")
    print(f"Target: {args.url}")

    result = await scraper.scrape(args.url, company=args.company)

    print(f"\nResult: {result.status.value}")
    print(f"Items extracted: {result.item_count}")
    print(f"Duration: {result.duration_ms:.0f}ms")
    print(f"Error rate: {scraper.error_rate:.1f}%")

    if result.error:
        print(f"Error: {result.error}")

    if result.items:
        print(f"\nItems:")
        for i, item in enumerate(result.items[:10], 1):
            if hasattr(item, "title"):
                print(f"  {i}. {item.title}")
            elif hasattr(item, "tiers"):
                print(f"  {i}. {len(item.tiers)} pricing tiers")
            else:
                print(f"  {i}. {item}")

    # Output JSON for programmatic use
    if args.json:
        output = result.model_dump()
        print(f"\nJSON:\n{json.dumps(output, indent=2, default=str)}")

    return result


def main():
    parser = argparse.ArgumentParser(description="Run competitor scrapers")
    parser.add_argument("--type", choices=["job", "pricing", "news"], required=True)
    parser.add_argument("--company", required=True, help="Company name")
    parser.add_argument("--url", required=True, help="Target URL")
    parser.add_argument("--retries", type=int, default=3)
    parser.add_argument("--rate-limit", type=float, default=1.0)
    parser.add_argument("--ignore-robots", action="store_true")
    parser.add_argument("--json", action="store_true", help="Output JSON")

    args = parser.parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
