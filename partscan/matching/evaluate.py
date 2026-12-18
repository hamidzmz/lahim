"""Score product grouping against gold labels (docs/MATCHING.md).

    uv run python -m partscan.matching.evaluate [--db data/parts.db] [--report data/eval/report.json]

Metrics (B-cubed, standard for clustering, independent of how keys are spelled):
- precision: for each offer, the share of offers in its predicted group that truly are the same part.
  Low precision = wrong merges.
- recall: for each offer, the share of its true part's offers that landed in the same predicted group.
  Low recall = splits.
Offers whose gold key contains "?" (undecidable from the title) are excluded from both.
"""

from __future__ import annotations

import collections
import csv
import json

import argparse
import sqlite3
from pathlib import Path

from partscan.matching.canon import identify, resolve_packages
from partscan.normalize import pack_qty

EVAL = Path("data/eval")


def read_tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def bcubed(pred: list[str], gold: list[str]) -> tuple[float, float]:
    pairs = [(p, g) for p, g in zip(pred, gold) if g and "?" not in g]
    if not pairs:
        return 0.0, 0.0
    by_pred: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    by_gold: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for p, g in pairs:
        by_pred[p][g] += 1
        by_gold[g][p] += 1
    precision = sum(by_pred[p][g] / sum(by_pred[p].values()) for p, g in pairs) / len(pairs)
    recall = sum(by_gold[g][p] / sum(by_gold[g].values()) for p, g in pairs) / len(pairs)
    return precision, recall


def wrong_merges(groups: list[str], gold: list[str]) -> tuple[int, int]:
    """Offers whose gold part differs from their group's majority gold part."""
    members: dict[str, list[str]] = collections.defaultdict(list)
    for grp, g in zip(groups, gold):
        if g and "?" not in g:
            members[grp].append(g)
    wrong = total = 0
    for golds in members.values():
        majority, count = collections.Counter(golds).most_common(1)[0]
        wrong += len(golds) - count
        total += len(golds)
    return wrong, total


def predict_batch(titles: list[str]) -> list[str]:
    """Same pipeline as build.py: identify each title, then resolve packages within the batch."""
    idents = [identify(t, "", "", "") for t in titles]
    resolve_packages(idents)
    return [i.key for i in idents]


def torob_clusters() -> dict:
    rows = read_tsv(EVAL / "torob_cluster_offers.tsv")
    gold = [r["gold_key"].strip() for r in rows]
    torob = [r["cluster"] for r in rows]
    ours = predict_batch([r["title"] + " " + r["subtitle"] for r in rows])
    tw, tt = wrong_merges(torob, gold)
    ow, ot = wrong_merges(ours, gold)
    per_cluster = {}
    for cl in sorted(set(torob)):
        idx = [i for i, c in enumerate(torob) if c == cl]
        w, t = wrong_merges([torob[i] for i in idx], [gold[i] for i in idx])
        prices = [int(rows[i]["price_toman"] or 0) for i in idx if rows[i]["price_toman"]]
        per_cluster[cl] = {
            "name": rows[idx[0]]["cluster_name"],
            "offers": len(idx),
            "wrong_merges": w,
            "labelled": t,
            "min_price": min(prices) if prices else None,
        }
    tp, _ = bcubed(torob, gold)
    op, orec = bcubed(ours, gold)
    # Lenient: LM2596 boards with constant-current control count as the plain buck module (debatable
    # whether a buyer would treat them as different products).
    lenient = [g.replace(" CC-CV", "") for g in gold]
    tlw, _ = wrong_merges(torob, lenient)
    olw, _ = wrong_merges(ours, lenient)
    return {
        "offers": len(rows),
        "note": "Torob recall is not reported: these offers were sampled from inside Torob's groups, so it "
                "cannot split them here. Torob splits are measured on search cards instead.",
        "torob": {"wrong_merges": tw, "labelled": tt, "rate": round(tw / tt, 3), "bcubed_precision": round(tp, 3),
                  "lenient_wrong_merges": tlw, "lenient_rate": round(tlw / tt, 3)},
        "ours_on_torob_titles": {"wrong_merges": ow, "labelled": ot, "rate": round(ow / ot, 3),
                                 "bcubed_precision": round(op, 3), "bcubed_recall": round(orec, 3),
                                 "lenient_wrong_merges": olw, "lenient_rate": round(olw / ot, 3)},
        "per_cluster": per_cluster,
    }


