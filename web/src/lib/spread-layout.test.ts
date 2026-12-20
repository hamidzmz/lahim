import { describe, expect, it } from "vitest";
import type { Offer } from "@/lib/api";
import { formatDecimal, formatTickToman } from "@/lib/format";
import { buildSpread, dodgeRows, fraction, median, niceTicks } from "./spread-layout";

function offer(price: number, authenticity: Offer["authenticity"] = "original", extra: Partial<Offer> = {}): Offer {
  return {
    shop: "ickala", seller: "", title: "x", url: `https://x/${price}`, price_toman: price, unit_price_toman: price,
    pack_qty: 1, in_stock: 1, stock_qty: null, min_qty: 1, price_breaks: [], authenticity, authenticity_raw: "",
    datasheet_url: "", image_url: "", price_flag: "", confidence: 1, reason: "", fetched_at: "2026-12-17T10:00:00+00:00",
    attrs: {}, ...extra,
  };
}

describe("buildSpread", () => {
  it("draws nothing for fewer than three in-stock prices", () => {
    expect(buildSpread([offer(100), offer(900)])).toBeNull();
    expect(buildSpread([offer(100), offer(900), offer(500, "original", { in_stock: 0 })])).toBeNull();
  });

  it("draws nothing when the prices are within 5% of each other", () => {
    expect(buildSpread([offer(100), offer(102), offer(104)])).toBeNull();
  });

  it("keeps original, copy and unknown in separate lanes with their own statistics", () => {
    const m = buildSpread([offer(100), offer(300), offer(200, "copy"), offer(900, "copy"), offer(150, "unknown")])!;
    expect(m.lanes.map((l) => l.id)).toEqual(["orig", "copy", "unk"]);
    const orig = m.lanes[0];
    expect([orig.min, orig.max, orig.median, orig.cheapest?.price]).toEqual([100, 300, 200, 100]);
    expect(m.lanes[1].median).toBe(550);
  });

  it("puts flagged offers in their own lane, outside every range, median and cheapest", () => {
    const m = buildSpread([offer(100), offer(120), offer(140), offer(5, "original", { price_flag: "too_low" })])!;
    const flag = m.lanes.find((l) => l.id === "flag")!;
    expect(flag.points).toHaveLength(1);
    expect(flag.median).toBeNull();
    expect(flag.cheapest).toBeNull();
    const orig = m.lanes.find((l) => l.id === "orig")!;
    expect(orig.min).toBe(100);
    expect(orig.cheapest?.price).toBe(100);
    expect(m.lo).toBe(5); // the axis still covers the flagged dot
  });

  it("gives refurbished offers their own lane instead of blending them into unknown", () => {
    const m = buildSpread([offer(100, "unknown"), offer(200, "unknown"), offer(50, "refurbished"), offer(80, "refurbished")])!;
    expect(m.lanes.map((l) => l.id)).toEqual(["unk", "refurb"]);
    const unk = m.lanes.find((l) => l.id === "unk")!;
    const refurb = m.lanes.find((l) => l.id === "refurb")!;
    expect([unk.min, unk.max]).toEqual([100, 200]);
    expect([refurb.min, refurb.max, refurb.cheapest?.price]).toEqual([50, 80, 50]);
  });

  it("draws nothing when every price is flagged", () => {
    const flagged = { price_flag: "too_low" as const };
    expect(buildSpread([offer(10, "original", flagged), offer(50, "original", flagged), offer(900, "original", flagged)])).toBeNull();
  });

  it("uses a logarithmic axis from a 5x spread and a linear one below", () => {
    expect(buildSpread([offer(100), offer(300), offer(500)])!.log).toBe(true);
    expect(buildSpread([offer(100), offer(200), offer(300)])!.log).toBe(false);
  });

  it("skips lanes that have no offer", () => {
    const m = buildSpread([offer(100), offer(300), offer(500)])!;
    expect(m.lanes.map((l) => l.id)).toEqual(["orig"]);
  });

  it("reports the newest crawl time of the drawn offers", () => {
    const m = buildSpread([offer(100), offer(300, "original", { fetched_at: "2026-12-18T09:00:00+00:00" }), offer(500)])!;
    expect(m.lastSeen).toBe("2026-12-18T09:00:00+00:00");
  });
});

describe("median", () => {
  it("takes the middle, or the rounded mean of the two middle prices", () => {
    expect(median([1, 5, 9])).toBe(5);
    expect(median([100, 201])).toBe(151);
  });
});

describe("fraction", () => {
  it("maps the ends to 0 and 1 and a geometric midpoint to 0.5 on a log axis", () => {
    expect(fraction(10, 10, 1000, true)).toBe(0);
    expect(fraction(1000, 10, 1000, true)).toBe(1);
    expect(fraction(100, 10, 1000, true)).toBeCloseTo(0.5);
    expect(fraction(505, 10, 1000, false)).toBeCloseTo(0.5);
  });
});

describe("niceTicks", () => {
  it("gives 1-2-5 values inside the range on a log axis", () => {
    expect(niceTicks(40_000, 1_300_000, true, 6)).toEqual([50_000, 100_000, 200_000, 500_000, 1_000_000]);
  });

  it("thins the ticks to the maximum", () => {
    const ticks = niceTicks(40_000, 1_300_000, true, 4);
    expect(ticks.length).toBeLessThanOrEqual(4);
    expect(ticks).toEqual([50_000, 100_000, 500_000, 1_000_000]);
  });

  it("gives round steps on a linear axis", () => {
    expect(niceTicks(100, 480, false, 5)).toEqual([100, 200, 300, 400]);
  });

  it("never repeats a tick on a tiny linear range", () => {
    const ticks = niceTicks(1, 2, false, 6);
    expect(new Set(ticks).size).toBe(ticks.length);
  });

  it("returns nothing for an empty range", () => {
    expect(niceTicks(5, 5, true, 5)).toEqual([]);
  });
});

describe("dodgeRows", () => {
  it("keeps far-apart dots in one row and stacks near ones", () => {
    expect(dodgeRows([0, 50, 100], 12, 4)).toEqual([0, 0, 0]);
    expect(dodgeRows([0, 3, 6, 40], 12, 4)).toEqual([0, 1, 2, 0]);
  });

  it("never uses more rows than allowed", () => {
    const rows = dodgeRows([0, 1, 2, 3, 4, 5], 12, 3);
    expect(Math.max(...rows)).toBe(2);
  });

  it("is deterministic", () => {
    const xs = [0, 2, 4, 30, 31, 90];
    expect(dodgeRows(xs, 12, 4)).toEqual(dodgeRows(xs, 12, 4));
  });
});

describe("formatTickToman", () => {
  it("writes Persian thousands and millions, and the plain figure below a thousand", () => {
    expect(formatTickToman(50_000)).toBe("۵۰ هزار");
    expect(formatTickToman(1_200_000)).toBe(`${formatDecimal(1.2)} میلیون`);
    expect(formatTickToman(2_000_000)).toBe("۲ میلیون");
    expect(formatTickToman(500)).toBe("۵۰۰");
  });
});
