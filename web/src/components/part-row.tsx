import Link from "next/link";
import { ChevronLeft, TriangleAlert } from "lucide-react";

import { partHref, type SearchHit } from "@/lib/api";
import { toFaDigits } from "@/lib/format";
import { PartImage } from "./part-image";
import { PartName } from "./part-name";
import { PriceField } from "./price-field";

/**
 * One part as a reel label. Phone: two lines (photo + identity + stock, then prices). Wider: photo,
 * identity, a captioned field strip, prices, chevron.
 */
export function PartRow({ hit, from }: { hit: SearchHit; from?: string }) {
  const hasKnown = hit.from_original != null || hit.from_copy != null;
  // Original, copy and unknown are three separate prices, each shown as its own tag (never blended).
  const showUnknown = hasKnown && hit.from_unknown != null;
  const tags = hasKnown ? (showUnknown ? 3 : 2) : 1;
  const nothingInStock = !hasKnown && hit.from_unknown == null;
  const href = from ? `${partHref(hit.part_key)}?from=${encodeURIComponent(from)}` : partHref(hit.part_key);

  return (
    <li>
      <Link
        href={href}
        className="group grid grid-cols-[auto_minmax(0,1fr)] items-center gap-x-3 gap-y-1.5 rounded-[var(--radius-label)] border border-line bg-label p-2 transition-[box-shadow,transform,border-color] duration-200 ease-[var(--ease-out-expo)] hover:-translate-y-px hover:border-brand-line hover:shadow-label sm:grid-cols-[auto_minmax(0,1fr)_minmax(0,27rem)_auto] sm:gap-x-4 sm:p-3"
      >
        <PartImage src={hit.image_url} fallback={hit.package} form={hit.form} size="md" />

        <div className="min-w-0">
          <div className="flex min-w-0 flex-nowrap items-center gap-x-2 gap-y-1 sm:flex-wrap">
            <PartName name={hit.name} form={hit.form} oneLine />
            {hit.form === "chip" && hit.package && (
              <span className="ltr shrink-0 rounded-md border border-line bg-ground px-1.5 text-xs font-bold leading-6 text-ink-2">
                {hit.package}
              </span>
            )}
          </div>
          {/* Captioned field strip, like the fields on a reel label. */}
          <dl className="mt-1 flex flex-wrap items-center gap-x-3 text-xs text-ink-3 sm:mt-2 ">
            <div className="flex items-baseline gap-1 sm:ps-0">
              <dt className="sr-only">موجودی</dt>
              <dd>
                {hit.in_stock_shops ? (
                  <span className="inline-flex items-center gap-1.5 rounded-md bg-brand-soft px-2 text-xs font-semibold leading-6 text-brand-dark">
                    <span className="size-1.5 rounded-full bg-brand" aria-hidden />
                    موجود در <b className="num font-extrabold">{toFaDigits(hit.in_stock_shops)}</b> فروشگاه
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1.5 rounded-md bg-unk-tint px-2 text-xs font-semibold leading-6 text-ink-3">
                    <span className="size-1.5 rounded-full bg-line-strong" aria-hidden />
                    ناموجود
                  </span>
                )}
              </dd>
            </div>
            <div className="hidden items-baseline gap-1 ps-3 sm:flex">
              <dt>پیشنهاد</dt>
              <dd className="num text-sm text-ink-2">{toFaDigits(hit.offers)}</dd>
            </div>
            {!nothingInStock && (
              <div className="flex items-baseline gap-1 sm:ps-3">
                <dt className="sr-only">واحد قیمت</dt>
                <dd className="text-xs text-ink-3">قیمت هر عدد، تومان</dd>
              </div>
            )}
            {hit.flagged_offers > 0 && (
              <div className="flex items-center gap-1 text-flag sm:ps-3">
                <TriangleAlert className="size-3.5" aria-hidden />
                <dd className="text-sm">{toFaDigits(hit.flagged_offers)} قیمت مشکوک</dd>
              </div>
            )}
          </dl>
        </div>

        <div className="col-span-2 sm:col-span-1">
          {nothingInStock ? (
            <p className="text-sm text-ink-3">الان هیچ فروشگاهی موجود ندارد.</p>
          ) : (
            <>
              <div className={`grid gap-2 ${tags === 3 ? "grid-cols-3" : tags === 2 ? "grid-cols-2" : "grid-cols-1"}`}>
                {hasKnown ? (
                  <>
                    <PriceField band="orig" price={hit.from_original} />
                    <PriceField band="copy" price={hit.from_copy} />
                    {showUnknown && <PriceField band="unk" price={hit.from_unknown} />}
                  </>
                ) : (
                  <PriceField band="unk" price={hit.from_unknown} />
                )}
              </div>
            </>
          )}
        </div>

        <ChevronLeft
          className="hidden size-5 text-ink-3 transition-transform duration-200 group-hover:-translate-x-0.5 sm:block"
          aria-hidden
        />
      </Link>
    </li>
  );
}
