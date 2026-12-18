"""POST /api/bom/import and the structured-lines form of POST /api/bom: caps, stable error codes, nothing stored."""

from __future__ import annotations

import json
import logging
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from partscan.api import app as api
from partscan.api.app import app

BOM = Path(__file__).parent / "fixtures" / "bom"
MANIFEST = json.loads((BOM / "manifest.json").read_text(encoding="utf-8"))
BY_ID = {(e["id"], e["lang"]): e for e in MANIFEST["files"] if e["file"]}
DB = Path("data/parts.db")
client = TestClient(app)


def upload(entry_id: str, lang: str = "en", **form):
    entry = BY_ID[(entry_id, lang)]
    data = (BOM / "files" / entry["file"]).read_bytes()
    return client.post("/api/bom/import", files={"file": (entry["file"], data, "application/octet-stream")}, data={k: str(v) for k, v in form.items()})


def post_bytes(data: bytes, name: str = "x.xlsx", **form):
    return client.post("/api/bom/import", files={"file": (name, data, "application/octet-stream")}, data={k: str(v) for k, v in form.items()})


def test_import_returns_a_preview_that_matches_the_labels() -> None:
    for lang in ("en", "fa"):
        res = upload("H-02", lang)
        assert res.status_code == 200, res.text
        got, want = res.json(), BY_ID[("H-02", lang)]["expect"]
        assert got["header_row"] == want["header_row"]
        assert {ln["source_row"] for ln in got["lines"]} == {ln["source_row"] for ln in want["lines"]}
        assert got["file"]["kind"] == "xlsx"
        assert got["limits"]["max_lines"] == 300 and got["limits"]["max_import_lines"] == 300
        assert got["sheets"][0]["chosen"]


@pytest.mark.parametrize(
    "entry_id,status,code",
    [
        ("F-03", 400, "import_empty_file"),
        ("F-05", 400, "import_corrupt"),
        ("F-05b", 400, "import_corrupt"),
        ("F-06", 400, "import_encrypted"),
        ("F-07", 400, "import_unsafe"),
        ("F-08", 400, "import_unsafe"),
        ("F-08b", 400, "import_unsafe"),
        ("F-11", 400, "import_unsupported_type"),
        ("F-11b", 400, "import_unsupported_type"),
        ("F-12b", 400, "import_too_many_rows"),
        ("F-12c", 400, "import_too_many_rows"),
    ],
)
@pytest.mark.parametrize("lang", ["en", "fa"])
def test_every_refusal_has_a_stable_code(entry_id: str, status: int, code: str, lang: str) -> None:
    res = upload(entry_id, lang)
    assert res.status_code == status, res.text
    body = res.json()
    assert body["code"] == code and body["field"] in ("file", None)
    assert "Traceback" not in res.text and "sqlite" not in res.text.lower()


def test_oversize_file_is_refused_before_it_is_read() -> None:
    res = post_bytes(b"a,b\n" + b"x" * (6 * 1024 * 1024), "big.csv")
    assert res.status_code == 413 and res.json()["code"] == "import_file_too_large"


def test_overrides_change_the_result() -> None:
    base = upload("R-05").json()
    with_hidden = upload("R-05", include_hidden=True).json()
    assert len(with_hidden["lines"]) == len(base["lines"]) + base["skipped"]["hidden"]
    dnp = upload("R-07").json()
    assert dnp["skipped"]["dnp"] > 0
    assert len(upload("R-07", include_dnp=True).json()["lines"]) == len(dnp["lines"]) + dnp["skipped"]["dnp"]
    boards = upload("F-01", boards=3).json()
    once = upload("F-01").json()
    assert [ln["qty"] for ln in boards["lines"]] == [ln["qty"] * 3 for ln in once["lines"] if ln["qty"] is not None]
    sheets = upload("S-04").json()["sheets"]
    other = next(s["name"] for s in sheets if not s["chosen"])
    assert next(s for s in upload("S-04", sheet=other).json()["sheets"] if s["name"] == other)["chosen"]
    first = upload("F-01").json()
    qty_col = next(c["index"] for c in first["columns"] if c["role"] == "qty")
    changed = upload("F-01", mapping=json.dumps({qty_col: "ignore"})).json()
    assert all("qty_missing" in ln["flags"] for ln in changed["lines"])


