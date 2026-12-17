"""Scrapy settings: polite, direct-connection, cached, resumable."""

BOT_NAME = "partscan"
SPIDER_MODULES = ["partscan.spiders"]
NEWSPIDER_MODULE = "partscan.spiders"

# Iranian shops reset connections that arrive via the VPN's foreign exit, so never use
# HTTP(S)_PROXY from the environment.
HTTPPROXY_ENABLED = False

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
DEFAULT_REQUEST_HEADERS = {
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "fa-IR,fa;q=0.9,en;q=0.8",
}
ROBOTSTXT_OBEY = True

# Politeness: one request at a time per shop, ~1 s apart, slowed further if the shop slows down.
CONCURRENT_REQUESTS = 16
CONCURRENT_REQUESTS_PER_DOMAIN = 1
DOWNLOAD_DELAY = 1.0
DOWNLOAD_DELAY_JITTER = 0.5
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 1.0
AUTOTHROTTLE_MAX_DELAY = 30.0
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0
DOWNLOAD_TIMEOUT = 30

RETRY_ENABLED = True
RETRY_TIMES = 3
RETRY_HTTP_CODES = [429, 500, 502, 503, 504, 522, 524, 408]

# Raw responses on disk: re-running a spider re-parses offline. Never expires during the demo build;
# pass `-s HTTPCACHE_ENABLED=False` (or delete .scrapy/httpcache/<spider>) to refetch.
HTTPCACHE_ENABLED = True
HTTPCACHE_EXPIRATION_SECS = 0
HTTPCACHE_DIR = "httpcache"
HTTPCACHE_IGNORE_HTTP_CODES = [403, 429, 500, 502, 503, 504]
HTTPCACHE_STORAGE = "scrapy.extensions.httpcache.FilesystemCacheStorage"
HTTPCACHE_GZIP = True

DOWNLOADER_MIDDLEWARES = {
    "partscan.middlewares.BlockDetectionMiddleware": 950,
}
ITEM_PIPELINES = {
    "partscan.pipelines.ValidatePipeline": 100,
    "partscan.pipelines.SQLitePipeline": 300,
}
PARTSCAN_DB = "data/parts.db"

# Stop a spider after this many consecutive block signals (403 / WAF / challenge page).
PARTSCAN_MAX_BLOCKS = 5

LOG_LEVEL = "INFO"
FEED_EXPORT_ENCODING = "utf-8"
REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
MEMUSAGE_ENABLED = False
