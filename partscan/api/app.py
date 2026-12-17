"""HTTP API for the search UI.

    uv run uvicorn partscan.api.app:app --reload

GET /api/search?q=...&form=&package=&in_stock=1&original_only=1&shop=&limit=30
GET /api/parts/{part_key}
GET /api/shops
"""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from partscan.search.engine import Filters, SearchEngine

DB = os.environ.get("PARTSCAN_DB", "data/parts.db")
SHOPS = yaml.safe_load(Path("data/shops.yaml").read_text(encoding="utf-8"))

app = FastAPI(title="partscan", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("PARTSCAN_CORS", "http://localhost:3000").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
engine = SearchEngine(DB)


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.get("/api/search")
def search(
    q: str = Query(..., min_length=1, max_length=200),
    form: str = "",
    package: str = "",
    in_stock: bool = False,
    original_only: bool = False,
    shop: str = "",
    limit: int = Query(30, ge=1, le=100),
) -> dict:
    filters = Filters(form=form, package=package, in_stock=in_stock, original_only=original_only, shop=shop)
    return engine.search(q, filters, limit)


@app.get("/api/parts/{part_key:path}")
def part(part_key: str) -> dict:
    result = engine.part(part_key)
    if result is None:
        raise HTTPException(404, "part not found")
    return result


@app.get("/api/shops")
def shops() -> dict:
    return SHOPS
