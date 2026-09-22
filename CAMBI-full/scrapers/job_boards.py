"""
Job Board Scraper — competitor hiring signals.

Scrapes career pages and job boards for competitor job postings.
Signals: hiring velocity, team growth areas, new market entry.

Sources:
- Company career pages (direct HTML)
- LinkedIn Jobs (public search, no auth)
- Indeed (public search)
- BuiltIn (tech jobs)

Target: <5% error rate via retries + fallback parsing.
"""

import time
import re
import logging
from typing import Optional
from urllib.parse import urlencode, urlparse, parse_qs

from selectolax.parser import HTMLParser

from .base import BaseScraper
from .config import ScraperConfig
from .models import JobPosting, ScrapeResult, ScrapeStatus

logger = logging.getLogger(__name__)


class JobBoardScraper(BaseScraper):
    """Scrape job postings from career pages and job boards."""

    name = "job_boards"

    async def scrape(
        self,
        target: str,
        company: str = "",
        location: str = "",
        **kwargs,
    ) -> ScrapeResult:
        """
        Scrape job postings for a company.

        Args:
            target: Company career page URL or search query
            company: Company name for context
            location: Location filter
        """
        start = time.monotonic()
        parsed = urlparse(target)

        # Route to appropriate scraper based on URL
        domain = parsed.netloc.lower()
        if "linkedin.com" in domain:
            result = await self._scrape_linkedin(target, company, location)
        elif "indeed.com" in domain:
            result = await self._scrape_indeed(target, company, location)
        elif "glassdoor.com" in domain:
            result = await self._scrape_glassdoor(target, company, location)
        else:
            # Generic career page scraper
            result = await self._scrape_careers_page(target, company)

        result.duration_ms = (time.monotonic() - start) * 1000
        return result

    async def _scrape_linkedin(
        self, url: str, company: str, location: str
    ) -> ScrapeResult:
        """Scrape LinkedIn public job search (no auth required)."""
        params = {"keywords": company}
        if location:
            params["location"] = location

        search_url = f"https://www.linkedin.com/jobs/search?{urlencode(params)}"
        resp = await self._fetch(search_url, rate_limit=2.0)

        if not resp:
            return self._make_result(
                url, ScrapeStatus.FAILED, [], error="Failed to fetch LinkedIn jobs"
            )

        tree = self._parse_html(resp.text)
        postings = []

        # LinkedIn job card selectors
        for card in tree.css(".base-card"):
            title_el = card.css_first(".base-search-card__title")
            company_el = card.css_first(".base-search-card__subtitle")
            location_el = card.css_first(".job-search-card__location")
            link_el = card.css_first("a.base-card__full-link")
            date_el = card.css_first("time")

            if title_el:
                postings.append(
                    JobPosting(
                        company=company or (company_el.text(strip=True) if company_el else ""),
                        title=title_el.text(strip=True),
                        location=location_el.text(strip=True) if location_el else None,
                        url=link_el.attributes.get("href", "") if link_el else None,
                        posted_date=date_el.attributes.get("datetime") if date_el else None,
                        source_site="linkedin",
                    )
                )

        status = ScrapeStatus.SUCCESS if postings else ScrapeStatus.PARTIAL
        return self._make_result(url, status, postings)

    async def _scrape_indeed(
        self, url: str, company: str, location: str
    ) -> ScrapeResult:
        """Scrape Indeed public job search."""
        params = {"q": company, "l": location} if location else {"q": company}
        search_url = f"https://www.indeed.com/jobs?{urlencode(params)}"
        resp = await self._fetch(search_url, rate_limit=3.0)

        if not resp:
            return self._make_result(
                url, ScrapeStatus.FAILED, [], error="Failed to fetch Indeed jobs"
            )

        tree = self._parse_html(resp.text)
        postings = []

        for card in tree.css(".job_seen_beacon, .resultContent"):
            title_el = card.css_first(".jobTitle a, .jcs-JobTitle")
            company_el = card.css_first(".companyName, .company")
            location_el = card.css_first(".companyLocation, .location")
            snippet_el = card.css_first(".job-snippet, .jobCardShelfContainer")

            if title_el:
                postings.append(
                    JobPosting(
                        company=company or (company_el.text(strip=True) if company_el else ""),
                        title=title_el.text(strip=True),
                        location=location_el.text(strip=True) if location_el else None,
                        url=f"https://indeed.com{title_el.attributes.get('href', '')}" if title_el.attributes.get("href") else None,
                        description_snippet=snippet_el.text(strip=True)[:200] if snippet_el else None,
                        source_site="indeed",
                    )
                )

        status = ScrapeStatus.SUCCESS if postings else ScrapeStatus.PARTIAL
        return self._make_result(url, status, postings)

    async def _scrape_glassdoor(
        self, url: str, company: str, location: str
    ) -> ScrapeResult:
        """Scrape Glassdoor public job search."""
        params = {"sc.keyword": company}
        if location:
            params["locT"] = ""
            params["locId"] = ""

        search_url = f"https://www.glassdoor.com/Job/jobs.htm?{urlencode(params)}"
        resp = await self._fetch(search_url, rate_limit=3.0)

        if not resp:
            return self._make_result(
                url, ScrapeStatus.FAILED, [], error="Failed to fetch Glassdoor jobs"
            )

        tree = self._parse_html(resp.text)
        postings = []

        for card in tree.css("[data-test='jobListing'], .JobCard_jobCardContainer__arQkV"):
            title_el = card.css_first("a[data-test='job-title'], .JobCard_jobTitle__GLyJ1")
            company_el = card.css_first("[data-test='employer-name'], .EmployerProfile_compactEmployerName__LE242")
            location_el = card.css_first("[data-test='emp-location'], .JobCard_jobLocation__RDTKz")

            if title_el:
                postings.append(
                    JobPosting(
                        company=company or (company_el.text(strip=True) if company_el else ""),
                        title=title_el.text(strip=True),
                        location=location_el.text(strip=True) if location_el else None,
                        url=f"https://glassdoor.com{title_el.attributes.get('href', '')}" if title_el.attributes.get("href") else None,
                        source_site="glassdoor",
                    )
                )

        status = ScrapeStatus.SUCCESS if postings else ScrapeStatus.PARTIAL
        return self._make_result(url, status, postings)

    async def _scrape_careers_page(
        self, url: str, company: str
    ) -> ScrapeResult:
        """Scrape a company's direct careers page (generic)."""
        resp = await self._fetch(url, rate_limit=1.0)

        if not resp:
            return self._make_result(
                url, ScrapeStatus.FAILED, [], error="Failed to fetch careers page"
            )

        tree = self._parse_html(resp.text)
        postings = []

        # Generic job listing selectors (covers most career page frameworks)
        selectors = [
            "[class*='job-listing'], [class*='job-card'], [class*='position']",
            "tr[data-job-id], div[data-job-id]",
            ".career-job, .opening, .role",
            "article[class*='job'], li[class*='job']",
        ]

        for selector in selectors:
            for card in tree.css(selector):
                # Try multiple title patterns
                title = None
                for title_sel in [
                    "h2, h3, h4",
                    "a[class*='title'], a[class*='job']",
                    "[class*='title'], [class*='position-name']",
                ]:
                    title_el = card.css_first(title_sel)
                    if title_el:
                        title = title_el.text(strip=True)
                        break

                if not title or len(title) < 3:
                    continue

                # Extract link
                link_el = card.css_first("a[href]")
                href = link_el.attributes.get("href", "") if link_el else ""
                if href and not href.startswith("http"):
                    from urllib.parse import urljoin
                    href = urljoin(url, href)

                postings.append(
                    JobPosting(
                        company=company,
                        title=title,
                        url=href if href else None,
                        source_site="company_careers",
                    )
                )

        status = ScrapeStatus.SUCCESS if postings else ScrapeStatus.PARTIAL
        return self._make_result(url, status, postings)
