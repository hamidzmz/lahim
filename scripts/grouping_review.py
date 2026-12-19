"""Read-only grouping review of the snapshot (docs/reports/2026-12-19-grouping-review.md).

    python scripts/grouping_review.py sample  --db <parts.db> --out <dir>   # the three hand-review samples (seeded)
    python scripts/grouping_review.py detect  --db <parts.db>               # whole-snapshot defect detectors
    python scripts/grouping_review.py torob                                 # Lahim vs the saved Torob data
    python scripts/grouping_review.py tally   --dir <evidence dir>          # counts from the verdict TSV files
    python scripts/grouping_review.py search  --db <parts.db>               # the nine topics through the search engine

Opens the snapshot with mode=ro. Never writes to data/ and never calls the network.
"""

import argparse
import collections
import csv
import json
import random
import re
import sqlite3
import statistics
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
SEED = 20261219
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def connect(db: str) -> sqlite3.Connection:
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


# --------------------------------------------------------------------------------------------- sample
EVAL9 = ["chip:ATMEGA328P:TQFP", "chip:ATMEGA328P:DIP", "chip:ATMEGA328P-U:", "module:LM2596 BUCK CONVERTER",
         "board:ESP32 dev board (pin count unknown)", "board:ESP32 dev board 38-pin", "board:ESP32 dev board 30-pin",
         "chip:555:DIP", "chip:555:SOIC", "chip:555:", "chip:555:SMD", "chip:IRF3205:TO-220", "board:Arduino Uno",
         "module:TP4056 CHARGER", "chip:TP4056:SOIC", "chip:1N4007:THT", "chip:1N4007:SMD",
         "passive:resistor 10kω tht", "passive:resistor 10kω 1/4w tht", "passive:resistor 10kω 1w tht"]


def dump(c, key: str, out) -> None:
    p = c.execute("select * from part_stats where part_key=?", (key,)).fetchone()
    if not p:
        return
    print(f"### {key} | form={p['form']} offers={p['offers']} shops={p['shops']} fromO={p['from_original']} "
          f"fromC={p['from_copy']} fromU={p['from_unknown']} flagged={p['flagged_offers']}", file=out)
    for o in c.execute("select shop,title,unit_price_toman u,pack_qty,authenticity a,price_flag f from search_offers "
                       "where part_key=? order by unit_price_toman", (key,)):
        print(f"{o['shop'][:4]}|{o['u']}|pk{o['pack_qty']}|{(o['a'] or '')[:4]}|{o['f'] or ''}|{o['title'][:95]}", file=out)


def cmd_sample(a) -> None:
    c = connect(a.db)
    outdir = Path(a.out)
    outdir.mkdir(parents=True, exist_ok=True)
    top40 = [r[0] for r in c.execute("select part_key from part_stats order by offers desc, part_key limit 40")]
    pool = [r[0] for r in c.execute("select part_key from part_stats where offers>=3 order by part_key")]
    random.Random(SEED).shuffle(pool)
    sets = {"top40": top40, "random100": pool[:100], "eval9": EVAL9}
    for name, keys in sets.items():
        (outdir / f"{name}-keys.json").write_text(json.dumps(keys, ensure_ascii=False, indent=0), encoding="utf-8")
        with (outdir / f"{name}-dump.txt").open("w", encoding="utf-8") as f:
            for k in keys:
                dump(c, k, f)
        print(name, len(keys), "groups ->", outdir / f"{name}-dump.txt")
    print("seed", SEED, "pool (groups with >=3 offers)", len(pool))


