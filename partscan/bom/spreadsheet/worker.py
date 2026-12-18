"""Run one import in a separate process, so a file that makes the spreadsheet library run out of memory ends that
process and not the API (docs/specs/2026-12-18-excel-bom-import-spec.md, section 16).

The parent submits `run(data, options)` to a ProcessPoolExecutor created with `initialize` as its initializer. A refusal
comes back as a plain tuple because ImportProblem does not survive pickling; a dead worker (BrokenProcessPool) means the
file was hostile or far too big and is reported as import_too_many_rows.
"""

from __future__ import annotations

from typing import Any

from . import import_bom
from .guard import ImportProblem

MEMORY_LIMIT = 1024 * 1024 * 1024  # address space of one import worker, where the OS supports a limit (Linux, the Docker image)


def initialize() -> None:
    try:
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT, MEMORY_LIMIT))
    except (ImportError, ValueError, OSError):
        pass  # Windows has no setrlimit; the abort-and-report path below still protects the API


def run(data: bytes, options: dict[str, Any]) -> tuple[str, Any]:
    try:
        return "ok", import_bom(data, **options)
    except ImportProblem as exc:
        return "problem", (exc.code, exc.field, exc.message, exc.status)
