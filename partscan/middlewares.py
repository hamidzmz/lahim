"""Stop politely when a shop pushes back, instead of working around it."""

from __future__ import annotations

from scrapy.exceptions import CloseSpider, IgnoreRequest

CHALLENGE_MARKERS = (
    b"cf-chl-",
    b"challenge-platform",
    b"verify you are human",
    b"just a moment",
    b"arvancloud",
    b"the requested url was rejected",
    "آیا شما یک ربات هستید".encode(),
)


class BlockDetectionMiddleware:
    """Count consecutive 403s / challenge pages per spider; close the spider past the limit."""

    def __init__(self, crawler):
        self.crawler = crawler
        self.max_blocks = crawler.settings.getint("PARTSCAN_MAX_BLOCKS", 5)
        self.streak = 0

    @classmethod
    def from_crawler(cls, crawler):
        return cls(crawler)

    def process_response(self, request, response):
        spider = self.crawler.spider
        head = response.body[:20000].lower()
        if response.status == 200 and not response.body.strip():
            spider.logger.warning("Empty body on %s, not caching", request.url)
            raise IgnoreRequest(f"empty body on {request.url}")
        blocked = response.status == 403 or (
            len(response.body) < 60000 and any(marker in head for marker in CHALLENGE_MARKERS)
        )
        if not blocked:
            self.streak = 0
            return response
        self.streak += 1
        spider.logger.warning("Block signal %s on %s (streak %d)", response.status, request.url, self.streak)
        if self.streak >= self.max_blocks:
            raise CloseSpider(f"blocked: {self.streak} consecutive block signals")
        raise IgnoreRequest(f"block signal on {request.url}")
