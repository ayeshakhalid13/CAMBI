"""
Robots.txt compliance middleware — fetches and caches robots.txt per domain.
"""
import logging
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

logger = logging.getLogger(__name__)


class RobotsTxtMiddleware:
    """Ensures robots.txt is respected for every domain we crawl."""

    def __init__(self):
        self._parsers: dict[str, RobotFileParser] = {}

    def _get_parser(self, domain: str) -> RobotFileParser:
        if domain not in self._parsers:
            rp = RobotFileParser()
            robots_url = f"https://{domain}/robots.txt"
            rp.set_url(robots_url)
            try:
                rp.read()
                logger.debug(f"Loaded robots.txt for {domain}")
            except Exception:
                logger.warning(f"Failed to fetch robots.txt for {domain}, allowing all")
                rp.allow_all = True
            self._parsers[domain] = rp
        return self._parsers[domain]

    def process_request(self, request, spider):
        domain = urlparse(request.url).netloc
        rp = self._get_parser(domain)
        user_agent = request.headers.get("User-Agent", b"").decode()

        if not rp.can_fetch(user_agent, request.url):
            logger.info(f"Blocked by robots.txt: {request.url}")
            from scrapy.exceptions import IgnoreRequest
            raise IgnoreRequest(f"Blocked by robots.txt: {request.url}")
