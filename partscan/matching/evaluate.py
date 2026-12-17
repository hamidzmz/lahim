"""Score product grouping against gold labels (docs/MATCHING.md).

    uv run python -m partscan.matching.evaluate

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

import sqlite3
from pathlib import Path

from partscan.matching.canon import identify, resolve_packages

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
    return {
        "offers": len(rows),
        "torob": {"wrong_merges": tw, "labelled": tt, "rate": round(tw / tt, 3), "bcubed_precision": round(tp, 3)},
        "ours_on_torob_titles": {"wrong_merges": ow, "labelled": ot, "rate": round(ow / ot, 3),
                                 "bcubed_precision": round(op, 3), "bcubed_recall": round(orec, 3)},
        "per_cluster": per_cluster,
    }


def torob_splits() -> dict:
    rows = read_tsv(EVAL / "torob_search_cards.tsv")
    out = {}
    for q in sorted({r["query"] for r in rows}, key=int):
        # The same card can appear on several result pages: count each (title, price) once.
        unique = {(r["card_title"], r["price_toman"]): r["gold_key"].strip() for r in rows if r["query"] == q}
        cards = [g for g in unique.values() if g and "?" not in g]
        counts = collections.Counter(cards)
        split = {k: v for k, v in counts.items() if v > 1 and not k.startswith(("other:", "accessory:"))}
        out[q] = {"cards": len(cards), "parts_split": len(split), "extra_cards": sum(v - 1 for v in split.values()),
                  "worst": sorted(split.items(), key=lambda kv: -kv[1])[:3]}
    return out


def our_sample(db: str = "data/parts.db") -> dict:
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
        p, rec = bcubed(pred, gold)
        w, t = wrong_merges(pred, gold)
        result[split] = {"offers": len(pred), "labelled": t, "wrong_merges": w,
                         "bcubed_precision": round(p, 3), "bcubed_recall": round(rec, 3)}
    return result


def main() -> None:
    report = {"torob_clusters": torob_clusters(), "torob_search_splits": torob_splits(), "our_data": our_sample()}
    (EVAL / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=True, indent=1))


if __name__ == "__main__":
    main()
