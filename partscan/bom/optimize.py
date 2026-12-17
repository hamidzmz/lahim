"""Cheapest complete order for a BOM across shops.

For every subset of shops (7 shops -> 127 subsets) each BOM line takes its cheapest feasible offer inside
the subset; shipping is added per shop actually used, waived above the shop's free-shipping threshold.
The best subset is the exact optimum under one assumption: each line is bought from a single offer.
(Buying a pricier item only to reach a free-shipping threshold is not explored.)

Cost of one offer for `need` pieces honours pack size, minimum order, quantity price breaks and the stock
count when known. Authenticity policy: "any" (default), "no_copy" (original + unknown) or "original".
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from partscan.bom.parse import BomLine
from partscan.search.engine import SearchEngine

SHOPS = yaml.safe_load(Path("data/shops.yaml").read_text(encoding="utf-8"))
# Most shops publish no flat fee; Iranian post / courier for a small parcel is ~110k toman (seen on Torob
# offers: "ارسال ۱۱۰٫۰۰۰ تومان"). Used only when data/shops.yaml has no shipping_fee for the shop.
DEFAULT_SHIPPING = 110_000

POLICY = {
    "any": {"original", "genuine", "copy", "unknown", "refurbished"},
    "no_copy": {"original", "genuine", "unknown"},
    "original": {"original", "genuine"},
}


@dataclass
class Choice:
    shop: str
    seller: str
    title: str
    url: str
    authenticity: str
    units: int  # listings bought (packs when pack_qty > 1)
    pieces: int
    unit_price: int  # per piece actually paid (after quantity break)
    total: int
    notes: list[dict] = field(default_factory=list)  # [{"kind": "pack"|"break"|"min_order"|"extra", "value": n}]


def offer_cost(offer: dict, need: int) -> Choice | None:
    """Price of covering `need` pieces with one offer, or None if impossible (no price / not enough stock)."""
    if not offer["in_stock"] or offer["price_flag"] or not offer["price_toman"]:
        return None
    pack = max(1, offer["pack_qty"] or 1)
    min_units = max(1, offer["min_qty"] or 1)
    units = max(math.ceil(need / pack), min_units)
    pieces = units * pack
    notes = []
    if offer["stock_qty"] is not None and offer["stock_qty"] < units:
        return None
    if pack > 1:
        per_piece = offer["price_toman"] / pack
        notes.append({"kind": "pack", "value": pack})
    else:
        per_piece = offer["unit_price_toman"]
        for brk in sorted(offer["price_breaks"] or [], key=lambda b: b["min_qty"]):
            if pieces >= brk["min_qty"] and brk["unit_price_toman"] < per_piece:
                per_piece = brk["unit_price_toman"]
                notes = [n for n in notes if n["kind"] != "break"] + [{"kind": "break", "value": brk["min_qty"]}]
    if units > math.ceil(need / pack) and min_units > 1:
        notes.append({"kind": "min_order", "value": min_units, "packs": pack > 1})
    if pieces > need:
        notes.append({"kind": "extra", "value": pieces - need})
    return Choice(offer["shop"], offer["seller"], offer["title"], offer["url"], offer["authenticity"],
                  units, pieces, round(per_piece), round(per_piece * pieces), notes)


def shipping(shop: str, subtotal: int) -> int:
    facts = SHOPS.get(shop, {})
    threshold = facts.get("free_shipping_over")
    if threshold and subtotal >= threshold:
        return 0
    return facts.get("shipping_fee") or DEFAULT_SHIPPING


class BomOptimizer:
    def __init__(self, engine: SearchEngine):
        self.engine = engine

    def resolve(self, line: BomLine) -> dict:
        """Best matching part for a BOM line, plus alternatives the user can switch to."""
        # The part column decides. Short entries ("10k", "100uF 25V") only make sense with their description
        # ("resistor 1/4W"), so the description is used only when the part column alone finds nothing
        # convincing (a part-number, value or model match scores >= 70).
        best: list[dict] = []
        queries = [line.query] + ([f"{line.query} {line.note}"] if line.note else [])
        for query in queries:
            hits = self.engine.search(query, limit=5)["results"]
            hits = [h for h in hits if h["in_stock_offers"]] or hits
            if hits and (not best or hits[0]["score"] > best[0]["score"]):
                best = hits
            if best and best[0]["score"] >= 70 and best[0]["matched_by"] != "text":
                break
        if best:
            return {"part": best[0], "alternatives": best[1:5]}
        return {"part": None, "alternatives": []}

    def optimize(self, lines: list[BomLine], policy: str = "any", part_keys: dict[int, str] | None = None) -> dict:
        allowed = POLICY[policy]
        part_keys = part_keys or {}
        resolved, options = [], []
        for i, line in enumerate(lines):
            if i in part_keys:
                part = self.engine.part(part_keys[i])
                res = {"part": part, "alternatives": []}
            else:
                res = self.resolve(line)
                part = self.engine.part(res["part"]["part_key"]) if res["part"] else None
            costs = []
            offers = list((part or {}).get("offers", []))
            for key in self._compatible_passives(part):
                offers += self.engine.part(key)["offers"]
            for offer in offers:
                if offer["authenticity"] not in allowed:
                    continue
                cost = offer_cost(offer, line.qty)
                if cost:
                    costs.append(cost)
            costs.sort(key=lambda c: c.total)
            resolved.append({"line": line.__dict__, "part_key": part["part_key"] if part else None,
                             "part_name": part["name"] if part else None,
                             "alternatives": [{"part_key": a["part_key"], "name": a["name"]} for a in res["alternatives"]]})
            options.append(costs)

        available = [i for i, c in enumerate(options) if c]
        shops = sorted({c.shop for i in available for c in options[i]})
        best = None
        for r in range(1, len(shops) + 1):
            for subset in itertools.combinations(shops, r):
                picks = {}
                for i in available:
                    inside = [c for c in options[i] if c.shop in subset]
                    if not inside:
                        break
                    picks[i] = inside[0]
                else:
                    plan = self._plan(picks)
                    if best is None or plan["total"] < best["total"]:
                        best = plan
        baselines = self._baselines(options, available, shops)
        lines_out = []
        for i, info in enumerate(resolved):
            choice = best["picks"].get(i) if best else None
            lines_out.append({**info, "choice": choice.__dict__ if choice else None,
                              "why": self._why(choice, options[i], best) if choice else None})
        return {
            "policy": policy,
            "lines": lines_out,
            "shops": best["shops"] if best else {},
            "items_total": best["items"] if best else 0,
            "shipping_total": best["shipping"] if best else 0,
            "total": best["total"] if best else 0,
            "unavailable": [lines[i].query for i in range(len(lines)) if not options[i]],
            "baselines": baselines,
            "shipping_default": DEFAULT_SHIPPING,
            "free_shipping": {s: f["free_shipping_over"] for s, f in SHOPS.items() if f.get("free_shipping_over")},
            "assumptions": [
                f"shipping {DEFAULT_SHIPPING:,} toman per shop unless data/shops.yaml says otherwise; "
                "free above the shop's threshold (ickala 5M, ECA 10M)",
                "marketplace sellers inside one shop (ickala, roboeq) ship as one parcel",
                "each BOM line is bought from a single offer",
            ],
        }

    def _compatible_passives(self, part: dict | None) -> list[str]:
        """Other passive groups a BOM line may use: same type and value, same mounting (THT/SMD size) or
        unstated, and the same rating or an unstated one. "resistor 10kΩ 1/4W THT" accepts "resistor 10kΩ THT"
        but never "resistor 10kΩ 0805" or "resistor 100kΩ"."""
        if not part or part["form"] != "passive":
            return []
        tokens = part["part_key"].split(":", 1)[1].split()
        if len(tokens) < 2:
            return []
        kind, value, rest = tokens[0], tokens[1], set(tokens[2:])
        out = []
        for row in self.engine.conn.execute(
            "SELECT part_key FROM part_stats WHERE part_key LIKE ? AND part_key <> ? AND in_stock_offers > 0",
            (f"passive:{kind} {value}%", part["part_key"]),
        ):
            other = row["part_key"].split(":", 1)[1].split()
            if len(other) < 2 or other[1] != value:
                continue
            extra = set(other[2:])
            # every attribute the other group states must also be stated (identically) on this line's part
            if extra <= rest or (not extra - rest - {"tht"} and not rest - extra - {"tht"}):
                out.append(row["part_key"])
        return out

    @staticmethod
    def _plan(picks: dict[int, Choice]) -> dict:
        per_shop: dict[str, int] = {}
        for c in picks.values():
            per_shop[c.shop] = per_shop.get(c.shop, 0) + c.total
        ship = {s: shipping(s, v) for s, v in per_shop.items()}
        items = sum(per_shop.values())
        return {"picks": picks, "items": items, "shipping": sum(ship.values()), "total": items + sum(ship.values()),
                "shops": {s: {"items": v, "shipping": ship[s], "lines": sum(1 for c in picks.values() if c.shop == s)}
                          for s, v in per_shop.items()}}

    def _baselines(self, options, available, shops) -> dict:
        """What a buyer would pay with simpler strategies, for the 'why this plan' comparison."""
        naive = self._plan({i: options[i][0] for i in available}) if available else None
        single = {}
        for s in shops:
            picks = {}
            for i in available:
                inside = [c for c in options[i] if c.shop == s]
                if inside:
                    picks[i] = inside[0]
            if len(picks) == len(available):
                single[s] = self._plan(picks)["total"]
        best_single = min(single.items(), key=lambda kv: kv[1]) if single else None
        return {
            "cheapest_each_item": {"total": naive["total"], "shops": len(naive["shops"])} if naive else None,
            "best_single_shop": {"shop": best_single[0], "total": best_single[1]} if best_single else None,
            "lines_in_every_shop": {s: t for s, t in single.items()},
        }

    @staticmethod
    def _why(choice: Choice, costs: list[Choice], best: dict) -> dict:
        """Structured reason; the UI words it (no English in the Persian interface)."""
        cheapest = costs[0]
        if cheapest.shop == choice.shop and cheapest.url == choice.url:
            return {"cheapest": True, "offers_compared": len(costs)}
        return {"cheapest": False, "offers_compared": len(costs), "cheaper_shop": cheapest.shop,
                "cheaper_by": choice.total - cheapest.total, "parcels": len(best["shops"])}
