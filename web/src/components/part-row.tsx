import Link from "next/link";
import { ChevronLeft, TriangleAlert } from "lucide-react";

import { partHref, type SearchHit } from "@/lib/api";
import { toFaDigits } from "@/lib/format";
import { PartImage } from "./part-image";
import { PartName } from "./part-name";
import { PriceField } from "./price-field";

/**
 * One part as a reel label. Layout follows the width of its list (container queries), not the screen, because the
 * filter sidebar takes 18rem from the list on laptops: narrow list = two lines (photo + identity + stock, then
 * prices); wide list (48rem+) = photo, identity, a captioned field strip, prices, chevron. The parent list must be
 * an `@container`.
 */
export function PartRow({ hit, from }: { hit: SearchHit; from?: string }) {
  // Original, copy and unknown are three separate prices, each in its own tag and always in the same column,
  // so a class can be compared down the list (never blended). The unit is printed once, above the list.
  const nothingInStock = hit.from_original == null && hit.from_copy == null && hit.from_unknown == null;
  const href = from ? `${partHref(hit.part_key)}?from=${encodeURIComponent(from)}` : partHref(hit.part_key);

  return (
    <li>
      <Link
        href={href}
        className="group grid grid-cols-[auto_minmax(0,1fr)] items-center gap-x-3 gap-y-1.5 rounded-[var(--radius-label)] border border-line bg-label p-2 transition-[box-shadow,transform,border-color] duration-200 ease-[var(--ease-out-expo)] hover:-translate-y-px hover:border-brand-line hover:shadow-label @[37.5rem]:p-3 @[40rem]:grid-cols-[auto_minmax(0,1fr)_minmax(0,20rem)_auto] @[40rem]:gap-x-4"
      >
        <PartImage src={hit.image_url} fallback={hit.package} form={hit.form} size="md" />

        <div className="min-w-0">
          <div className="flex min-w-0 flex-nowrap items-center gap-x-2 gap-y-1">
            <PartName name={hit.name} form={hit.form} oneLine />
            {hit.form === "chip" && hit.package && (
              <span className="ltr shrink-0 rounded-md border border-line bg-ground px-1.5 text-xs font-bold leading-6 text-ink-2">
                {hit.package}
              </span>
            )}
          </div>
          {/* Captioned field strip, like the fields on a reel label. */}
          <dl className="mt-1 flex flex-wrap items-center gap-x-3 text-xs text-ink-3 @[37.5rem]:gap-y-1 @[40rem]:mt-2">
            <div className="flex items-baseline gap-1">
              <dt className="sr-only">موجودی</dt>
              <dd>
                {hit.in_stock_shops ? (
                  <span className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md bg-brand-soft px-2 text-xs font-semibold leading-6 text-brand-dark">
                    <span className="size-1.5 rounded-full bg-brand" aria-hidden />
                    موجود در <b className="num font-extrabold">{toFaDigits(hit.in_stock_shops)}</b> فروشگاه
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-md bg-unk-tint px-2 text-xs font-semibold leading-6 text-ink-3">
                    <span className="size-1.5 rounded-full bg-line-strong" aria-hidden />
                    ناموجود
                  </span>
                )}
              </dd>
            </div>
            <div className="hidden items-baseline gap-1 @[37.5rem]:flex">
              <dt className="sr-only">تعداد قیمت</dt>
              <dd className="text-sm text-ink-2">
                <span className="num">{toFaDigits(hit.offers)}</span> قیمت
              </dd>
            </div>
            {hit.flagged_offers > 0 && (
              <div className="flex items-center gap-1 text-flag">
                <TriangleAlert className="size-3.5" aria-hidden />
                <dd className="text-sm">{toFaDigits(hit.flagged_offers)} قیمت مشکوک</dd>
              </div>
            )}
          </dl>
        </div>

        <div className="col-span-2 @[40rem]:col-span-1">
          {nothingInStock ? (
            <p className="text-sm text-ink-3">فعلاً در هیچ فروشگاهی موجود نیست.</p>
          ) : (
            <div className="grid grid-cols-3 gap-2">
              <PriceField band="orig" price={hit.from_original} />
              <PriceField band="copy" price={hit.from_copy} />
              <PriceField band="unk" price={hit.from_unknown} />
            </div>
          )}
        </div>

        <ChevronLeft
          className="hidden size-5 text-ink-3 transition-transform duration-200 group-hover:-translate-x-0.5 @[40rem]:block"
          aria-hidden
        />
      </Link>
    </li>
  );
}
