import type { Offer } from "@/lib/api";
import { authBand, type AuthBand } from "@/lib/labels";

/**
 * Pure layout for the price spread chart (no React, no DOM): which offers are drawn, in which lane, on which
 * scale, with which ticks and per-lane statistics. See docs/specs/2026-12-18-price-spread-chart-spec.md.
 * Original, copy and unknown never share a lane or a statistic (L2); flagged offers get their own lane and
 * never enter a range, a median or a "cheapest".
 */
export type LaneId = AuthBand | "refurb" | "flag";

export interface SpreadPoint {
  offer: Offer;
  price: number; // per piece, toman
  lane: LaneId;
  key: string;
}

export interface Lane {
  id: LaneId;
  points: SpreadPoint[]; // ascending by price
  min: number;
  max: number;
  median: number | null; // null for the flagged lane
  cheapest: SpreadPoint | null; // null for the flagged lane
}

export interface SpreadModel {
  lanes: Lane[];
  lo: number;
  hi: number;
  log: boolean;
  lastSeen: string | undefined;
}

const LANE_ORDER: LaneId[] = ["orig", "copy", "unk", "refurb", "flag"];

/** The offers that are on the chart: in stock with a per-piece price. */
export function chartPoints(offers: Offer[]): Offer[] {
  return offers.filter((o) => o.in_stock && o.unit_price_toman != null && o.unit_price_toman > 0);
}

export function median(sortedAsc: number[]): number {
  const n = sortedAsc.length;
  const mid = Math.floor(n / 2);
  return n % 2 ? sortedAsc[mid] : Math.round((sortedAsc[mid - 1] + sortedAsc[mid]) / 2);
}

/** null when the chart would say nothing: fewer than three prices, or a spread under 5%. */
export function buildSpread(offers: Offer[]): SpreadModel | null {
  const usable = chartPoints(offers);
  if (usable.length < 3) return null;
  const all = usable.map((o) => o.unit_price_toman!);
  const lo = Math.min(...all);
  const hi = Math.max(...all);
  if (hi / lo < 1.05) return null;

  const byLane = new Map<LaneId, SpreadPoint[]>();
  usable.forEach((offer, i) => {
    // Refurbished (استوک) is its own wording in the product, so it gets its own lane and statistics (L2).
    const lane: LaneId = offer.price_flag ? "flag" : offer.authenticity === "refurbished" ? "refurb" : authBand(offer.authenticity);
    const list = byLane.get(lane) ?? [];
    list.push({ offer, price: offer.unit_price_toman!, lane, key: `${lane}-${i}` });
    byLane.set(lane, list);
  });

  const lanes: Lane[] = [];
  for (const id of LANE_ORDER) {
    const points = byLane.get(id);
    if (!points) continue;
    points.sort((a, b) => a.price - b.price);
    const prices = points.map((p) => p.price);
    lanes.push({
      id,
      points,
      min: prices[0],
      max: prices[prices.length - 1],
      median: id === "flag" ? null : median(prices),
      cheapest: id === "flag" ? null : points[0],
    });
  }

  // Only flagged prices: there is no trusted range to show.
  if (!lanes.some((l) => l.id !== "flag")) return null;

  // The axis covers every drawn dot, flagged ones included, so a log scale also keeps the trusted prices
  // readable when a placeholder price sits far away. Prices spanning 5x or more use a logarithmic axis.
  const lastSeen = usable.map((o) => o.fetched_at).sort().at(-1);
  return { lanes, lo, hi, log: hi / lo >= 5, lastSeen };
}

/** Position of a price on the axis as a 0-1 fraction (0 = lowest price). */
export function fraction(price: number, lo: number, hi: number, log: boolean): number {
  if (hi <= lo) return 0;
  return log ? Math.log(price / lo) / Math.log(hi / lo) : (price - lo) / (hi - lo);
}

/** "1-2-5" tick values inside [lo, hi], at most `max` of them. */
export function niceTicks(lo: number, hi: number, log: boolean, max: number): number[] {
  if (!(hi > lo) || lo <= 0) return [];
  if (log) {
    const found = (mults: number[]) => {
      const out: number[] = [];
      for (let k = Math.floor(Math.log10(lo)); k <= Math.ceil(Math.log10(hi)); k++) {
        for (const m of mults) {
          const v = m * 10 ** k;
          if (v >= lo && v <= hi) out.push(v);
        }
      }
      return out;
    };
    for (const mults of [[1, 2, 5], [1, 5], [1]]) {
      const ticks = found(mults);
      if (ticks.length <= max) return ticks;
    }
    return found([1]).filter((_, i, a) => i % Math.ceil(a.length / max) === 0);
  }
  const raw = (hi - lo) / Math.max(1, max - 1);
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= raw) ?? raw;
  const out: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) out.push(Math.round(v));
  return [...new Set(out)];
}

/**
 * Dodge dots that would overlap: `xs` are pixel positions in ascending order. Each dot goes to the first row
 * where it is at least `gap` px from the previous dot of that row; past `maxRows` it takes the row whose last
 * dot is farthest away. Deterministic, so the picture is the same on every render.
 */
export function dodgeRows(xs: number[], gap: number, maxRows: number): number[] {
  const last: number[] = [];
  return xs.map((x) => {
    let row = last.findIndex((l) => x - l >= gap);
    if (row < 0) {
      if (last.length < maxRows) row = last.length;
      else row = last.indexOf(Math.min(...last));
    }
    last[row] = x;
    return row;
  });
}
