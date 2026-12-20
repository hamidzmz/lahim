"use client";

import { useEffect, useRef, useState, type KeyboardEvent, type MouseEvent as ReactMouseEvent } from "react";
import type { Offer } from "@/lib/api";
import { formatAgo, formatDate, formatNumber, formatTickToman, formatToman, toFaDigits } from "@/lib/format";
import { AUTH_NAMES, BAND_NAMES, PRICE_FLAG_TEXT, SHOP_NAMES } from "@/lib/labels";
import { buildSpread, dodgeRows, fraction, niceTicks, type Lane, type LaneId, type SpreadPoint } from "@/lib/spread-layout";
import { AuthBadge, AuthIcon } from "./auth-badge";
import { OfferLink } from "./offer-link";

/**
 * Price spread: one lane per authenticity class (original, copy, unknown) plus a lane for flagged prices, every
 * in-stock offer as a dot on a shared per-piece price axis. A class never shares a lane, a range or a median
 * with another (L2). Layout rules and the research behind them: docs/specs/2026-12-18-price-spread-chart-spec.md.
 * Hand-built (no chart library): the page must stay light on a 1 GB server and on phones.
 */
const COLOR: Record<LaneId, string> = {
  orig: "var(--color-orig-mark)",
  copy: "var(--color-copy-mark)",
  unk: "var(--color-unk-mark)",
  refurb: "var(--color-unk-mark)", // same slate as unknown: it has its own lane, label and statistics
  flag: "var(--color-flag)",
};
const HIT = 44; // px: the focusable box around a 12px dot (pointer selection uses the nearest dot instead)
const DOT = 12;
const ROW = 14; // px between dodge rows
const EDGE = 3; // % kept free at both ends of the axis
const rowY = (row: number) => 14 + row * ROW; // px from the top of a lane plot to the centre of a dodge row

function laneName(id: LaneId): string {
  return id === "flag" ? "قیمت مشکوک" : id === "refurb" ? "استوک" : BAND_NAMES[id];
}

