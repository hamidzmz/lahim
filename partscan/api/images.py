"""Serve shop product photos through our own origin.

Shop CDNs reset connections from foreign networks and some refuse hot-linking, so the browser never talks
to them directly: the API fetches a photo once over a direct connection, keeps it on disk and serves it with
long cache headers. Only the shops we crawl are allowed (no open proxy), and only images.
"""

from __future__ import annotations

import hashlib
import os
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

ALLOWED_HOSTS = {
    "cdn.ickala.com", "ickala.com", "eshop.eca.ir", "roboeq.ir", "www.skytech.ir", "skytech.ir",
    "voltatech.ir", "electrohertz.ir", "gigaelectronic.ir",
}
CACHE = Path(os.environ.get("PARTSCAN_IMG_CACHE", "data/imgcache"))
MAX_BYTES = 3 * 1024 * 1024
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # direct: never the VPN's foreign exit
_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


class ImageError(Exception):
    def __init__(self, status: int):
        self.status = status


def allowed(url: str) -> bool:
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and parts.hostname in ALLOWED_HOSTS


def fetch(url: str) -> tuple[bytes, str]:
    """(body, content type), from the disk cache or the shop."""
    if not allowed(url):
        raise ImageError(400)
    key = hashlib.sha256(url.encode()).hexdigest()
    body_path, type_path = CACHE / f"{key}.bin", CACHE / f"{key}.type"
    if body_path.exists() and type_path.exists():
        return body_path.read_bytes(), type_path.read_text()
    request = urllib.request.Request(urllib.parse.quote(url, safe=":/?&=%#@+,;~"), headers={"User-Agent": _UA})
    try:
        with _OPENER.open(request, timeout=15) as response:
            content_type = response.headers.get_content_type()
            body = response.read(MAX_BYTES + 1)
    except Exception as error:  # network failures become a 502 for this one image, never a crash
        raise ImageError(502) from error
    if not content_type.startswith("image/") or content_type == "image/svg+xml" or len(body) > MAX_BYTES:
        raise ImageError(415)
    CACHE.mkdir(parents=True, exist_ok=True)
    body_path.write_bytes(body)
    type_path.write_text(content_type)
    return body, content_type
