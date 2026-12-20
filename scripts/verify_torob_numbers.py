"""Recount every Torob number the project states, starting from the raw saved Torob JSON.

    python -X utf8 scripts/verify_torob_numbers.py [--list-errors]

The stored report (`data/eval/report.json`) is produced by `partscan/matching/evaluate.py` from the label files
`data/eval/torob_*.tsv`. This script does not trust either: it (1) re-reads the raw JSON that was saved from Torob in
`data/torob_baseline/` and checks that every label row is a real offer or card from it and that none is missing,
(2) recomputes the metrics with its own code, and (3) compares them with the numbers written in the report, the
web pages and the docs. Torob is never requested; everything is offline.

Exit code 1 if any recount disagrees with a stated number. The label itself (which part an offer really is) is a
human judgement, so it is printed for review (`--list-errors`), not "proven".
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BASE = ROOT / "data" / "torob_baseline"
EVAL = ROOT / "data" / "eval"

problems: list[str] = []


def check(label: str, recomputed, stated, note: str = "") -> None:
    ok = recomputed == stated
    print(f"  [{'OK ' if ok else 'BAD'}] {label}: recounted {recomputed}, stated {stated}{(' (' + note + ')') if note else ''}")
    if not ok:
        problems.append(f"{label}: recounted {recomputed}, stated {stated}")


def tsv(name: str) -> list[dict]:
    with (EVAL / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def wrong_merges(group_of: list[str], gold: list[str]) -> tuple[int, int]:
    """Offers whose hand-labelled part is not the most common labelled part of their group; unlabelled (blank or '?') skipped."""
    members: dict[str, list[str]] = defaultdict(list)
    for grp, g in zip(group_of, gold):
        if g and "?" not in g:
            members[grp].append(g)
    wrong = sum(len(m) - Counter(m).most_common(1)[0][1] for m in members.values())
    return wrong, sum(len(m) for m in members.values())


def raw_offers() -> dict[str, list[dict]]:
    out = {}
    for i in range(9):
        d = json.loads((BASE / f"d_{i}.json").read_text(encoding="utf-8"))
        out[f"d_{i}"] = d["products_info"]["result"]
    return out


def raw_cards() -> dict[str, list[dict]]:
    out = {}
    for q in range(9):
        cards = []
        for page in range(3):
            s = json.loads((BASE / f"s_{q}_p{page}.json").read_text(encoding="utf-8"))
            for idx, c in enumerate(s["results"]):
                cards.append({"page": page, "idx": idx, "title": c["name1"], "price": c.get("price"), "shops": c.get("shop_text", "")})
        out[str(q)] = cards
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list-errors", action="store_true", help="print every offer counted as a wrong merge, for review")
    args = ap.parse_args()
    report = json.loads((EVAL / "report.json").read_text(encoding="utf-8"))

    # ---------------------------------------------------------------- 1. the label files really come from the raw pages
    print("1. Label files against the raw saved Torob JSON")
    rows = tsv("torob_cluster_offers.tsv")
    raw = raw_offers()
    by_cluster: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_cluster[r["cluster"]].append(r)
    for cl, offers in raw.items():
        raw_keys = Counter((o["name1"], o["name2"], o["shop_name"]) for o in offers)
        tsv_keys = Counter((r["title"], r["subtitle"], r["shop"]) for r in by_cluster[cl])
        check(f"{cl} offers (raw JSON vs label file)", sum(raw_keys.values()), sum(tsv_keys.values()))
        check(f"{cl} same titles, subtitles and shops", raw_keys == tsv_keys, True)
    print(f"  raw offers {sum(len(v) for v in raw.values())}, label rows {len(rows)}")

    cards_tsv = tsv("torob_search_cards.tsv")
    rawc = raw_cards()
    for q, cards in rawc.items():
        raw_set = Counter((c["title"], str(c["price"])) for c in cards)
        tsv_set = Counter((r["card_title"], r["price_toman"]) for r in cards_tsv if r["query"] == q)
        check(f"query {q} cards (raw vs label file)", sum(raw_set.values()), sum(tsv_set.values()))
        check(f"query {q} same cards", raw_set == tsv_set, True)
    queries = [json.loads((BASE / f"s_{q}_p0.json").read_text(encoding="utf-8"))["spellcheck"]["initial_query"] for q in range(9)]
    print("  queries in the saved pages:", queries)

    # ---------------------------------------------------------------- 2. recount the cluster numbers
    print("\n2. Wrong merges inside the nine Torob product pages (hand labels, majority rule)")
    clusters = report["torob_clusters"]
    gold = [r["gold_key"].strip() for r in rows]
    torob = [r["cluster"] for r in rows]
    tw, tt = wrong_merges(torob, gold)
    lenient = [g.replace(" CC-CV", "") for g in gold]
    tlw, _ = wrong_merges(torob, lenient)
    check("offers in the nine pages", len(rows), clusters["offers"])
    check("labelled offers", tt, clusters["torob"]["labelled"])
    check("Torob wrong merges, strict", tw, clusters["torob"]["wrong_merges"])
    check("Torob wrong merges, lenient (CC-CV boards count as the plain module)", tlw, clusters["torob"]["lenient_wrong_merges"])
    check("Torob strict rate %", round(100 * tw / tt, 1), 4.5)
    check("Torob lenient rate %", round(100 * tlw / tt, 1), 3.9)
    unlabelled = len(rows) - tt
    print(f"  {unlabelled} of {len(rows)} offers carry no label or a '?' label and are NOT counted either way "
          f"({Counter(r['cluster'] for r, g in zip(rows, gold) if not g or '?' in g).most_common()})")

    # ours, on the same titles
    from partscan.matching.canon import identify, resolve_packages

    idents = [identify(r["title"] + " " + r["subtitle"], "", "", "") for r in rows]
    resolve_packages(idents)
    ours = [i.key for i in idents]
    ow, ot = wrong_merges(ours, gold)
    olw, _ = wrong_merges(ours, lenient)
    check("Lahim wrong merges on the same titles, strict", ow, clusters["ours_on_torob_titles"]["wrong_merges"])
    check("Lahim wrong merges on the same titles, lenient", olw, clusters["ours_on_torob_titles"]["lenient_wrong_merges"])
    check("Lahim strict rate %", round(100 * ow / ot, 1), 1.5)
    check("Lahim lenient rate %", round(100 * olw / ot, 1), 0.9)
    print(f"  ratio shown on the home page (lenient Torob / lenient Lahim): {tlw / olw:.2f}, shown as {round(tlw / olw)}x")

    if args.list_errors:
        for name, groups, g in (("TOROB", torob, gold), ("LAHIM", ours, gold)):
            members: dict[str, list[int]] = defaultdict(list)
            for i, (grp, gk) in enumerate(zip(groups, g)):
                if gk and "?" not in gk:
                    members[grp].append(i)
            print(f"\n  --- {name}: offers whose label differs from their group's majority label")
            for grp, idx in members.items():
                major = Counter(g[i] for i in idx).most_common(1)[0][0]
                for i in idx:
                    if g[i] != major:
                        print(f"  [{rows[i]['cluster']}] group {str(grp)[:38]!r} majority {major!r} | label {g[i]!r} | {rows[i]['title'][:70]} | {rows[i]['price_toman']}")

    # ---------------------------------------------------------------- 3. recount the search-card numbers
    print("\n3. Repeated cards in the saved search results")
    from partscan.normalize import pack_qty

    total_cards = total_dup_same = total_dup_loose = part_cards = distinct_parts = 0
    per_query = {}
    for q in sorted({r["query"] for r in cards_tsv}, key=int):
        unique = {(r["card_title"], r["price_toman"]): r["gold_key"].strip() for r in cards_tsv if r["query"] == q}
        labelled = [(t, g) for (t, _), g in unique.items() if g and "?" not in g]
        parts = [(g, pack_qty(t)) for t, g in labelled if not g.startswith(("other:", "accessory:"))]
        loose, strict = Counter(g for g, _ in parts), Counter(parts)
        per_query[q] = {"unique": len(unique), "labelled": len(labelled), "parts": len(parts), "distinct_parts": len(loose),
                        "dup_loose": len(parts) - len(loose), "dup_same_pack": len(parts) - len(strict)}
        total_cards += len(labelled)
        part_cards += len(parts)
        distinct_parts += len(loose)
        total_dup_loose += len(parts) - len(loose)
        total_dup_same += len(parts) - len(strict)
    st = report["torob_search_splits"]["total"]
    check("labelled cards", total_cards, st["cards"])
    check("repeated cards (same part)", total_dup_loose, st["duplicate_cards"])
    check("repeated cards (same part and same pack)", total_dup_same, st["duplicate_cards_same_pack"])
    check("share shown on the home page and /how, %", round(100 * total_dup_same / total_cards), 47)
    print(f"  of the {total_cards} labelled cards {part_cards} are parts (the rest accessories or other goods), for {distinct_parts} distinct parts; "
          f"{total_dup_same} / {part_cards} = {100 * total_dup_same / part_cards:.1f}% of the PART cards repeat a part-and-pack already shown")
    for q, v in per_query.items():
        print(f"    query {q} {queries[int(q)]!r}: {v}")

    # the 1N4007 sentences
    q7 = {(r["card_title"], r["price_toman"]): r["gold_key"].strip() for r in cards_tsv if r["query"] == "7"}
    d41 = [t for (t, _), g in q7.items() if g == "chip:1N4007:DO-41"]
    any_1n = [t for (t, _), g in q7.items() if g.startswith("chip:1N4007")]
    print(f"\n  1N4007 search: {len(q7)} unique cards in the saved pages (first three result pages of {json.loads((BASE / 's_7_p0.json').read_text(encoding='utf-8'))['count']} results Torob reports);"
          f" {len(d41)} are the DO-41 diode, {len(any_1n)} any 1N4007; DO-41 cards by pack size: {dict(Counter(pack_qty(t) for t in d41))}")
    print("  PRODUCT.md says: 'one 1N4007 diode as 32 separate products on Torob' -> compare with the lines above")

    # ---------------------------------------------------------------- 4. other numbers that are quoted
    print("\n4. Other quoted facts")
    shops = {o["shop_name"] for offers in raw.values() for o in offers}
    print(f"  distinct shop names in the raw offer lists of the nine pages: {len(shops)} (docs say 'Torob's 373 shops')")
    d0 = json.loads((BASE / "d_0.json").read_text(encoding="utf-8"))
    print(f"  d_0 card header: price {d0['price']} toman, '{d0['shop_text']}' ; raw offers listed: {len(d0['products_info']['result'])}")
    low_cards = [r for r in {(r['card_title'], r['price_toman']): r for r in cards_tsv}.values() if r["price_toman"] and int(r["price_toman"]) < 1000]
    print(f"  unique search cards priced under 1,000 toman: {len(low_cards)} of {len({(r['card_title'], r['price_toman']) for r in cards_tsv})}")

    print("\n" + ("ALL STATED NUMBERS MATCH THE RECOUNT" if not problems else f"{len(problems)} MISMATCH(ES):\n  " + "\n  ".join(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