export function PriceSpread({ offers }: { offers: Offer[] }) {
  const model = buildSpread(offers);
  const drawn = model !== null; // the measured box only exists while the chart is drawn
  const box = useRef<HTMLDivElement>(null);
  const dots = useRef(new Map<string, HTMLButtonElement>());
  const [width, setWidth] = useState(640);
  const [active, setActive] = useState<SpreadPoint | null>(null);
  // A click or Enter pins the readout so the pointer can travel to its shop link without the selection
  // changing on the way; hover only previews while nothing is pinned. Escape, a click on empty plot space,
  // or moving with the keyboard unpins.
  const [pinned, setPinned] = useState(false);
  const [focusKey, setFocusKey] = useState<string | null>(null);

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const read = () => setWidth(el.clientWidth || 640);
    read();
    const ro = new ResizeObserver(read);
    ro.observe(el);
    return () => ro.disconnect();
  }, [drawn]);

  if (!model) return null;
  const { lanes, lo, hi, log, lastSeen } = model;
  // % from the right edge, rounded so the server and the browser print the same string (hydration)
  const pos = (price: number) => Math.round((EDGE + (100 - 2 * EDGE) * fraction(price, lo, hi, log)) * 100) / 100;
  const ticks = niceTicks(lo, hi, log, width < 520 ? 4 : 6);
  const startKey = focusKey ?? lanes[0].points[0].key;

  // Per-lane dodge rows in pixels.
  const rowsByKey = new Map<string, number>();
  const rowCount = new Map<LaneId, number>();
  for (const lane of lanes) {
    const rows = dodgeRows(lane.points.map((p) => (pos(p.price) / 100) * width), DOT + 2, 4);
    lane.points.forEach((p, i) => rowsByKey.set(p.key, rows[i]));
    rowCount.set(lane.id, Math.max(...rows) + 1);
  }

  function go(lane: Lane, point: SpreadPoint) {
    setFocusKey(point.key);
    setPinned(false);
    setActive(point);
    dots.current.get(point.key)?.focus();
  }

  // Pointer selection: dots sit closer together than a finger, so a press or a hover picks the nearest dot of
  // that lane (within reach) instead of relying on overlapping hit areas.
  function nearest(e: ReactMouseEvent<HTMLDivElement>, lane: Lane, reach: number): SpreadPoint | null {
    const r = e.currentTarget.getBoundingClientRect();
    const px = r.right - e.clientX; // the axis runs right to left
    const py = e.clientY - r.top;
    let best: SpreadPoint | null = null;
    let bestD = reach;
    for (const p of lane.points) {
      const d = Math.hypot(px - (pos(p.price) / 100) * r.width, py - rowY(rowsByKey.get(p.key) ?? 0));
      if (d <= bestD) {
        best = p;
        bestD = d;
      }
    }
    return best;
  }

  function onKeyDown(e: KeyboardEvent<HTMLDivElement>) {
    const li = lanes.findIndex((l) => l.points.some((p) => p.key === startKey));
    if (li < 0) return;
    const lane = lanes[li];
    const pi = lane.points.findIndex((p) => p.key === startKey);
    // The axis runs right to left: the right arrow goes to a cheaper dot, the left arrow to a dearer one.
    if (e.key === "ArrowRight") go(lane, lane.points[Math.max(0, pi - 1)]);
    else if (e.key === "ArrowLeft") go(lane, lane.points[Math.min(lane.points.length - 1, pi + 1)]);
    else if (e.key === "Home") go(lane, lane.points[0]);
    else if (e.key === "End") go(lane, lane.points[lane.points.length - 1]);
    else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      const next = lanes[li + (e.key === "ArrowDown" ? 1 : -1)];
      if (!next) return;
      const here = lane.points[pi].price;
      go(next, next.points.reduce((a, b) => (Math.abs(b.price - here) < Math.abs(a.price - here) ? b : a)));
    } else if (e.key === "Escape") {
      setActive(null);
      setPinned(false);
    }
    else return;
    e.preventDefault();
  }

  return (
    <section aria-labelledby="spread-h" className="rounded-[var(--radius-label)] border border-line bg-label p-4">
      <h2 id="spread-h" className="font-extrabold text-ink">
        بازهٔ قیمت هر عدد
      </h2>
      <p className="mt-0.5 text-xs text-ink-3">
        قیمت هر عدد به تومان، فقط پیشنهادهای موجود، در زمان بررسی {formatDate(lastSeen)}
        {log && "؛ مقیاس لگاریتمی"}
      </p>

      <div ref={box} role="group" aria-label="نمودار قیمت هر عدد؛ با کلیدهای جهت‌دار بین نقطه‌ها بروید" onKeyDown={onKeyDown} className="mt-3">
        {lanes.map((lane) => {
          const rows = rowCount.get(lane.id) ?? 1;
          const plotH = 28 + (rows - 1) * ROW;
          return (
            <div key={lane.id} className="mb-2">
              <div className="flex flex-wrap items-center gap-x-2 text-sm">
                {lane.id === "flag" ? (
                  <span className="inline-flex items-center gap-1.5 font-bold text-flag">
                    <span className="size-3 rounded-full border-2 border-flag bg-label" aria-hidden />
                    {laneName(lane.id)}
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1.5 font-bold text-ink">
                    <AuthIcon band={lane.id === "refurb" ? "unk" : lane.id} className="size-4" />
                    {laneName(lane.id)}
                  </span>
                )}
                <span className="text-xs text-ink-3">{toFaDigits(lane.points.length)} پیشنهاد</span>
              </div>
              <p className="text-xs leading-5 text-ink-2">
                {lane.id === "flag" ? (
                  <>
                    در محاسبهٔ ارزان‌ترین و میانه نیامد؛{" "}
                    {lane.min === lane.max ? formatToman(lane.min) : `از ${formatToman(lane.min)} تا ${formatToman(lane.max)}`}
                  </>
                ) : lane.min === lane.max ? (
                  <>
                    <span className="num font-semibold text-ink">{formatToman(lane.min)}</span>
                    {lane.points.length === 1
                      ? <> در {SHOP_NAMES[lane.points[0].offer.shop] ?? lane.points[0].offer.shop}</>
                      : " برای همهٔ پیشنهادها"}
                  </>
                ) : (
                  <>
                    از <span className="num font-semibold text-ink">{formatToman(lane.min)}</span> تا{" "}
                    <span className="num font-semibold text-ink">{formatToman(lane.max)}</span>
                    {lane.points.length > 1 && (
                      <>، میانه <span className="num font-semibold text-ink">{formatToman(lane.median)}</span></>
                    )}
                    {lane.cheapest && <>؛ ارزان‌ترین در {SHOP_NAMES[lane.cheapest.offer.shop] ?? lane.cheapest.offer.shop}</>}
                  </>
                )}
              </p>
              <div
                className="relative"
                style={{ height: plotH }}
                onPointerMove={(e) => {
                  if (e.pointerType !== "mouse" || pinned) return;
                  const p = nearest(e, lane, 16);
                  if (p) setActive(p);
                }}
                onClick={(e) => {
                  const p = nearest(e, lane, 28);
                  if (p) {
                    setActive(p);
                    setFocusKey(p.key);
                    setPinned(true);
                  } else setPinned(false);
                }}
              >
                {ticks.map((t) => (
                  <div key={t} className="absolute inset-y-0 w-px bg-line" style={{ right: `${pos(t)}%` }} aria-hidden />
                ))}
                {lane.id !== "flag" && lane.points.length > 1 && (
                  <>
                    <div
                      className="absolute h-1 rounded-full bg-line-strong"
                      style={{ top: rowY(0) - 2, right: `${pos(lane.min)}%`, left: `${100 - pos(lane.max)}%` }}
                      aria-hidden
                    />
                    <div className="absolute inset-y-0 w-px bg-ink" style={{ right: `${pos(lane.median!)}%` }} aria-hidden />
                  </>
                )}
                {lane.points.map((p) => {
                  const isCheapest = lane.cheapest?.key === p.key;
                  const isActive = active?.key === p.key;
                  const flagged = lane.id === "flag";
                  return (
                    <button
                      key={p.key}
                      type="button"
                      ref={(el) => {
                        if (el) dots.current.set(p.key, el);
                        else dots.current.delete(p.key);
                      }}
                      tabIndex={p.key === startKey ? 0 : -1}
                      aria-label={`${SHOP_NAMES[p.offer.shop] ?? p.offer.shop}، ${formatToman(p.price)} تومان، ${flagged ? "قیمت مشکوک" : AUTH_NAMES[p.offer.authenticity]}`}
                      aria-pressed={isActive}
                      className="pointer-events-none absolute grid place-items-center rounded-full outline-none focus-visible:[&>span]:outline focus-visible:[&>span]:outline-2 focus-visible:[&>span]:outline-offset-2 focus-visible:[&>span]:outline-brand"
                      style={{
                        // Centred on the dot whatever size the global touch-target rule gives the button.
                        width: HIT,
                        height: HIT,
                        minWidth: HIT,
                        minHeight: HIT,
                        right: `${pos(p.price)}%`,
                        top: rowY(rowsByKey.get(p.key) ?? 0),
                        transform: "translate(50%, -50%)",
                      }}
                      onFocus={() => {
                        setFocusKey(p.key);
                        setPinned(false);
                        setActive(p);
                      }}
                      onClick={(e) => {
                        // Enter or Space on a focused dot; pointer presses are handled by the lane.
                        e.stopPropagation();
                        setActive(p);
                        setPinned(true);
                      }}
                    >
                      <span
                        className="block rounded-full"
                        style={{
                          width: DOT,
                          height: DOT,
                          background: flagged ? "var(--color-label)" : COLOR[lane.id],
                          border: `2px solid ${flagged ? "var(--color-flag)" : "var(--color-label)"}`,
                          boxShadow: isActive
                            ? "0 0 0 2px var(--color-brand)"
                            : isCheapest
                              ? "0 0 0 2px var(--color-ink)"
                              : flagged
                                ? "none"
                                : "0 0 0 1px var(--color-line-strong)",
                        }}
                      />
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })}
        <div className="relative h-5 border-t border-line-strong text-xs text-ink-3" aria-hidden>
          {ticks.map((t) => (
            <span key={t} className="num absolute top-1 whitespace-nowrap" style={{ right: `${pos(t)}%`, transform: "translateX(50%)" }}>
              {formatTickToman(t)}
            </span>
          ))}
        </div>
      </div>

      {/* The readout is the touch-friendly text equivalent of hovering a dot. */}
      <div aria-live="polite" className="mt-3 min-h-[3.25rem] rounded-[var(--radius-control)] bg-ground px-3 py-2 text-sm">
        {active ? <Readout point={active} /> : <span className="text-ink-3">روی یک نقطه بزنید یا با کلیدهای جهت‌دار بروید تا فروشگاه و قیمت را ببینید.</span>}
      </div>
      <p className="mt-2 text-xs text-ink-3">
        حلقهٔ تیره: ارزان‌ترین؛ خط تیره: میانه؛ نوار: بازهٔ قیمت‌های معتبر.
      </p>
    </section>
  );
}

function Readout({ point }: { point: SpreadPoint }) {
  const o = point.offer;
  const facts: string[] = [];
  if (o.pack_qty > 1) facts.push(`بستهٔ ${toFaDigits(o.pack_qty)} تایی`);
  if (o.min_qty > 1) facts.push(`حداقل سفارش ${toFaDigits(o.min_qty)}`);
  if (o.stock_qty != null) facts.push(`موجودی ${formatNumber(o.stock_qty)}`);
  facts.push(`بررسی ${formatAgo(o.fetched_at)}`);
  return (
    <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
      <span className="num text-base font-extrabold text-ink">
        {formatToman(point.price)} <span className="text-xs font-semibold text-ink-3">تومان</span>
      </span>
      <span className="font-semibold text-ink-2">
        {SHOP_NAMES[o.shop] ?? o.shop}
        {o.seller && <> · <span dir="auto" className="[unicode-bidi:isolate]">{o.seller}</span></>}
      </span>
      {point.lane !== "flag" && <AuthBadge authenticity={o.authenticity} />}
      <span className="text-xs text-ink-3">{facts.join(" · ")}</span>
      <OfferLink offer={o} />
      {o.price_flag && <span className="w-full text-xs text-flag">{PRICE_FLAG_TEXT[o.price_flag]}</span>}
    </div>
  );
}
