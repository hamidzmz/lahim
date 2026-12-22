"use client";

import { useMemo, useState } from "react";
import { Calculator, Minus, Plus } from "lucide-react";

import type { Offer } from "@/lib/api";
import { formatToman, toAsciiDigits, toFaDigits } from "@/lib/format";
import { SHOP_NAMES } from "@/lib/labels";
import { AuthBadge } from "./auth-badge";
import { quotes } from "@/lib/quote";
import { AddToList } from "./add-to-list";
import { OfferLink } from "./offer-link";

const PRESETS = [1, 10, 50, 100];

/**
 * "How much for N pieces?": the real total at every shop for that quantity, after pack sizes, minimum
 * orders, quantity breaks and stock. The cheapest per piece at 1 is often not the cheapest at 100.
 */
export function QuantityCalculator({
  offers,
  part,
}: {
  offers: Offer[];
  part: { key: string; name: string; form: import("@/lib/api").Form; image: string };
}) {
  const [qty, setQty] = useState(1);
  const list = useMemo(() => quotes(offers, qty), [offers, qty]);
  const top = list.slice(0, 5);
  const set = (n: number) => setQty(Math.max(1, Math.min(100000, Math.round(n) || 1)));

  return (
    <section aria-labelledby="qty-h" className="rounded-[var(--radius-label)] border border-line bg-label p-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="qty-h" className="flex items-center gap-2 font-extrabold text-ink">
          <Calculator className="size-[18px] text-ink-2" aria-hidden />
          قیمت برای تعداد دلخواه
        </h2>
        <div className="flex items-center gap-2">
          <div className="flex items-stretch overflow-hidden lg:h-10 rounded-[var(--radius-control)] border border-line-strong">
            <button type="button" onClick={() => set(qty - 1)} className="min-w-11 px-2.5 hover:bg-ground" aria-label="یکی کمتر">
              <Minus className="size-4" aria-hidden />
            </button>
            <input
              inputMode="numeric"
              aria-label="تعداد"
              value={toFaDigits(qty)}
              onChange={(e) => set(Number(toAsciiDigits(e.target.value).replace(/\D/g, "")))}
              className="num w-16 border-x border-line-strong bg-white text-center font-bold text-ink outline-none"
            />
            <button type="button" onClick={() => set(qty + 1)} className="min-w-11 px-2.5 hover:bg-ground" aria-label="یکی بیشتر">
              <Plus className="size-4" aria-hidden />
            </button>
          </div>
          <div className="hidden gap-1 sm:flex">
            {PRESETS.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => set(p)}
                aria-pressed={qty === p}
                className={`num h-10 min-w-10 rounded-[var(--radius-control)] border px-2 text-sm font-bold ${
                  qty === p ? "border-brand bg-brand text-white" : "border-line-strong text-ink-2 hover:border-brand"
                }`}
              >
                {toFaDigits(p)}
              </button>
            ))}
          </div>
        </div>
      </div>

      {top.length === 0 ? (
        <p className="mt-3 text-sm text-ink-2">برای این تعداد هیچ فروشگاهی موجودی کافی ندارد.</p>
      ) : (
        // Rows follow the width of this card, not the screen. Narrow (a phone): each shop is its own small card, top to
        // bottom: rank + shop + badge, the note, then the total with the per-piece price beside a full-width buy button.
        // From 32 rem it is one plain line: rank, shop and note, total, button.
        <ol data-quote-list="" aria-label="قیمت در فروشگاه‌ها" className="@container mt-3 flex flex-col gap-2.5 @lg:gap-0 @lg:divide-y @lg:divide-line">
          {top.map((q, i) => {
            return (
              <li
                key={`${q.offer.url}-${q.offer.seller}`}
                className="grid grid-cols-[auto_minmax(0,1fr)] items-center gap-x-3 gap-y-2.5 rounded-[var(--radius-control)] border border-line bg-ground/50 p-3 @lg:grid-cols-[auto_minmax(0,1fr)_auto_auto] @lg:rounded-none @lg:border-0 @lg:bg-transparent @lg:px-0 @lg:py-2.5"
              >
                <span className={`num flex size-7 items-center justify-center rounded-full text-xs font-bold @lg:size-6 ${i === 0 ? "bg-brand text-white" : "bg-label text-ink-2 ring-1 ring-line @lg:bg-ground @lg:ring-0"}`}>
                  {toFaDigits(i + 1)}
                </span>
                <span className="min-w-0">
                  <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
                    <span className="font-bold text-ink">{SHOP_NAMES[q.offer.shop] ?? q.offer.shop}</span>
                    {q.offer.seller && <span className="text-xs text-ink-3">· {q.offer.seller}</span>}
                    <AuthBadge authenticity={q.offer.authenticity} />
                  </span>
                  <span className="mt-1 block text-xs leading-5 text-ink-3">{notes(q, qty)}</span>
                </span>
                <span className="col-span-2 flex flex-col gap-2.5 @lg:contents">
                  <span className="flex items-baseline justify-between gap-3 @lg:block @lg:text-end">
                    <span className="num text-lg font-extrabold leading-6 text-ink @lg:block @lg:text-base">{formatToman(q.total)}</span>
                    <span className="whitespace-nowrap text-xs text-ink-3 @lg:block">
                      هر عدد <span className="num">{formatToman(q.unitPrice)}</span>
                    </span>
                  </span>
                  <OfferLink offer={q.offer} className="!w-full @lg:!w-28" />
                </span>
              </li>
            );
          })}
        </ol>
      )}
      <div className="mt-3 border-t border-line pt-3">
        <AddToList part={part} qty={qty} />
      </div>
    </section>
  );
}

function notes(q: ReturnType<typeof quotes>[number], qty: number): string {
  const bits: string[] = [];
  if (q.offer.pack_qty > 1) bits.push(`${toFaDigits(q.units)} بستهٔ ${toFaDigits(q.offer.pack_qty)} عددی`);
  if (q.breakAt) bits.push(`قیمت عمده از ${toFaDigits(q.breakAt)} عدد`);
  if (q.offer.min_qty > 1 && q.units > Math.ceil(qty / Math.max(1, q.offer.pack_qty))) bits.push(`حداقل سفارش ${toFaDigits(q.offer.min_qty)} عدد`);
  if (q.extra > 0) bits.push(`${toFaDigits(q.extra)} عدد اضافه`);
  return bits.join(" · ") || "دقیقاً همین تعداد";
}
