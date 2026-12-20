"""Evidence for the 5-minute demo video: every number the script says, checked against its source.

    python -X utf8 scripts/demo_evidence.py [--base https://lahim.hirasatech.ir] [--out docs/demo/evidence]

Two sources, nothing invented:
  * the saved Torob measurements in data/eval (taken once, 2026-12-17; Torob is never requested again), and
  * the live Lahim API (read-only GET and the BOM POST, which only computes).

Writes claims.md (for a human) and claims.json (for a diff after the next snapshot). Re-run it after a new
snapshot goes live: a row marked CHANGED is a sentence in the script that must be updated before recording.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.parse
import urllib.request
import uuid
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # partscan.normalize.pack_qty, the same pack parser the matcher uses
EVAL = ROOT / "data" / "eval"
FIXTURES = ROOT / "tests" / "fixtures" / "bom"

BOM_EXAMPLE = "LM2596\nL7805CV\nLM317T\n2x 1N5819\n2 عدد خازن 2200uF 25V\n2x 100nF\nIRFZ44N\nNE555\nLM358"


def get(base: str, path: str):
    with urllib.request.urlopen(base + path, timeout=60) as r:
        return json.load(r)


def post_json(base: str, path: str, body: dict):
    req = urllib.request.Request(base + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def upload(base: str, path: Path):
    boundary = uuid.uuid4().hex
    head = f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{path.name}"\r\nContent-Type: application/octet-stream\r\n\r\n'
    body = head.encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(base + "/api/bom/import", data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:  # a refusal is a result, not a crash
        return {"error_http": e.code, "body": e.read()[:200].decode("utf-8", "replace")}


def keys(base: str, q: str, limit: int = 100) -> list[dict]:
    return get(base, "/api/search?" + urllib.parse.urlencode({"q": q, "limit": limit}))["results"]


# --------------------------------------------------------------------------------------------- saved Torob data
def torob_section() -> tuple[list[dict], list[str]]:
    rows: list[dict] = []
    notes: list[str] = []
    report = json.loads((EVAL / "report.json").read_text(encoding="utf-8"))
    tc = report["torob_clusters"]
    t, o = tc["torob"], tc["ours_on_torob_titles"]
    rows += [
        dict(scene="0:00 problem; 3:50 proof", claim="Offers labelled inside nine Torob products", value=t["labelled"], expected=668, source="data/eval/report.json: torob_clusters.torob.labelled"),
        dict(scene="3:50 proof", claim="Torob wrong merges (strict)", value=f"{t['wrong_merges']} of {t['labelled']} = {t['rate']*100:.1f}%", expected="30 of 668 = 4.5%", source="report.json torob_clusters.torob"),
        dict(scene="3:50 proof", claim="Torob wrong merges (lenient)", value=f"{t['lenient_wrong_merges']} of {t['labelled']} = {t['lenient_rate']*100:.1f}%", expected="26 of 668 = 3.9%", source="report.json torob_clusters.torob"),
        dict(scene="3:50 proof", claim="Lahim rules on the same Torob titles (strict)", value=f"{o['wrong_merges']} of {o['labelled']} = {o['rate']*100:.1f}%", expected="10 of 668 = 1.5%", source="report.json torob_clusters.ours_on_torob_titles"),
        dict(scene="3:50 proof", claim="Lahim rules on the same Torob titles (lenient)", value=f"{o['lenient_wrong_merges']} of {o['labelled']} = {o['lenient_rate']*100:.1f}%", expected="6 of 668 = 0.9%", source="report.json torob_clusters.ours_on_torob_titles"),
    ]
    splits = report["torob_search_splits"]
    cards = splits["total"]["cards"]  # the report already holds the sum over the nine queries
    dup_same = splits["total"]["duplicate_cards_same_pack"]
    rows.append(dict(scene="3:50 proof", claim="Torob search cards that repeat a part with the same pack size", value=f"{dup_same} of {cards}", expected="257 of 548", source="report.json torob_search_splits.total"))
    od = report["our_data"]
    rows.append(dict(scene="4:20 decisions", claim="Held-out set wrong merges (labels never edited to fit a rule)", value=f"{od['heldout']['wrong_merges']} of {od['heldout']['labelled']}; B-cubed precision {od['heldout']['bcubed_precision']}", expected="see report.json", source="report.json our_data.heldout"))

    # concrete examples to show on a saved Torob page
    with (EVAL / "torob_cluster_offers.tsv").open(encoding="utf-8") as f:
        offers = list(csv.DictReader(f, delimiter="\t"))
    by_cluster: dict[str, list[int]] = {}
    for r in offers:
        if r["price_toman"]:
            by_cluster.setdefault(r["cluster"], []).append(int(r["price_toman"]))
    # A placeholder is verified only where the product's own saved header shows it: "from N toman" far below the
    # median of the offers inside the same product (recounted from the raw JSON by verify_torob_numbers.py).
    for cid in ("d_0", "d_4"):
        raw_d = json.loads((ROOT / "data" / "torob_baseline" / f"{cid}.json").read_text(encoding="utf-8"))
        prices = sorted(p for p in by_cluster.get(cid, []) if p > 0)
        med = prices[len(prices) // 2] if prices else 0
        notes.append(
            f"Placeholder headline, saved product page `data/torob_baseline/{cid}.json`: «{raw_d['name1']}» shows \"{raw_d['price_text']}\" ({raw_d.get('shop_text', '')}); "
            f"the median of its {len(prices)} priced offers is {med:,} toman."
        )
    with (EVAL / "torob_search_cards.tsv").open(encoding="utf-8") as f:
        cards_rows = list(csv.DictReader(f, delimiter="\t"))
    # what each saved Torob product actually mixes, from the hand labels (gold_key) of its offers
    by_c: dict[str, list[dict]] = {}
    for r in offers:
        by_c.setdefault(r["cluster"], []).append(r)
    for cid, what in [("d_2", "ESP32 WROOM-32 product"), ("d_0", "ATMEGA328P-AU product"), ("d_3", "NE555P product")]:
        rs = by_c.get(cid, [])
        keys = Counter(r["gold_key"] for r in rs if r["gold_key"])
        if keys:
            rows.append(dict(scene="0:00 problem", claim=f"Torob {what} («{rs[0]['cluster_name'][:42]}»): offers by what they really are",
                             value="; ".join(f"{k} x{v}" for k, v in keys.most_common(6)), expected="see script", source=f"data/eval/torob_cluster_offers.tsv, cluster {cid} (saved page data/torob_baseline/{cid}.json)"))
    # One card can appear on several result pages: count each (title, price) once.
    q7_cards = {(c["card_title"], c["price_toman"]): c["gold_key"].strip() for c in cards_rows if c["query"] == "7"}
    q7 = Counter(q7_cards.values())
    if q7:
        from partscan.normalize import pack_qty

        k, n = q7.most_common(1)[0]
        singles = sum(1 for (t, _), g in q7_cards.items() if g == k and pack_qty(t) == 1)
        rows.append(dict(scene="0:00 problem", claim="Torob search for 1N4007 (first 3 result pages): distinct cards for the same diode",
                         value=f"{n} of {len(q7_cards)} distinct cards are {k}; {singles} of them single-piece listings", expected="48 of 73; 32 single-piece",
                         source="data/eval/torob_search_cards.tsv, query 7, deduplicated by (title, price)"))
    wm = Counter(r["cluster"] for r in offers if r["gold_key"] and r["gold_note"] and "wrong" in r["gold_note"].lower())
    if wm:
        notes.append("Wrong merges noted per cluster (from gold notes): " + ", ".join(f"{k}: {v}" for k, v in wm.most_common(5)))
    return rows, notes


# --------------------------------------------------------------------------------------------- live Lahim checks
def live_section(base: str) -> list[dict]:
    rows: list[dict] = []
    st = get(base, "/api/stats")
    rows += [
        dict(scene="0:30 why this market", claim="Prices on the home page line", value=f"{st['offers']:,} from {st['shops']} shops", expected="103,313 from 7 shops", source="GET /api/stats"),
        dict(scene="3:50 proof", claim="Parts (groups) in the snapshot", value=f"{st['parts']:,}", expected="56,682", source="GET /api/stats"),
        dict(scene="3:50 proof", claim="Last crawl date shown on the site", value=st["last_crawl"][:10], expected="2026-12-19", source="GET /api/stats"),
    ]

    r = keys(base, "IRF3205")
    top = r[0]
    rows.append(dict(scene="1:00 search and part page", claim="Search IRF3205: top group", value=f"{top['part_key']} ({top['offers']} offers)", expected="chip:IRF3205:TO-220", source="GET /api/search?q=IRF3205"))
    rows.append(dict(scene="1:00 search and part page", claim="IRF3205 TO-220 cheapest original / cheapest copy (toman, per piece)", value=f"{top['from_original']} / {top['from_copy']}", expected="104208 / 54200", source="same result"))
    part = get(base, "/api/parts/" + urllib.parse.quote(top["part_key"], safe=""))
    offers = part["offers"]
    by_class = Counter(o["authenticity"] for o in offers)
    flagged = [o for o in offers if o.get("price_flag")]
    rows.append(dict(scene="1:00 search and part page", claim="IRF3205 TO-220 page: offers by class; flagged offers", value=f"{dict(by_class)}; flagged {len(flagged)}", expected="a flagged offer exists", source="GET /api/parts/chip:IRF3205:TO-220"))
    if flagged:
        f0 = flagged[0]
        rows.append(dict(scene="1:00 search and part page", claim="A flagged offer to point at", value=f"{f0['shop']} {f0['unit_price_toman']} toman, flag {f0['price_flag']}", expected="", source="same part"))

    for pk, why in [("chip:555:DIP", "the 555 story from the Torob scene"), ("board:Arduino Uno", "also shows the chart's four rows"), ("chip:7805:TO-220", "a classic part")]:
        pd = get(base, "/api/parts/" + urllib.parse.quote(pk, safe=""))
        fl = [o for o in pd["offers"] if o.get("price_flag")]
        trusted = sorted(o["unit_price_toman"] for o in pd["offers"] if o["in_stock"] and not o.get("price_flag") and o["unit_price_toman"])
        med = trusted[len(trusted) // 2] if trusted else None
        ex = "; ".join(f"{o['shop']} {o['unit_price_toman']:,} ({o['price_flag']})" for o in fl[:3])
        value = f"{len(fl)} flagged: {ex}" + (f"; median trusted in stock {med:,}" if med else "")
        rows.append(dict(scene="1:00 flagged price", claim=f"Flagged offers on {pk} ({why})", value=value, expected="present", source=f"GET /api/parts/{pk}"))

    def has(q: str, needles: list[str], scene: str, claim: str, expect: str):
        res = keys(base, q)
        found = {n: any(n in x["part_key"] for x in res) for n in needles}
        rows.append(dict(scene=scene, claim=claim, value=f"{found}; {len(res)} groups, top: {res[0]['part_key']} ({res[0]['offers']})", expected=expect, source=f"GET /api/search?q={q}"))

    has("ESP32", ["38-pin", "30-pin", "ESP32-S3", "ESP32-C3"], "2:00 grouping", "ESP32: pin count and silicon variants are separate groups", "38-pin, S3, C3 present; 30-pin unchecked in the script")
    has("ATMEGA328P", [":DIP", ":TQFP"], "2:00 grouping", "ATMEGA328P: DIP and TQFP are separate pages", "both present")
    has("LM2596", ["module:LM2596 BUCK", "LM2596HV", "chip:LM2596"], "2:00 grouping", "LM2596: module, HV module and chip are separate", "all three present")
    has("1N4007", [":THT", ":SMD"], "2:00 grouping", "1N4007: through-hole and surface-mount are two pages", "both present")

    any_ = post_json(base, "/api/bom", {"text": BOM_EXAMPLE, "policy": "any"})
    orig = post_json(base, "/api/bom", {"text": BOM_EXAMPLE, "policy": "original"})
    nc = post_json(base, "/api/bom", {"text": BOM_EXAMPLE, "policy": "no_copy"})
    b = any_["baselines"]
    rows += [
        dict(scene="2:30 parts list", claim="Example «تعمیر منبع تغذیه» (9 lines): every item at its cheapest shop", value=f"{b['cheapest_each_item']['total']:,} toman over {b['cheapest_each_item']['shops']} shops", expected="725,400 over 3 shops", source="POST /api/bom policy=any, baselines"),
        dict(scene="2:30 parts list", claim="Same list, Lahim's plan (any class)", value=f"{any_['total']:,} toman, shops {list(any_['shops'])}, shipping {any_['shipping_total']:,}", expected="516,600 from one shop", source="POST /api/bom policy=any"),
        dict(scene="2:30 parts list", claim="Same list, originals only", value=f"{orig['total']:,} toman, shops {list(orig['shops'])}, unavailable lines {len(orig['unavailable'])}", expected="661,884 over two shops; one line unavailable", source="POST /api/bom policy=original"),
        dict(scene="2:30 parts list", claim="Same list, no copies", value=f"{nc['total']:,} toman, shops {list(nc['shops'])}", expected="", source="POST /api/bom policy=no_copy"),
        dict(scene="2:30 parts list", claim="Assumptions the plan states", value="; ".join(str(a)[:90] for a in any_.get("assumptions", [])[:3]), expected="shipping labelled as an assumption", source="POST /api/bom assumptions"),
    ]
    for name, exp in [("styles/01_fa_invoice.xlsx", "header row 3; 6 lines"), ("files/F-01x_plain_fa.xls", "10 lines"), ("files/E-01_kicad-default-csv_en.csv", "12 lines"), ("files/F-01o_plain_en.ods", "10 lines"), ("files/F-11_not-a-spreadsheet_en.xlsx", "refused (unsupported type)")]:
        p = FIXTURES / name
        d = upload(base, p)
        val = f"header row {d.get('header_row')}, {len(d.get('lines', []))} lines" if "lines" in d else f"refused {d.get('error_http') or d.get('code') or d}"
        rows.append(dict(scene="2:30 parts list (upload)", claim=f"Upload {p.name}", value=val, expected=exp, source="POST /api/bom/import"))
    return rows


def status(row: dict) -> str:
    exp = str(row.get("expected", ""))
    val = str(row["value"]).replace(",", "").lower()
    e = exp.replace(",", "").lower()
    if not e or e.startswith("see ") or "unchecked" in e or "exists" in e or "present" in e or "labelled as" in e:
        return "check by eye"
    return "OK" if e in val or all(tok in val for tok in e.split() if tok.isdigit() or ":" in tok) else "CHANGED"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="https://lahim.hirasatech.ir")
    ap.add_argument("--out", default=str(ROOT / "docs" / "demo" / "evidence"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    torob_rows, notes = torob_section()
    live_rows = live_section(args.base)
    for r in torob_rows + live_rows:
        r["status"] = status(r)

    (out / "claims.json").write_text(json.dumps({"date": date.today().isoformat(), "base": args.base, "torob": torob_rows, "live": live_rows, "notes": notes}, ensure_ascii=False, indent=2), encoding="utf-8")

    def table(rows: list[dict]) -> str:
        lines = ["| Scene | Claim | Value now | The script says | Status | Source |", "|---|---|---|---|---|---|"]
        for r in rows:
            cells = [r["scene"], r["claim"], str(r["value"]), str(r.get("expected", "")), r["status"], f"`{r['source']}`"]
            lines.append("| " + " | ".join(c.replace("|", "/").replace("\n", " ") for c in cells) + " |")
        return "\n".join(lines)

    md = [
        f"# Evidence for the demo video, checked {date.today().isoformat()} against {args.base}",
        "",
        "Generated by `scripts/demo_evidence.py`. **CHANGED** means the number in the script no longer matches; update the sentence before recording.",
        "Torob figures come from the saved measurements in `data/eval` and `data/torob_baseline` (taken on 2026-12-17; Torob is not requested again).",
        "",
        "## Saved Torob measurements",
        "",
        table(torob_rows),
        "",
        *[f"- {n}" for n in notes],
        "",
        "## Live Lahim",
        "",
        table(live_rows),
        "",
    ]
    (out / "claims.md").write_text("\n".join(md), encoding="utf-8")
    changed = [r for r in torob_rows + live_rows if r["status"] == "CHANGED"]
    print(f"{len(torob_rows) + len(live_rows)} claims, {len(changed)} CHANGED -> {out}")
    for r in changed:
        print("  CHANGED:", r["claim"], "|", r["value"], "| script says", r["expected"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
