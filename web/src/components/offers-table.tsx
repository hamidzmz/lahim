"use client";

import { useMemo, useState } from "react";
import { ArrowDownWideNarrow, FileText, Minus, Plus, TriangleAlert } from "lucide-react";

import { AppSelect } from "@/components/app-select";
import type { Form, Offer } from "@/lib/api";
import { formatAgo, formatNumber, formatToman, toAsciiDigits, toFaDigits } from "@/lib/format";
import { PRICE_FLAG_TEXT, SHOP_NAMES, authBand, type AuthBand } from "@/lib/labels";
import { quote, type Quote } from "@/lib/quote";
import { AddToList } from "./add-to-list";
import { AuthBadge } from "./auth-badge";
import { OfferLink } from "./offer-link";
import { PartImage } from "./part-image";

type Filter = "all" | AuthBand;
type Sort = "price" | "stock" | "shop";

const PRESETS = [1, 10, 50, 100];

/**
 * Every offer for one part, and what N pieces really cost at each shop. One list, so a phone never shows the same
 * shops twice: at quantity 1 the price is per piece; above 1 it is the total for that quantity after pack sizes,
 * minimum orders, quantity breaks and stock (`quote()`, the same rules as the BOM optimizer), and "cheapest" sorts
 * by that total. Flagged and out-of-stock offers never get a total and are never marked cheapest (L2).
 *
 * Layout follows the width of the list, not the screen: two lines below 44rem (badge, shop, price; then stock and
 * terms, buttons), one line from 44rem (tablets), and a table from 1024 px.
 */
