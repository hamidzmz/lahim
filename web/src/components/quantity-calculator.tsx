"use client";

import { useMemo, useState } from "react";
import { Calculator, Minus, Plus } from "lucide-react";

import type { Offer } from "@/lib/api";
import { formatToman, toAsciiDigits, toFaDigits } from "@/lib/format";
import { AUTH_NAMES, SHOP_NAMES, authBand } from "@/lib/labels";
import { quotes } from "@/lib/quote";
import { AddToList } from "./add-to-list";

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
          قیمت برای تعداد شما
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
        <ol className="mt-3 divide-y divide-line">
          {top.map((q, i) => {
            const band = authBand(q.offer.authenticity);
            return (
              <li key={`${q.offer.url}-${q.offer.seller}`} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2.5">
                <span className={`num flex size-6 items-center justify-center rounded-full text-xs font-bold ${i === 0 ? "bg-brand text-white" : "bg-ground text-ink-2"}`}>
                  {toFaDigits(i + 1)}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="font-bold text-ink">{SHOP_NAMES[q.offer.shop] ?? q.offer.shop}</span>
                  {q.offer.seller && <span className="text-xs text-ink-3"> · {q.offer.seller}</span>}
                  <span
                    className={`ms-2 rounded-[4px] px-1.5 text-xs font-bold leading-5 ${
                      band === "orig" ? "bg-orig text-white" : band === "copy" ? "bg-copy text-white" : "bg-unk-tint text-ink-2"
                    }`}
                  >
                    {AUTH_NAMES[q.offer.authenticity]}
                  </span>
                  <span className="block text-xs text-ink-3">
                    {notes(q, qty)}
                  </span>
                </span>
                <span className="text-end">
                  <span className="num block font-extrabold text-ink">{formatToman(q.total)}</span>
                  <span className="text-xs text-ink-3">
                    هر عدد <span className="num">{formatToman(q.unitPrice)}</span>
                  </span>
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
  if (q.offer.min_qty > 1 && q.units > Math.ceil(qty / Math.max(1, q.offer.pack_qty))) bits.push(`حداقل سفارش ${toFaDigits(q.offer.min_qty)}`);
  if (q.extra > 0) bits.push(`${toFaDigits(q.extra)} عدد اضافه`);
  return bits.join(" · ") || "دقیقاً همین تعداد";
}
