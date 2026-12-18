"""HTTP API for the search UI.

    uv run uvicorn partscan.api.app:app --reload

GET /api/search?q=...&form=&package=&in_stock=1&original_only=1&shop=&limit=30
GET /api/parts/{part_key}
GET /api/shops
POST /api/bom {"text": "...", "policy": "any|no_copy|original", "part_keys": {"0": "chip:..."}}
POST /api/bom {"lines": [{"qty": 2, "query": "NE555P"}], "policy": "any"}
POST /api/bom/import  multipart file (xlsx, xlsm, csv, tsv, txt) -> a preview of the lines found (nothing is stored)
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path

from typing import Literal

import yaml
from fastapi import FastAPI, File, Form, HTTPException, Query, Request, Response, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from partscan.api import errors, images
from partscan.api.errors import ApiProblem
from partscan.bom.optimize import BomOptimizer
from partscan.bom.parse import BomLine, parse_bom
from partscan.bom.spreadsheet import MAX_FILE, ORDER_LINES, ImportProblem, import_bom, worker
from partscan.search.engine import Filters, SearchEngine

DB = os.environ.get("PARTSCAN_DB", "data/parts.db")
SHOPS = yaml.safe_load(Path("data/shops.yaml").read_text(encoding="utf-8"))

app = FastAPI(title="partscan", version="0.1.0")
errors.install(app)
log = logging.getLogger("partscan.import")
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
    q: str = Query("", max_length=200),
    form: str = "",
    package: str = "",
    in_stock: bool = False,
    original_only: bool = False,
    shop: str = "",
    category: str = "",
    sort: Literal["relevance", "price", "shops"] = "relevance",
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0, le=5000),
) -> dict:
    filters = Filters(form=form, package=package, in_stock=in_stock, original_only=original_only, shop=shop,
                      category=category)
    return engine.search(q, filters, limit, offset, sort)


@app.get("/api/suggest")
def suggest(q: str = Query("", max_length=100)) -> dict:
    return engine.suggest(q)


@app.get("/api/categories")
def categories() -> list[dict]:
    return engine.categories()


@app.get("/api/popular")
def popular(category: str = "", limit: int = Query(12, ge=1, le=48)) -> list[dict]:
    return engine.popular(limit, category)


@app.get("/api/shop-stats")
def shop_stats() -> list[dict]:
    return engine.shops()


@app.get("/api/evidence")
def evidence() -> dict:
    """Grouping quality vs. Torob (data/eval/report.json), for the how-it-works page."""
    path = Path("data/eval/report.json")
    if not path.exists():
        raise HTTPException(404, "no evaluation report")
    report = json.loads(path.read_text(encoding="utf-8"))
    clusters = report["torob_clusters"]
    return {"torob": clusters["torob"], "ours": clusters["ours_on_torob_titles"], "offers": clusters["offers"],
            "groups": len(clusters["per_cluster"]), "splits": report["torob_search_splits"].get("total", {}),
            "our_data": report.get("our_data", {})}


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


MAX_BOM_LINES = ORDER_LINES


class BomLineIn(BaseModel):
    qty: int = Field(..., ge=1, le=100_000)
    query: str = Field(..., min_length=1, max_length=500)
    note: str = Field("", max_length=500)


class BomRequest(BaseModel):
    text: str | None = Field(None, min_length=1, max_length=20_000, description="CSV with qty/part columns, or one item per line")
    lines: list[BomLineIn] | None = Field(None, max_length=MAX_BOM_LINES, description="structured lines, as returned by /api/bom/import")
    policy: Literal["any", "no_copy", "original"] = "any"
    part_keys: dict[int, str] = Field(default_factory=dict, description="line index -> part_key the user picked")


@app.post("/api/bom")
def bom(req: BomRequest) -> dict:
    if (req.text is None) == (req.lines is None):
        raise ApiProblem(422, "invalid_request", field="text", message="send exactly one of text or lines")
    if req.lines is not None:
        lines = [BomLine(ln.qty, ln.query.strip(), ln.note, raw=ln.query) for ln in req.lines if ln.query.strip()]
    else:
        lines = parse_bom(req.text)
    if not lines:
        raise ApiProblem(400, "bom_empty", field="text", message="no BOM lines found")
    if len(lines) > MAX_BOM_LINES:
        raise ApiProblem(400, "bom_too_many_lines", field="text", message=f"at most {MAX_BOM_LINES} BOM lines")
    return optimizer.optimize(lines, req.policy, req.part_keys)


IMPORT_SLOTS = threading.Semaphore(3)  # parses running at once; released when the parse really ends
IMPORT_DEADLINE = 5.0  # seconds
# A file can make the spreadsheet library run out of memory, which ends the whole process. Each import therefore runs in a
# worker process: if it dies, the API answers import_too_many_rows and starts a fresh worker. Off (threads) only for tests.
IMPORT_ISOLATED = os.environ.get("PARTSCAN_IMPORT_ISOLATION", "1") != "0"
IMPORT_THREADS = ThreadPoolExecutor(max_workers=3, thread_name_prefix="bom-import")
_import_procs: ProcessPoolExecutor | None = None
_import_procs_lock = threading.Lock()


def _procs() -> ProcessPoolExecutor:
    global _import_procs
    with _import_procs_lock:
        if _import_procs is None:
            _import_procs = ProcessPoolExecutor(max_workers=3, initializer=worker.initialize)
        return _import_procs


def _drop_procs(broken: ProcessPoolExecutor | None) -> None:
    global _import_procs
    with _import_procs_lock:
        if _import_procs is broken:
            _import_procs = None
    if broken is not None:
        broken.shutdown(wait=False, cancel_futures=True)


def _submit_isolated(data: bytes, options: dict) -> tuple[ProcessPoolExecutor, object]:
    """Submit one import to the worker pool; a pool that broke a moment ago (a neighbour's file killed a worker) is replaced once."""
    for _ in range(2):
        procs = _procs()
        try:
            return procs, procs.submit(worker.run, data, options)
        except BrokenProcessPool:
            _drop_procs(procs)
    raise ImportProblem("import_unavailable", field=None, message="the import workers cannot start", status=503)


HEALTH_PROBE = b"part,qty" + bytes([13, 10]) + b"NE555P,1" + bytes([13, 10])


async def _pool_is_healthy() -> bool:
    """A tiny known-good file through a fresh pool: tells a file that kills workers from workers that cannot start."""
    procs = _procs()
    try:
        status, _ = await asyncio.wait_for(asyncio.wrap_future(procs.submit(worker.run, HEALTH_PROBE, {})), 3.0)
        return status == "ok"
    except (BrokenProcessPool, asyncio.TimeoutError):
        _drop_procs(procs)
        return False


async def _await_isolated(procs: ProcessPoolExecutor, running: object, data: bytes, options: dict):
    """Wait for a worker's answer. If the pool broke, run the file once more on a fresh pool (the worker may have died on a
    neighbour's file). A second death means this file kills workers: import_too_many_rows. If a known-good file cannot be
    read either, the workers cannot start: import_unavailable (503), so nobody is told a good file is too big."""
    try:
        return await asyncio.shield(asyncio.wrap_future(running))
    except BrokenProcessPool:
        _drop_procs(procs)
    procs, running = _submit_isolated(data, options)
    try:
        return await asyncio.shield(asyncio.wrap_future(running))
    except BrokenProcessPool:
        _drop_procs(procs)
        if not await _pool_is_healthy():
            raise ImportProblem("import_unavailable", field=None, message="the import workers cannot start", status=503) from None
        raise ImportProblem("import_too_many_rows", message="the file could not be read safely") from None


@app.post("/api/bom/import")
async def bom_import(
    request: Request,
    file: UploadFile = File(...),
    sheet: str | None = Form(None, max_length=100),
    header_row: int | None = Form(None, ge=1, le=100),
    mapping: str | None = Form(None, max_length=2000, description='JSON {"<column index>": "<role>"}'),
    boards: int = Form(1, ge=1, le=1000),
    include_hidden: bool = Form(False),
    include_dnp: bool = Form(False),
) -> dict:
    started = time.perf_counter()
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_FILE + 64 * 1024:
        raise ApiProblem(413, "import_file_too_large", field="file")
    data = await file.read(MAX_FILE + 1)
    outcome, code, kind, lines = "ok", "", "", 0
    try:
        cols: dict[int, str] | None = None
        if mapping:
            try:
                raw = json.loads(mapping)
                cols = {int(k): str(v) for k, v in raw.items()}
            except (ValueError, AttributeError):
                raise ApiProblem(422, "invalid_request", field="mapping", message="mapping must be a JSON object of column index to role") from None
        slots = IMPORT_SLOTS
        give_up = time.monotonic() + IMPORT_DEADLINE
        while not slots.acquire(blocking=False):
            if time.monotonic() >= give_up:
                raise ApiProblem(504, "import_timeout", field="file", message="too many imports at once")
            await asyncio.sleep(0.02)
        # A running parse cannot be cancelled: the slot is freed when it really ends, not when the deadline passes.
        options = dict(sheet=sheet, header_row=header_row, mapping=cols, boards=boards,
                       include_hidden=include_hidden, include_dnp=include_dnp)
        procs = None
        try:
            if IMPORT_ISOLATED:
                procs, running = _submit_isolated(data, options)
            else:
                running = IMPORT_THREADS.submit(import_bom, data, **options)
        except BaseException:
            slots.release()
            raise
        running.add_done_callback(lambda f: (slots.release(), f.cancelled() or f.exception()))
        try:
            waiting = _await_isolated(procs, running, data, options) if procs else asyncio.shield(asyncio.wrap_future(running))
            result = await asyncio.wait_for(waiting, IMPORT_DEADLINE)
        except asyncio.TimeoutError:
            raise ApiProblem(504, "import_timeout", field="file", message="the file took too long to read") from None
        if procs:
            status, payload = result
            if status == "problem":
                problem_code, problem_field, problem_message, problem_status = payload
                raise ImportProblem(problem_code, field=problem_field, message=problem_message, status=problem_status)
            preview = payload
        else:
            preview = result
        kind, lines = preview["file"]["kind"], len(preview["lines"])
        return preview
    except ImportProblem as exc:
        outcome, code = "error", exc.code
        raise ApiProblem(exc.status, exc.code, field=exc.field, message=exc.message) from None
    except ApiProblem as exc:
        outcome, code = "error", exc.code
        raise
    finally:
        # one structured line per import: no file name, no content (law L11)
        log.info(json.dumps({"event": "bom_import", "outcome": outcome, "code": code, "kind": kind, "bytes": len(data), "lines": lines,
                             "ms": round((time.perf_counter() - started) * 1000)}))