def test_bad_form_values_are_invalid_requests() -> None:
    res = upload("F-01", mapping="not json")
    assert res.status_code == 422 and res.json()["code"] == "invalid_request" and res.json()["field"] == "mapping"
    assert upload("F-01", boards=0).status_code == 422
    assert upload("F-01", header_row=0).json()["code"] == "invalid_request"
    assert client.post("/api/bom/import").json()["code"] == "invalid_request"


def test_a_slow_file_times_out_with_a_code(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "IMPORT_ISOLATED", False)  # the patched parser cannot run in a worker process
    monkeypatch.setattr(api, "IMPORT_DEADLINE", 0.05)
    monkeypatch.setattr(api, "import_bom", lambda *a, **k: time.sleep(0.4))
    res = upload("F-01")
    assert res.status_code == 504 and res.json()["code"] == "import_timeout"


def test_nothing_is_stored_and_the_log_holds_counts_only(caplog: pytest.LogCaptureFixture) -> None:
    import tempfile

    def files() -> set[Path]:
        # an upload is processed in memory: nothing new in the temp folder, the working folder or data/
        roots = [Path(tempfile.gettempdir()), Path("."), Path("data")]
        return {p for root in roots if root.exists() for p in root.iterdir() if p.name != "__pycache__" and not p.name.startswith("pytest")}

    before = files()
    with caplog.at_level(logging.INFO, logger="partscan.import"):
        upload("F-01")
        upload("F-03")
    assert files() == before, "an upload left a file behind"
    entries = [json.loads(r.message) for r in caplog.records if r.name == "partscan.import"]
    assert [e["outcome"] for e in entries] == ["ok", "error"] and entries[1]["code"] == "import_empty_file"
    assert all(set(e) == {"event", "outcome", "code", "kind", "bytes", "lines", "ms"} for e in entries)
    assert "F-01" not in json.dumps(entries)


# ---------------------------------------------------------------------------------------------- /api/bom
def bom(**body):
    return client.post("/api/bom", json=body)


def test_bom_error_codes() -> None:
    assert bom(text="   ").json()["code"] == "bom_empty"
    assert bom(lines=[]).json()["code"] == "bom_empty"
    assert bom().status_code == 422 and bom().json()["code"] == "invalid_request"
    assert bom(text="a", lines=[{"qty": 1, "query": "NE555"}]).json()["code"] == "invalid_request"
    assert bom(text="x" * 20_001).json()["code"] == "bom_text_too_long"
    assert bom(text="\n".join(f"NE555 {i}" for i in range(301))).json()["code"] == "bom_too_many_lines"
    too_many = bom(lines=[{"qty": 1, "query": f"NE555 {i}"} for i in range(301)])
    assert too_many.status_code == 422 and too_many.json()["code"] == "bom_too_many_lines"
    assert bom(lines=[{"qty": 0, "query": "NE555"}]).json()["code"] == "invalid_request"
    assert bom(lines=[{"qty": 1, "query": ""}]).json()["code"] == "invalid_request"
    assert bom(lines=[{"qty": 1, "query": "x" * 501}]).json()["code"] == "invalid_request"
    for res in (bom(text="   "), bom()):
        assert res.json()["detail"], "the English detail stays for older clients"


@pytest.mark.skipif(not DB.exists(), reason="data/parts.db not built")
def test_import_then_optimize_round_trip() -> None:
    preview = upload("F-01").json()
    lines = [{"qty": ln["qty"], "query": ln["query"], "note": ln["note"]} for ln in preview["lines"] if ln["qty"] and ln["query"] and not ln["excluded"]]
    res = bom(lines=lines[:12])
    assert res.status_code == 200, res.text
    assert len(res.json()["lines"]) == len(lines[:12])
    assert bom(text="2x NE555").status_code == 200  # the paste path still works