# --------------------------------------------------------------------------------------------- detect
def cmd_detect(a) -> None:
    c = connect(a.db)
    parts = {r["part_key"]: dict(r) for r in c.execute("select * from part_stats")}
    print("== snapshot size")
    print("offers", c.execute("select count(*) from offers").fetchone()[0], "parts", len(parts),
          "| groups of 1:", sum(p["offers"] == 1 for p in parts.values()), "2:", sum(p["offers"] == 2 for p in parts.values()),
          ">=3:", sum(p["offers"] >= 3 for p in parts.values()))
    print("offers in one-shop groups", sum(p["offers"] for p in parts.values() if p["shops"] == 1),
          "| offers in groups spanning >=2 shops", sum(p["offers"] for p in parts.values() if p["shops"] >= 2))
    print("by form (groups, offers):", {f: (n, o) for f, n, o in
                                         c.execute("select form,count(*),sum(offers) from part_stats group by form")})
    print("crawl dates:", tuple(c.execute("select min(fetched_at),max(fetched_at) from offers").fetchone()))

    print("\n== K1/K2: chip-keyed groups whose offers sit in non-semiconductor shop categories")
    bad = re.compile(r"ابزار|کانکتور|الکترومکانیکال|سیم و کابل|رباتیک|موتور|روشنایی|نمایشگر|مکانیک|کیت و منابع|لحیم|خمیر|"
                     r"مواد|تجهیزات جانبی|سوکت|ترمینال|کلید|ال سی دی|LED|لوازم|اتصالات", re.I)
    rows = c.execute("select o.category,o.title,p.part_key from offers o join offer_part p using(shop,url,seller) "
                     "where p.part_key like 'chip:%'").fetchall()
    g = collections.defaultdict(list)
    for r in rows:
        g[r["part_key"]].append((bool(bad.search(r["category"] or "")), r["title"]))
    cand = {k: v for k, v in g.items() if len(v) >= 3 and sum(x[0] for x in v) / len(v) >= 0.8}
    print("chip-keyed offers", len(rows), "| groups>=3:", sum(len(v) >= 3 for v in g.values()))
    print("candidate groups (>=3 offers, >=80% in those categories):", len(cand), "offers", sum(len(v) for v in cand.values()))
    ks = sorted(cand)
    random.Random(SEED).shuffle(ks)
    json.dump(ks[:30], open(Path(a.out) / "junk30-keys.json", "w", encoding="utf-8"), ensure_ascii=False) if a.out else None

    print("\n== K4: resistor keys holding thermistors, arrays, pots, LDR, varistors")
    rr = c.execute("select part_key,title from search_offers where part_key like 'passive:resistor%'").fetchall()
    not_r = re.compile(r"حرارتی|NTC|PTC|ترمیستور|thermistor|اری|array|شبکه|LDR|نوری|ولوم|پتانسیو|فتو|varistor|وریستور|"
                       r"ورایستور|شانت|shunt|پایه", re.I)
    hit = [r for r in rr if not_r.search(r["title"])]
    by = collections.defaultdict(lambda: [0, 0])
    for r in rr:
        by[r["part_key"]][0] += 1
    for r in hit:
        by[r["part_key"]][1] += 1
    print("resistor-keyed offers", len(rr), "| with such a word:", len(hit), "in", len({r['part_key'] for r in hit}),
          "groups; groups >=50% such:", sum(1 for v in by.values() if v[1] and v[1] / v[0] >= .5))

    print("\n== K5: package words the matcher does not know (title names it, key says another package or none)")
    chips = c.execute("select part_key,title from search_offers where part_key like 'chip:%'").fetchall()
    pk = {"TO-126": r"TO-?126", "TO-3P": r"TO-?3P\b", "TO-251": r"TO-?251", "TO-263/D2PAK": r"TO-?263|D2PAK",
          "SOT-223": r"SOT-?223", "SOT-89": r"SOT-?89", "TO-39": r"TO-?39\b"}
    tot = 0
    for name, rx in pk.items():
        h = [r for r in chips if re.search(rx, r["title"], re.I)]
        tot += len(h)
        print(f"  {name}: {len(h)} titles; key package: {collections.Counter(r['part_key'].rsplit(':', 1)[-1] for r in h).most_common(4)}")
    print("  total", tot)

    print("\n== S: wrong splits")
    fam = collections.defaultdict(list)
    for p in parts.values():
        if p["form"] == "chip":
            fam[p["family"]].append(p)
    d1 = [(f, sum(p["offers"] for p in ps if not p["package"])) for f, ps in fam.items()
          if any(not p["package"] for p in ps) and any(p["package"] for p in ps)]
    print("S2 chip families with both a no-package key and a packaged key:", len(d1), "offers in the no-package keys",
          sum(n for _, n in d1), "| no-package chip offers overall:",
          sum(p["offers"] for p in parts.values() if p["form"] == "chip" and not p["package"]))
    smd = ("SMD", "SOIC", "SOP", "SOT-23", "TQFP", "LQFP", "SSOP", "TSSOP")
    d2 = [[(p["package"], p["offers"]) for p in ps if p["package"] in smd] for ps in fam.values()]
    d2 = [x for x in d2 if len({k for k, _ in x}) >= 2]
    print("S3 families split across SMD/SOIC/SOP/... labels:", len(d2), "offers on the smaller sides",
          sum(sum(n for _, n in x) - max(n for _, n in x) for x in d2))
    vs = collections.defaultdict(list)
    for f, ps in fam.items():
        m = re.match(r"^(.*?[A-Z0-9]{3,}?)-?(\d+(?:\.\d+)?)V?$", f)
        if m and re.search(r"\d(?:V|\.\d)$|-\d+$", f):
            vs[(m.group(1), float(m.group(2)))].append((f, sum(p["offers"] for p in ps)))
    d3 = {k: v for k, v in vs.items() if len(v) >= 2}
    print("S1 voltage-suffix spelled variants (-5V/-5.0/-5):", len(d3), "families; offers", sum(n for v in d3.values() for _, n in v))
    unk = c.execute("select part_key,offers from part_stats where form='unknown'").fetchall()
    by_tok = collections.defaultdict(list)
    for r in unk:
        by_tok[frozenset(re.findall(r"[^\W_]+", r["part_key"].split(":", 1)[1].lower()))].append(r["offers"])
    dup = [v for v in by_tok.values() if len(v) > 1]
    print("S5 unknown-form keys differing only in word order/punctuation:", sum(len(v) for v in dup), "groups, offers",
          sum(sum(v) for v in dup))
    res = collections.defaultdict(dict)
    for p in parts.values():
        m = re.match(r"^(passive:resistor \S+(?: [\d./]+w)?) (tht|axial)$", p["part_key"])
        if m:
            res[m.group(1)][m.group(2)] = p["offers"]
    both = {k: v for k, v in res.items() if len(v) == 2}
    print("S6 resistor value+power keyed both 'tht' and 'axial':", len(both), "pairs; offers", sum(sum(v.values()) for v in both.values()),
          "| offers on the smaller side", sum(min(v.values()) for v in both.values()))
    for fam_name in ("STM32F103C8",):
        print("   example", fam_name, [(p["package"], p["offers"]) for p in fam[fam_name]])

    print("\n== P: per-piece and price defects")
    offers = [dict(r) for r in c.execute("select shop,title,price_toman,unit_price_toman u,pack_qty,price_flag f,part_key from search_offers")]
    pk_ = [r for r in offers if (r["pack_qty"] or 1) > 1]
    pack_word = re.compile(r"بسته|pack|عمده|رول|پک\b|حلقه|ست\b|\bset\b|فروش", re.I)
    nop = [r for r in pk_ if not pack_word.search(r["title"])]
    print("offers with pack_qty>1:", len(pk_), "| without any pack word in the title:", len(nop))
    dip = [r for r in nop if re.search("دیپ سو", r["title"])]
    print("   DIP-switch offers among them (N تایی = N positions, not N pieces):", len(dip))
    random.Random(SEED).shuffle(nop)
    for r in nop[:25]:
        print("     ", r["shop"][:4], "pk", r["pack_qty"], r["price_toman"], "->", r["u"], "|", r["title"][:70])
    byp = collections.defaultdict(list)
    for r in offers:
        if r["u"] and not r["f"]:
            byp[r["part_key"]].append(r)
    out = []
    for k, v in byp.items():
        if len(v) >= 3:
            med = statistics.median(x["u"] for x in v)
            out += [(k, x["u"], med, x["title"]) for x in v if x["u"] > med * 8 or x["u"] < med / 8]
    print("unflagged offers >8x or <1/8 of their group's median unit price (groups with >=3 priced):", len(out))
    for k, u, med, t in out[:6]:
        print("     ", k[:34], u, "median", int(med), "|", t[:50])
    print("price flags:", dict(collections.Counter(r["f"] or "none" for r in offers)),
          "| offers with no price:", sum(r["price_toman"] is None for r in offers))

    print("\n== authenticity")
    q = lambda s: c.execute(s).fetchone()[0]
    print("groups with >=2 authenticity classes priced:", q("select count(*) from part_stats where (from_original is not null)+(from_copy is not null)+(from_unknown is not null)>=2"),
          "| copy 'from' above original 'from' by >15%:", q("select count(*) from part_stats where from_original is not null and from_copy>from_original*1.15"),
          "| copy 'from' below original 'from':", q("select count(*) from part_stats where from_copy is not null and from_original is not null and from_copy<from_original"))


