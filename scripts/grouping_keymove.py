"""Which offers changed part key between two builds of the same crawl (read-only).

    python scripts/grouping_keymove.py --old <parts.db> --new <rebuilt copy> --out <dir> [--sample 150]

Writes in <dir>: `moved-groups.tsv` (every old key that lost offers: where they went), `moved-offers-sample.tsv`
(a seeded sample of moved offers for reading by hand) and prints counts per cause. Both databases are opened with mode=ro.
Used to list every changed key so saved links can be checked (docs/specs/2026-12-19-grouping-fixes-spec.md).
"""

import argparse
import collections
import csv
import random
import re
import sqlite3
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
SEED = 20261219


def keys(db: str) -> dict:
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    rows = c.execute("SELECT o.shop, o.url, o.seller, o.title, p.part_key FROM offers o "
                     "JOIN offer_part p USING (shop, url, seller)").fetchall()
    c.close()
    return {(r[0], r[1], r[2]): (r[3], r[4]) for r in rows}


def cause(old: str, new: str) -> str:
    of, nf = old.split(":", 2), new.split(":", 2)
    if new.startswith("passive:thermistor") or (old.startswith("passive:resistor") and not new.startswith("passive:resistor")):
        return "D4 thermistor, array, pot or shunt leaves the resistor key"
    if old.startswith("passive:resistor") and new.startswith("passive:resistor"):
        return "D2a resistor axial and tht joined"
    if old.startswith("module:") and new.startswith("module:"):
        return "D2e module model hyphen"
    if old.startswith("chip:") and new.startswith("chip:") and len(of) == 3 and len(nf) == 3:
        ofam, opkg, nfam, npkg = of[1], of[2], nf[1], nf[2]
        if ofam == nfam:
            if npkg in ("TO-126", "TO-263", "SOT-223", "SOT-89", "TO-3P", "TO-39", "TO-251") and npkg != opkg:
                return "D5 package word now known"
            if opkg in ("SMD", "LQFP", "") and npkg in ("SOIC", "TQFP"):
                return "D2b generic SMD or LQFP joins the specific package"
            if opkg != npkg:
                return "package changed (other)"
        if re.sub(r"[-V]", "", nfam.replace(".0", "")) .startswith(re.sub(r"[-V]", "", ofam.replace(".0", ""))) or \
                nfam.startswith(ofam) or ofam.startswith(nfam.split("-")[0]):
            if re.search(r"-(\d|ADJ)", nfam) or re.search(r"-(\d|ADJ)", ofam):
                return "D3 voltage version"
        if nfam.startswith(ofam) and " " in nfam:
            return "D1B series keyed with its spec"
    if new.startswith("unknown:") and old.startswith("chip:"):
        return "D1A non-part token no longer a chip family"
    return "other"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sample", type=int, default=150)
    a = ap.parse_args()
    old, new = keys(a.old), keys(a.new)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    moved = [(k, old[k][0], old[k][1], new[k][1]) for k in old if k in new and old[k][1] != new[k][1]]
    missing = [k for k in old if k not in new]
    print("offers in both builds:", len(set(old) & set(new)), "| only in old:", len(missing), "| only in new:", len(set(new) - set(old)))
    print("offers whose key changed:", len(moved), "| old keys touched:", len({m[2] for m in moved}), "| new keys receiving:", len({m[3] for m in moved}))
    by_cause = collections.defaultdict(list)
    for m in moved:
        by_cause[cause(m[2], m[3])].append(m)
    print(f"{'cause':58} {'offers':>7} {'old keys':>9} {'new keys':>9}")
    for c, ms in sorted(by_cause.items(), key=lambda x: -len(x[1])):
        print(f"{c:58} {len(ms):7} {len({m[2] for m in ms}):9} {len({m[3] for m in ms}):9}")
    old_size = collections.Counter(v[1] for v in old.values())
    new_size = collections.Counter(v[1] for v in new.values())
    dest = collections.defaultdict(collections.Counter)
    for m in moved:
        dest[m[2]][m[3]] += 1
    with (out / "moved-groups.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["old_key", "old_offers", "offers_moved", "new_key", "offers_to_this_key", "new_key_offers_now", "cause"])
        for ok, d in sorted(dest.items(), key=lambda x: -sum(x[1].values())):
            for nk, n in d.most_common():
                w.writerow([ok, old_size[ok], sum(d.values()), nk, n, new_size[nk], cause(ok, nk)])
    random.Random(SEED).shuffle(moved)
    with (out / "moved-offers-sample.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["shop", "old_key", "new_key", "cause", "title"])
        for m in moved[: a.sample]:
            w.writerow([m[0][0], m[2], m[3], cause(m[2], m[3]), m[1][:110]])
    gone = [k for k in old_size if k not in new_size]
    print("old keys that no longer exist:", len(gone), "| new keys that did not exist:", len([k for k in new_size if k not in old_size]))


if __name__ == "__main__":
    main()