def torob_splits() -> dict:
    rows = read_tsv(EVAL / "torob_search_cards.tsv")
    out = {}
    for q in sorted({r["query"] for r in rows}, key=int):
        # The same card can appear on several result pages: count each (title, price) once.
        unique = {(r["card_title"], r["price_toman"]): r["gold_key"].strip() for r in rows if r["query"] == q}
        cards = [(t, g) for (t, _), g in unique.items() if g and "?" not in g]
        parts = [(g, pack_qty(t)) for t, g in cards if not g.startswith(("other:", "accessory:"))]
        loose = collections.Counter(g for g, _ in parts)
        strict = collections.Counter(parts)  # same part AND same pack size = a true duplicate listing
        out[q] = {"cards": len(cards),
                  "duplicate_cards": sum(v - 1 for v in loose.values()),
                  "duplicate_cards_same_pack": sum(v - 1 for v in strict.values()),
                  "worst_same_pack": [[k[0], k[1], v] for k, v in strict.most_common(3) if v > 1]}
    total = sum(v["cards"] for v in out.values())
    out["total"] = {"cards": total,
                    "duplicate_cards": sum(v["duplicate_cards"] for v in out.values()),
                    "duplicate_cards_same_pack": sum(v["duplicate_cards_same_pack"] for v in out.values())}
    return out


def _score(pred: list[str], gold: list[str]) -> dict:
    p, rec = bcubed(pred, gold)
    w, t = wrong_merges(pred, gold)
    return {"offers": len(pred), "labelled": t, "wrong_merges": w,
            "bcubed_precision": round(p, 3), "bcubed_recall": round(rec, 3)}


def our_sample_titles() -> dict:
    """Our sample scored from its titles alone (no snapshot needed).

    The matcher runs on the sample's own titles and categories, with package resolution inside the
    sample. It is not identical to the snapshot score (there, package resolution sees every offer),
    but it is deterministic and lets a rule change be compared before and after without a crawl.
    """
    rows = read_tsv(EVAL / "our_sample.tsv")
    idents = [identify(r["title"], "", "", r["category"]) for r in rows]
    resolve_packages(idents)
    result = {}
    for split in ("dev", "heldout"):
        idx = [i for i, r in enumerate(rows) if r["split"] == split]
        result[split] = _score([idents[i].key for i in idx], [rows[i]["gold_key"].strip() for i in idx])
    return result


def our_sample(db: str = "data/parts.db") -> dict:
    if not Path(db).exists():
        return {"skipped": f"{db} not found; see our_data_from_titles"}
    rows = read_tsv(EVAL / "our_sample.tsv")
    keys = {r["id"]: r for r in read_tsv(EVAL / "our_sample_keys.tsv")}
    conn = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    result = {}
    for split in ("dev", "heldout"):
        pred, gold = [], []
        for r in rows:
            if r["split"] != split:
                continue
            k = keys[r["id"]]
            got = conn.execute("SELECT part_key FROM offer_part WHERE shop=? AND url=? AND seller=?",
                               (k["shop"], k["url"], k["seller"])).fetchone()
            pred.append(got[0] if got else "missing")
            gold.append(r["gold_key"].strip())
        result[split] = _score(pred, gold)
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default="data/parts.db")
    parser.add_argument("--report", default=str(EVAL / "report.json"), help="where to write the JSON report")
    args = parser.parse_args()
    report = {"torob_clusters": torob_clusters(), "torob_search_splits": torob_splits(),
              "our_data": our_sample(args.db), "our_data_from_titles": our_sample_titles()}
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True, indent=1))


if __name__ == "__main__":
    main()
