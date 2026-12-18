"""One error shape for the API: a stable, language-neutral `code` (the web app maps it to Persian).

    {"code": "bom_too_many_lines", "field": "text", "message": "at most 300 BOM lines", "detail": "at most 300 BOM lines"}

`message` is English for logs and developers; the interface never renders it. `detail` repeats `message` so older
clients that read FastAPI's default key keep working. Law L1 (docs/specs, .claude/rules/persian-user-errors.md).
"""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ApiProblem(Exception):
    def __init__(self, status: int, code: str, *, field: str | None = None, message: str = "") -> None:
        super().__init__(f"{code}: {message}")
        self.status, self.code, self.field, self.message = status, code, field, message or code.replace("_", " ")


def body(code: str, field: str | None, message: str) -> dict[str, Any]:
    return {"code": code, "field": field, "message": message, "detail": message}


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiProblem)
    async def _problem(_: Request, exc: ApiProblem) -> JSONResponse:
        return JSONResponse(body(exc.code, exc.field, exc.message), status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = exc.errors()
        first = errors[0] if errors else {}
        loc = [str(p) for p in first.get("loc", []) if p not in ("body", "query")]
        field = ".".join(loc) or None
        code = "invalid_request"
        if first.get("type") == "string_too_long" and loc[:1] == ["text"]:
            code = "bom_text_too_long"
        elif first.get("type") == "too_long" and loc[:1] == ["lines"]:
            code = "bom_too_many_lines"
        content = body(code, field, first.get("msg", "invalid request"))
        content["detail"] = jsonable(errors)
        return JSONResponse(content, status_code=422)


def jsonable(errors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [{k: (v if isinstance(v, (str, int, float, list, tuple, type(None))) else str(v)) for k, v in e.items() if k != "ctx"} for e in errors]