# --------------------------------------------------------------------------------------------- torob
def cmd_torob(a) -> None:
    from partscan.matching.evaluate import EVAL, predict_batch, read_tsv, wrong_merges
    from partscan.normalize import pack_qty
    rows = read_tsv(EVAL / "torob_cluster_offers.tsv")
    gold = [r["gold_key"].strip() for r in rows]
    tor = [r["cluster"] for r in rows]
    ours = predict_batch([r["title"] + " " + r["subtitle"] for r in rows])
    print("per cluster: Torob wrong / Lahim wrong (labelled offers)")
    for cl in sorted(set(tor)):
        idx = [i for i, c in enumerate(tor) if c == cl]
        tw, t = wrong_merges([tor[i] for i in idx], [gold[i] for i in idx])
        ow, _ = wrong_merges([ours[i] for i in idx], [gold[i] for i in idx])
        print(f"  {cl} {rows[idx[0]]['cluster_name'][:38]:38} labelled={t:3} Torob={tw:2} Lahim={ow:2}")
    ex = [i for i, c in enumerate(tor) if c != "d_2"]
    tw, t = wrong_merges([tor[i] for i in ex], [gold[i] for i in ex])
    ow, _ = wrong_merges([ours[i] for i in ex], [gold[i] for i in ex])
    print(f"without d_2 (ESP32): labelled={t} Torob={tw} ({tw / t:.1%}) Lahim={ow} ({ow / t:.1%})")
    members = collections.defaultdict(list)
    for i, (k, g) in enumerate(zip(ours, gold)):
        if g and "?" not in g:
            members[k].append(i)
    print("Lahim wrong-merged offers:")
    for k, ix in members.items():
        maj = collections.Counter(gold[i] for i in ix).most_common(1)[0][0]
        for i in ix:
            if gold[i] != maj:
                print("   ", rows[i]["cluster"], "| gold", gold[i], "| in group", k[:34], "|", rows[i]["title"][:50])
    cards = read_tsv(EVAL / "torob_search_cards.tsv")
    ck = predict_batch([r["card_title"] for r in cards])
    tot = collections.Counter()
    print("search cards: per query (labelled part cards, gold parts, Torob repeated cards, same-pack repeats, Lahim pages-1 per part)")
    for qn in sorted({r["query"] for r in cards}, key=int):
        uniq = {}
        for r, k in zip(cards, ck):
            if r["query"] == qn:
                uniq[(r["card_title"], r["price_toman"])] = (r["gold_key"].strip(), k)
        lab = [(t, g, k) for (t, _), (g, k) in uniq.items() if g and "?" not in g and not g.startswith(("other:", "accessory:"))]
        cnt = collections.Counter(g for _, g, _ in lab)
        pages = collections.defaultdict(set)
        for _, g, k in lab:
            pages[g].add(k)
        same = collections.Counter((g, pack_qty(t)) for t, g, _ in lab)
        tex, sp, lex = sum(v - 1 for v in cnt.values()), sum(v - 1 for v in same.values()), sum(len(s) - 1 for s in pages.values())
        print(f"  q{qn}: cards={len(lab):3} parts={len(cnt):3} Torob repeats={tex:3} (same pack {sp:3}) Lahim extra pages={lex}")
        tot.update(cards=len(lab), parts=len(cnt), torob=tex, samepack=sp, lahim=lex)
    print("TOTAL", dict(tot))
    # Merge check on the same cards: fewer pages is only good if the pages are right.
    from partscan.matching.evaluate import bcubed
    seen, ck_d, gd = set(), [], []
    for r, k in zip(cards, ck):
        g = r["gold_key"].strip()
        sig = (r["query"], r["card_title"], r["price_toman"])
        if sig in seen or not g or "?" in g or g.startswith(("other:", "accessory:")):
            continue
        seen.add(sig)
        ck_d.append(k)
        gd.append(g)
    w, t = wrong_merges(ck_d, gd)
    p, rec = bcubed(ck_d, gd)
    print(f"Lahim on the {t} deduplicated part cards: wrong merges {w} ({w / t:.1%}), B-cubed precision {p:.3f}, recall {rec:.3f}")
    members_c = collections.defaultdict(list)
    for i, k in enumerate(ck_d):
        members_c[k].append(i)
    for k, ix in members_c.items():
        maj = collections.Counter(gd[i] for i in ix).most_common(1)[0][0]
        for i in ix:
            if gd[i] != maj:
                print("   card merged away from its gold part:", gd[i], "| group", k[:34], "| majority", maj)
    pr = [int(r["price_toman"]) for r in rows if r["price_toman"]]
    print("Torob cluster offers: price 0 (no price):", sum(p == 0 for p in pr), "| 0<price<=1000:", sum(0 < p <= 1000 for p in pr),
          "| gold notes 'placeholder' or 'implausible':", sum(("placeholder" in r["gold_note"].lower() or "implausible" in r["gold_note"].lower()) for r in rows))
    uc = {(r["query"], r["card_title"], r["price_toman"]) for r in cards}
    print("Torob unique cards", len(uc), "| title states a pack >1:", sum(pack_qty(u[1]) > 1 for u in uc))


