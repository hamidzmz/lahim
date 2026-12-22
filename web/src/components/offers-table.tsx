"use client";

import { useMemo, useState } from "react";
import { ArrowDownWideNarrow, FileText, TriangleAlert } from "lucide-react";

import { AppSelect } from "@/components/app-select";
import type { Offer } from "@/lib/api";
import { formatAgo, formatToman, toFaDigits } from "@/lib/format";
import { PRICE_FLAG_TEXT, SHOP_NAMES, authBand, type AuthBand } from "@/lib/labels";
import { AuthBadge } from "./auth-badge";
import { OfferLink } from "./offer-link";
import { PartImage } from "./part-image";

type Filter = "all" | AuthBand;
type Sort = "price" | "stock" | "shop";

/** Every offer for one part. Cards below 1024 px, a table from 1024 px; same data, same order. */
export function OffersTable({ offers, partDatasheet }: { offers: Offer[]; partDatasheet?: string }) {
  const [filter, setFilter] = useState<Filter>("all");
  const [sort, setSort] = useState<Sort>("price");
  const [showOut, setShowOut] = useState(false);

  const counts = useMemo(() => {
    const c = { all: 0, orig: 0, copy: 0, unk: 0 } as Record<Filter, number>;
    for (const o of offers) if (o.in_stock || showOut) {
      c.all += 1;
      c[authBand(o.authenticity)] += 1;
    }
    return c;
  }, [offers, showOut]);

  const rows = useMemo(() => {
    const visible = offers.filter(
      (o) => (showOut || o.in_stock) && (filter === "all" || authBand(o.authenticity) === filter),
    );
    const price = (o: Offer) => (o.price_flag || o.unit_price_toman == null ? Infinity : o.unit_price_toman);
    return [...visible].sort((a, b) => {
      if (sort === "stock") return (b.stock_qty ?? -1) - (a.stock_qty ?? -1) || price(a) - price(b);
      if (sort === "shop") return a.shop.localeCompare(b.shop) || price(a) - price(b);
      return (Number(b.in_stock ?? 0) - Number(a.in_stock ?? 0)) || price(a) - price(b);
    });
  }, [offers, filter, sort, showOut]);

  const outCount = offers.filter((o) => !o.in_stock).length;

  return (
    <section aria-labelledby="offers-h" className="mt-8">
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
              { value: "price", label: "ارزان‌ترین هر عدد" },
              { value: "stock", label: "بیشترین موجودی" },
              { value: "shop", label: "نام فروشگاه" },
            ]}
            className="w-48"
          />
        </div>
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
        <div className="mt-3 overflow-hidden rounded-[var(--radius-label)] border border-line bg-label">
          <table className="w-full border-collapse text-sm">
            <thead className="hidden bg-ground text-xs text-ink-3 lg:table-header-group">
              <tr>
                <th scope="col" className="px-4 py-2.5 text-start font-semibold">فروشگاه</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">اصالت</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">قیمت هر عدد (تومان)</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">حداقل خرید / بسته</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">موجودی</th>
                <th scope="col" className="px-4 py-2.5"><span className="sr-only">خرید</span></th>
              </tr>
            </thead>
            <tbody>
              {rows.map((o, i) => (
                <OfferRow key={`${o.shop}-${o.seller}-${o.url}`} offer={o} partDatasheet={partDatasheet} best={i === 0 && sort === "price" && !o.price_flag && !!o.in_stock} />
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function OfferRow({ offer: o, best, partDatasheet }: { offer: Offer; best: boolean; partDatasheet?: string }) {
  const shop = SHOP_NAMES[o.shop] ?? o.shop;
  const breaks = o.price_breaks.filter((b) => b.min_qty > 1);
  // Below 1024 px a row is a small card (shop and badge; price and order terms; stock; buttons), laid out on a two
  // column grid whose placement is spelled out per cell. From 1024 px it is a table row.
  return (
    <tr className={`grid grid-cols-[minmax(0,1fr)_auto] items-start gap-x-3 gap-y-2 border-t border-line p-3.5 first:border-t-0 lg:table-row lg:p-0 ${o.in_stock ? "" : "bg-ground/60"}`}>
      <td className="col-start-1 row-start-1 lg:px-4 lg:py-3">
        <div className="flex items-center gap-3">
        <span className="hidden lg:block"><PartImage src={o.image_url} size="sm" /></span>
        <div className="min-w-0">
        <div className="font-bold text-ink">{shop}</div>
        {o.seller && <div className="text-xs text-ink-3">فروشنده: {o.seller}</div>}
        <div className="mt-0.5 line-clamp-2 text-xs leading-5 text-ink-3 lg:line-clamp-1 lg:max-w-[34ch]" title={o.title}>
          {o.title}
        </div>
        </div>
        </div>
      </td>
      <td className="col-start-2 row-start-1 lg:px-3 lg:py-3">
        <AuthBadge authenticity={o.authenticity} />
      </td>
      <td className="col-start-1 row-start-2 lg:px-3 lg:py-3">
        {o.unit_price_toman == null ? (
          <span className="text-ink-3">بدون قیمت</span>
        ) : o.price_flag ? (
          <span className="flex flex-col items-start">
            <s className="num text-lg font-bold text-flag decoration-2 lg:text-base">{formatToman(o.unit_price_toman)}</s>
            <span className="flex items-center gap-1 text-xs font-semibold text-flag">
              <TriangleAlert className="size-3.5" aria-hidden />
              {o.price_flag === "too_low" ? "قیمت مشکوک" : "قیمت غیرعادی"}
            </span>
            <span className="sr-only">{PRICE_FLAG_TEXT[o.price_flag]}</span>
          </span>
        ) : (
          <span className="flex flex-col items-start">
            <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span className="num text-lg font-extrabold leading-6 text-ink lg:text-base">{formatToman(o.unit_price_toman)}</span>
              {best && <span className="rounded-[4px] bg-brand px-1.5 text-xs font-bold leading-5 text-white">ارزان‌ترین</span>}
            </span>
            {breaks.length > 0 && (
              <span className="text-xs text-ink-3">
                از {toFaDigits(breaks[0].min_qty)} عدد: <span className="num">{formatToman(breaks[0].unit_price_toman)}</span>
              </span>
            )}
          </span>
        )}
      </td>
      <td className="col-start-2 row-start-2 text-end text-xs leading-5 text-ink-2 lg:px-3 lg:py-3 lg:text-start lg:text-sm">
        {o.pack_qty > 1 && <div>بستهٔ {toFaDigits(o.pack_qty)} عددی</div>}
        <div>{o.min_qty > 1 ? `حداقل ${toFaDigits(o.min_qty)} عدد` : "تک‌فروشی"}</div>
      </td>
      <td className="col-span-2 row-start-3 flex flex-wrap items-center gap-x-2 text-xs text-ink-2 lg:table-cell lg:px-3 lg:py-3 lg:text-sm">
        <span>{o.in_stock ? (o.stock_qty != null ? `${toFaDigits(o.stock_qty)} عدد موجود` : "موجود") : "ناموجود"}</span>
        <span className="text-ink-3 lg:block">{formatAgo(o.fetched_at)}</span>
      </td>
      <td className="col-span-2 row-start-4 lg:px-4 lg:py-3">
        {/* The layout lives in this wrapper, not on the cell: a table cell ignores flex and gap. In RTL,
            justify-end puts the buy button on the left edge of every row, so the column lines up. */}
        <div className="flex items-center justify-end gap-2">
          {o.datasheet_url && o.datasheet_url !== partDatasheet && (
            <a href={o.datasheet_url} target="_blank" rel="noopener noreferrer" className="btn-quiet shrink-0">
              <FileText className="size-4" aria-hidden />
              دیتاشیت
            </a>
          )}
          <OfferLink offer={o} className="max-lg:flex-1" />
        </div>
      </td>
    </tr>
  );
}
