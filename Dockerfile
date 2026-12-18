# API image: FastAPI search + BOM service over the crawled SQLite database (read-only).
# The crawler (Scrapy) is not part of this image; it runs on a workstation and produces data/parts.db.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=UTC \
    PARTSCAN_DB=/data/parts.db \
    PARTSCAN_IMG_CACHE=/cache/img

WORKDIR /app

# No apt-get here: the health probe below uses Python, so the build needs no Debian mirror
# (which is unreachable or very slow from some Iranian networks).
RUN groupadd --system --gid 10001 app \
    && useradd --system --uid 10001 --gid app --home-dir /app --shell /usr/sbin/nologin app \
    && mkdir -p /cache/img && chown -R app:app /cache

COPY requirements-api.txt /app/requirements-api.txt
# Try each index in turn so a build does not depend on one registry (same pattern as the ParsPardaz
# projects). Override with --build-arg PIP_MIRRORS="..." where the default list is unreachable.
ARG PIP_MIRRORS="https://pypi.org/simple https://mirrors.aliyun.com/pypi/simple/ https://pypi.tuna.tsinghua.edu.cn/simple/"
RUN set -eu; \
    installed=0; \
    for index in $PIP_MIRRORS; do \
      echo "==> pip install via $index"; \
      if pip install --no-cache-dir --retries 2 --timeout 20 --index-url "$index" -r requirements-api.txt; then installed=1; break; fi; \
      echo "==> $index failed, trying the next index"; \
    done; \
    [ "$installed" = 1 ]

COPY partscan /app/partscan
COPY data/shops.yaml /app/data/shops.yaml
COPY data/seeds /app/data/seeds
COPY data/eval/report.json /app/data/eval/report.json

USER app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --retries=5 CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=4)"]
CMD ["uvicorn", "partscan.api.app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
