"""HTTP API for the search UI.

    uv run uvicorn partscan.api.app:app --reload

GET /api/search?q=...&form=&package=&in_stock=1&original_only=1&shop=&limit=30
GET /api/parts/{part_key}
GET /api/shops
POST /api/bom {"text": "...", "policy": "any|no_copy|original", "part_keys": {"0": "chip:..."}}
"""

from __future__ import annotations

import os
from pathlib import Path

from typing import Literal

import yaml
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from partscan.api import images
from partscan.bom.optimize import BomOptimizer
from partscan.bom.parse import parse_bom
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
optimizer = BomOptimizer(engine)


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


@app.get("/api/img")
async def image(url: str = Query(..., max_length=1000)) -> Response:
    try:
        body, content_type = await run_in_threadpool(images.fetch, url)
    except images.ImageError as error:
        raise HTTPException(error.status, "image unavailable") from None
    return Response(body, media_type=content_type,
                    headers={"Cache-Control": "public, max-age=2592000, immutable"})


@app.get("/api/stats")
def stats() -> dict:
    return engine.stats()


@app.get("/api/shops")
def shops() -> dict:
    return SHOPS


class BomRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=20_000, description="CSV with qty/part columns, or one item per line")
    policy: Literal["any", "no_copy", "original"] = "any"
    part_keys: dict[int, str] = Field(default_factory=dict, description="line index -> part_key the user picked")


@app.post("/api/bom")
def bom(req: BomRequest) -> dict:
    lines = parse_bom(req.text)
    if not lines:
        raise HTTPException(400, "no BOM lines found")
    if len(lines) > 100:
        raise HTTPException(400, "at most 100 BOM lines")
    return optimizer.optimize(lines, req.policy, req.part_keys)