# --------------------------------------------------------------------------------------------- tally
def cmd_tally(a) -> None:
    d = Path(a.dir)
    for name in ("top40", "random100", "eval9"):
        f = d / f"{name}-verdicts.tsv"
        rows = list(csv.DictReader(f.open(encoding="utf-8", newline=""), delimiter="\t"))
        print(f"== {name}: {len(rows)} groups, {sum(int(r['offers']) for r in rows)} offers")
        v = collections.Counter(r["verdict"] for r in rows)
        print("   verdict:", dict(v))
        k = collections.Counter(x for r in rows for x in r["defect_kinds"].split(",") if x)
        print("   defect kinds (groups):", dict(sorted(k.items())))
        for verdict in ("WRONG_MERGE", "WRONG_LABEL"):
            sel = [r for r in rows if r["verdict"] == verdict]
            print(f"   {verdict}: {len(sel)} groups, {sum(int(r['offers']) for r in sel)} offers")


QUERIES = ["ATMEGA328P", "LM2596", "ESP32 WROOM 32", "NE555", "IRF3205", "arduino uno r3", "TP4056", "1N4007", "resistor 10k"]


def cmd_search(a) -> None:
    """The nine Torob topics through Lahim's own search engine (read-only). Query text is reconstructed."""
    from partscan.search.engine import SearchEngine
    engine = SearchEngine(a.db)
    for q in QUERIES:
        r = engine.search(q, None, 14, 0, "relevance")
        print(f"== {q!r} total={r['total']}")
        for h in r["results"]:
            print(f"  {h['part_key'][:60]:60} n={h['offers']} shops={h['shops']} O={h['from_original']} C={h['from_copy']} U={h['from_unknown']}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sample", "detect", "torob", "tally", "search"])
    ap.add_argument("--db", default="data/parts.db")
    ap.add_argument("--out", default="")
    ap.add_argument("--dir", default="docs/reports/2026-12-19-grouping-review")
    a = ap.parse_args()
    {"sample": cmd_sample, "detect": cmd_detect, "torob": cmd_torob, "tally": cmd_tally, "search": cmd_search}[a.cmd](a)


if __name__ == "__main__":
    main()