export function OffersTable({
  offers,
  partDatasheet,
  part,
}: {
  offers: Offer[];
  partDatasheet?: string;
  part: { key: string; name: string; form: Form; image: string };
}) {
  const [filter, setFilter] = useState<Filter>("all");
  const [sort, setSort] = useState<Sort>("price");
  const [showOut, setShowOut] = useState(false);
  const [qty, setQty] = useState(1);
  const set = (n: number) => setQty(Math.max(1, Math.min(100000, Math.round(n) || 1)));

  const counts = useMemo(() => {
    const c = { all: 0, orig: 0, copy: 0, unk: 0 } as Record<Filter, number>;
    for (const o of offers) if (o.in_stock || showOut) {
      c.all += 1;
      c[authBand(o.authenticity)] += 1;
    }
    return c;
  }, [offers, showOut]);

  const quoted = useMemo(() => new Map(offers.map((o) => [o, qty > 1 ? quote(o, qty) : null])), [offers, qty]);

  const rows = useMemo(() => {
    const visible = offers.filter(
      (o) => (showOut || o.in_stock) && (filter === "all" || authBand(o.authenticity) === filter),
    );
    const price = (o: Offer) => (o.price_flag || o.unit_price_toman == null ? Infinity : o.unit_price_toman);
    // Above 1 piece: offers that can fill the order, by total; then the rest by price per piece.
    const cost = (o: Offer): [number, number] => {
      if (qty === 1) return [0, price(o)];
      const q = quoted.get(o);
      return q ? [0, q.total] : [1, price(o)];
    };
    return [...visible].sort((a, b) => {
      if (sort === "stock") return (b.stock_qty ?? -1) - (a.stock_qty ?? -1) || price(a) - price(b);
      if (sort === "shop") return a.shop.localeCompare(b.shop) || price(a) - price(b);
      const [ka, va] = cost(a);
      const [kb, vb] = cost(b);
      return (Number(b.in_stock ?? 0) - Number(a.in_stock ?? 0)) || ka - kb || va - vb;
    });
  }, [offers, filter, sort, showOut, qty, quoted]);

  const outCount = offers.filter((o) => !o.in_stock).length;
  const many = qty > 1;

  return (
    <section aria-labelledby="offers-h" className="mt-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <h2 id="offers-h" className="text-xl font-extrabold text-ink">
          قیمت در فروشگاه‌ها
        </h2>
        <div className="flex items-center gap-2 text-sm text-ink-2">
          <ArrowDownWideNarrow className="size-4" aria-hidden />
          مرتب‌سازی
          <AppSelect
            label="مرتب‌سازی قیمت‌ها"
            value={sort}
            onValueChange={(v) => setSort(v as Sort)}
            options={[
              { value: "price", label: many ? `ارزان‌ترین برای ${toFaDigits(qty)} عدد` : "ارزان‌ترین هر عدد" },
              { value: "stock", label: "بیشترین موجودی" },
              { value: "shop", label: "نام فروشگاه" },
            ]}
            className="w-48"
          />
        </div>
      </div>

      {/* Quantity: the stepper, the presets (on phones too) and "add N to my list". */}
      <div className="mt-3 rounded-[var(--radius-label)] border border-line bg-label p-3">
        <div className="flex flex-wrap items-end gap-x-4 gap-y-3">
          <div>
            <label htmlFor="offer-qty" className="block text-xs font-semibold text-ink-2">
              تعداد
            </label>
            <div className="mt-1 flex flex-wrap items-center gap-2">
              <div className="flex items-stretch overflow-hidden lg:h-10 rounded-[var(--radius-control)] border border-line-strong">
                <button type="button" onClick={() => set(qty - 1)} className="min-w-11 px-2.5 hover:bg-ground" aria-label="یکی کمتر">
                  <Minus className="size-4" aria-hidden />
                </button>
                <input
                  id="offer-qty"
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
              <div className="flex gap-1" role="group" aria-label="تعدادهای آماده">
                {PRESETS.map((p) => (
                  <button
                    key={p}
                    type="button"
                    onClick={() => set(p)}
                    aria-pressed={qty === p}
                    className={`num h-10 min-w-11 rounded-[var(--radius-control)] border px-2 text-sm font-bold ${
                      qty === p ? "border-brand bg-brand text-white" : "border-line-strong text-ink-2 hover:border-brand"
                    }`}
                  >
                    {toFaDigits(p)}
                  </button>
                ))}
              </div>
            </div>
          </div>
          <AddToList part={part} qty={qty} />
        </div>
        {many && (
          <p className="mt-2 text-xs leading-5 text-ink-3">
            قیمت هر فروشگاه جمع کل {toFaDigits(qty)} عدد است، با بسته‌بندی، حداقل سفارش، قیمت عمده و موجودی همان فروشگاه.
          </p>
        )}
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2" role="group" aria-label="اصالت">
        {(["all", "orig", "copy", "unk"] as const).map((f) =>
          counts[f] || f === "all" ? (
            <button
              key={f}
              type="button"
              aria-pressed={filter === f}
              onClick={() => setFilter(f)}
              className={`min-h-11 sm:min-h-10 rounded-full border px-3.5 text-sm font-semibold transition-colors duration-150 ${
                filter === f ? "border-brand bg-brand text-white" : "border-line-strong bg-label text-ink-2 hover:border-brand"
              }`}
            >
              {f === "all" ? "همه" : f === "orig" ? "اصل" : f === "copy" ? "کپی" : "نامشخص"}{" "}
              <span className="num text-xs opacity-90">{toFaDigits(counts[f])}</span>
            </button>
          ) : null,
        )}
        {outCount > 0 && (
          <label className="ms-auto flex min-h-11 sm:min-h-10 items-center gap-2 text-sm text-ink-2">
            <input type="checkbox" checked={showOut} onChange={(e) => setShowOut(e.target.checked)} className="size-4" />
            نمایش ناموجودها ({toFaDigits(outCount)})
          </label>
        )}
      </div>

      {rows.length === 0 ? (
        <p className="mt-4 rounded-[var(--radius-label)] bg-label p-4 text-ink-2 ring-1 ring-line">
          با این فیلتر قیمتی پیدا نشد.
        </p>
      ) : (
        <div className="@container mt-3 overflow-hidden rounded-[var(--radius-label)] border border-line bg-label">
          <table className="w-full border-collapse text-sm">
            <thead className="hidden bg-ground text-xs text-ink-3 lg:table-header-group">
              <tr>
                <th scope="col" className="px-4 py-2.5 text-start font-semibold">فروشگاه</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">اصالت</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">
                  {many ? `قیمت ${toFaDigits(qty)} عدد (تومان)` : "قیمت هر عدد (تومان)"}
                </th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">حداقل خرید / بسته</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">موجودی</th>
                <th scope="col" className="px-4 py-2.5"><span className="sr-only">خرید</span></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((o, i) => {
                const q = quoted.get(o) ?? null;
                return (
                  <OfferRow
                    key={`${o.shop}-${o.seller}-${o.url}`}
                    offer={o}
                    partDatasheet={partDatasheet}
                    qty={qty}
                    quote={q}
                    best={i === 0 && sort === "price" && !o.price_flag && !!o.in_stock && (!many || !!q)}
                  />
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function OfferRow({
  offer: o,
  best,
  partDatasheet,
  qty,
  quote: q,
}: {
  offer: Offer;
  best: boolean;
  partDatasheet?: string;
  qty: number;
  quote: Quote | null;
}) {
  const shop = SHOP_NAMES[o.shop] ?? o.shop;
  const breaks = o.price_breaks.filter((b) => b.min_qty > 1);
  const terms = [
    o.pack_qty > 1 ? `بستهٔ ${toFaDigits(o.pack_qty)} عددی` : null,
    o.min_qty > 1 ? `حداقل ${toFaDigits(o.min_qty)} عدد` : null,
  ].filter(Boolean);
  const stock = o.in_stock ? (o.stock_qty != null ? `${formatNumber(o.stock_qty)} عدد موجود` : "موجود") : "ناموجود";
  const sheet = o.datasheet_url && o.datasheet_url !== partDatasheet ? o.datasheet_url : null;
  const cheapest = best && (
    <span className="rounded-[4px] bg-brand px-1.5 text-xs font-bold leading-5 text-white">ارزان‌ترین</span>
  );

  // The cells are placed on a grid below 1024 px (the table header is hidden there):
  //   below 44rem:  [badge shop · seller / title]        [price]
  //                 [stock · terms · age]                [buttons]
  //   from 44rem:   [badge shop · seller / title] [stock · terms · age] [price] [buttons]
  // The badge and the terms are drawn inside other cells below 1024 px and in their own columns from 1024 px.
  return (
    <tr
      className={`grid grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3 gap-y-1.5 border-t border-line px-3 py-2.5 first:border-t-0 @[44rem]:grid-cols-[minmax(0,1fr)_minmax(0,13rem)_auto_auto] @[44rem]:gap-x-4 lg:table-row lg:p-0 ${o.in_stock ? "" : "bg-ground/60"}`}
    >
      <td className="col-start-1 row-start-1 min-w-0 lg:px-4 lg:py-3">
        <div className="flex items-center gap-3">
          <span className="hidden lg:block"><PartImage src={o.image_url} size="sm" /></span>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span className="lg:hidden"><AuthBadge authenticity={o.authenticity} /></span>
              <span className="font-bold text-ink">{shop}</span>
            </div>
            {o.seller && <div className="hidden text-xs text-ink-3 lg:block">فروشنده: {o.seller}</div>}
            {/* Below 1024 px the seller leads the title line, so the shop line stays one line. */}
            <div className="mt-0.5 truncate text-xs leading-5 text-ink-3 lg:max-w-[28ch]" title={o.seller ? `${o.seller} · ${o.title}` : o.title}>
              {o.seller && <span className="lg:hidden">{o.seller} · </span>}
              {o.title}
            </div>
          </div>
        </div>
      </td>
      <td className="hidden lg:table-cell lg:px-3 lg:py-3">
        <AuthBadge authenticity={o.authenticity} />
      </td>
      <td className="col-start-2 row-start-1 @[44rem]:col-start-3 lg:px-3 lg:py-3">
        <span className="flex flex-col items-end lg:items-start">
          {o.unit_price_toman == null ? (
            <span className="text-ink-3">بدون قیمت</span>
          ) : o.price_flag ? (
            <>
              <s className="num text-base font-bold text-flag decoration-2">{formatToman(o.unit_price_toman)}</s>
              <span className="flex items-center gap-1 text-xs font-semibold text-flag">
                <TriangleAlert className="size-3.5" aria-hidden />
                {o.price_flag === "too_low" ? "قیمت مشکوک" : "قیمت غیرعادی"}
              </span>
              <span className="sr-only">{PRICE_FLAG_TEXT[o.price_flag]}</span>
            </>
          ) : qty > 1 && q ? (
            <>
              <span className="flex flex-col items-end gap-1 lg:flex-row lg:flex-wrap lg:items-center lg:gap-x-2">
                {cheapest}
                <span className="num text-base font-extrabold leading-6 text-ink">{formatToman(q.total)}</span>
              </span>
              <span className="text-xs text-ink-3">
                هر عدد <span className="num">{formatToman(q.unitPrice)}</span>
              </span>
              {quoteNote(q) && <span className="text-xs text-ink-3">{quoteNote(q)}</span>}
            </>
          ) : (
            <>
              <span className="flex flex-col items-end gap-1 lg:flex-row lg:flex-wrap lg:items-center lg:gap-x-2">
                {cheapest}
                <span className={`num text-base font-extrabold leading-6 ${qty > 1 ? "text-ink-3" : "text-ink"}`}>
                  {formatToman(o.unit_price_toman)}
                </span>
              </span>
              {qty > 1 ? (
                <span className="text-xs text-ink-3">
                  {o.in_stock ? `هر عدد؛ موجودی برای ${toFaDigits(qty)} عدد کافی نیست` : "هر عدد"}
                </span>
              ) : (
                breaks.length > 0 && (
                  <span className="text-xs text-ink-3">
                    از {toFaDigits(breaks[0].min_qty)} عدد: <span className="num">{formatToman(breaks[0].unit_price_toman)}</span>
                  </span>
                )
              )}
            </>
          )}
        </span>
      </td>
      <td className="hidden text-ink-2 lg:table-cell lg:px-3 lg:py-3">
        {o.pack_qty > 1 && <div>بستهٔ {toFaDigits(o.pack_qty)} عددی</div>}
        <div>{o.min_qty > 1 ? `حداقل ${toFaDigits(o.min_qty)} عدد` : "تک‌فروشی"}</div>
      </td>
      <td className="col-start-1 row-start-2 min-w-0 text-xs leading-5 text-ink-2 @[44rem]:col-start-2 @[44rem]:row-start-1 lg:px-3 lg:py-3 lg:text-sm">
        {/* Stock and order terms read as one group; the price age is its own item, so a wrapped line never starts
            with a separator. */}
        <span className="flex flex-wrap gap-x-3 lg:block">
          <span>
            <span className={`lg:whitespace-nowrap ${o.in_stock ? "" : "font-semibold"}`}>{stock}</span>
            {terms.map((t) => (
              <span key={t} className="lg:hidden">
                <span aria-hidden> · </span>
                {t}
              </span>
            ))}
          </span>
          <span className="text-ink-3 lg:block lg:whitespace-nowrap">
            {/* "price 3 days ago": next to "in stock" on one line, a bare age would read as a stock date. */}
            <span className="lg:hidden">قیمت </span>
            {formatAgo(o.fetched_at)}
          </span>
        </span>
      </td>
      <td className="col-start-2 row-start-2 @[44rem]:col-start-4 @[44rem]:row-start-1 lg:px-4 lg:py-3">
        {/* The layout lives in this wrapper, not on the cell: a table cell ignores flex and gap. In RTL,
            justify-end puts the buy button on the left edge of every row, so the column lines up. */}
        <div className="flex items-center justify-end gap-2">
          {sheet && (
            <a
              href={sheet}
              target="_blank"
              rel="noopener noreferrer"
              aria-label={`دیتاشیت ${shop}`}
              title={`دیتاشیت ${shop}`}
              className="btn-quiet w-11 shrink-0 !px-0 xl:w-auto xl:!px-3.5"
            >
              <FileText className="size-4" aria-hidden />
              <span className="hidden xl:inline">دیتاشیت</span>
            </a>
          )}
          <OfferLink offer={o} className="max-lg:w-24" />
        </div>
      </td>
    </tr>
  );
}

/** Only what changes the order: packs, quantity breaks, minimums and spare pieces. Nothing for an exact match. */
function quoteNote(q: Quote): string {
  const bits: string[] = [];
  if (q.offer.pack_qty > 1) bits.push(`${toFaDigits(q.units)} بستهٔ ${toFaDigits(q.offer.pack_qty)} عددی`);
  if (q.breakAt) bits.push(`قیمت عمده از ${toFaDigits(q.breakAt)} عدد`);
  if (q.extra > 0) bits.push(`${toFaDigits(q.extra)} عدد اضافه`);
  return bits.join(" · ");
}