def test_slot_is_held_until_a_timed_out_parse_really_ends(monkeypatch: pytest.MonkeyPatch) -> None:
    import threading

    running, peak, calls = 0, 0, 0
    guard = threading.Lock()

    def slow(*a, **k):
        nonlocal running, peak, calls
        with guard:
            running += 1
            calls += 1
            peak = max(peak, running)
        time.sleep(0.5)
        with guard:
            running -= 1
        return {"file": {"kind": "csv"}, "lines": []}

    monkeypatch.setattr(api, "IMPORT_ISOLATED", False)
    monkeypatch.setattr(api, "IMPORT_DEADLINE", 0.05)
    monkeypatch.setattr(api, "IMPORT_SLOTS", threading.Semaphore(1))
    monkeypatch.setattr(api, "import_bom", slow)
    assert upload("F-01").status_code == 504  # deadline passes while the parse thread still runs
    assert upload("F-01").json()["code"] == "import_timeout"  # the slot is still held, so this one never starts a parse
    for _ in range(100):  # let the first parse finish (about 0.5 s), polling instead of a fixed sleep
        with guard:
            if running == 0:
                break
        time.sleep(0.05)
    assert calls == 1 and peak == 1, f"second parse started while the first was still running (calls={calls}, peak={peak})"


def test_ascending_quantities_under_a_clear_header_stay_quantities() -> None:
    from partscan.bom.spreadsheet import import_bom

    for text in ("part,qty\r\nLM317,1\r\nNE555,2\r\nIRF3205,3\r\nATMEGA328P,4\r\n", "قطعه,تعداد\r\nLM317,1\r\nNE555,2\r\nIRF3205,3\r\nATMEGA328P,4\r\n"):
        out = import_bom(text.encode("utf-8"))
        assert [c["role"] for c in out["columns"]] == ["mpn", "qty"]
        assert [ln["qty"] for ln in out["lines"]] == [1, 2, 3, 4]
        assert all("qty_missing" not in ln["flags"] for ln in out["lines"])


def test_a_long_section_label_never_makes_a_line_the_api_refuses() -> None:
    from partscan.bom.spreadsheet import import_bom

    csv = ("qty,part\r\n" + "Z" * 600 + ",\r\n1,NE555\r\n").encode("utf-8")
    out = import_bom(csv)
    assert out["lines"] and all(len(ln["note"] or "") <= 500 for ln in out["lines"])


def test_a_file_with_over_300_lines_gets_its_own_code() -> None:
    body = "qty,part\r\n" + "".join(f"1,PART{i}X\r\n" for i in range(1000, 1320))
    res = post_bytes(body.encode("utf-8"), "long.csv")
    assert res.status_code == 400 and res.json()["code"] == "import_too_many_lines"


def test_imports_run_in_a_worker_process_by_default() -> None:
    assert api.IMPORT_ISOLATED is True
    res = upload("F-01")
    assert res.status_code == 200 and res.json()["lines"]


def test_a_refusal_from_the_worker_keeps_its_code_and_status() -> None:
    res = post_bytes(b"")
    assert res.status_code == 400 and res.json()["code"] == "import_empty_file"


def test_a_worker_that_dies_is_reported_and_replaced(monkeypatch: pytest.MonkeyPatch) -> None:
    from concurrent.futures import Future
    from concurrent.futures.process import BrokenProcessPool

    dropped: list[object] = []

    class Dead:
        def submit(self, *a, **k):
            f: Future = Future()
            f.set_exception(BrokenProcessPool("a worker ran out of memory"))
            return f

    dead = Dead()
    monkeypatch.setattr(api, "_procs", lambda: dead)
    monkeypatch.setattr(api, "_drop_procs", dropped.append)
    res = upload("F-01")
    assert res.status_code == 400 and res.json()["code"] == "import_too_many_rows"
    assert dropped == [dead]
    assert "Traceback" not in res.text
