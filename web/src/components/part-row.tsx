import Link from "next/link";
import { ChevronLeft, TriangleAlert } from "lucide-react";

import { partHref, type SearchHit } from "@/lib/api";
import { formatToman, toFaDigits } from "@/lib/format";
import { PartImage } from "./part-image";
import { PartName } from "./part-name";
import { PriceField } from "./price-field";

/**
 * One part as a reel label: product photo, identity line (part number block, package, shops in stock),
 * then original and copy prices on one shared scale.
 */
export function PartRow({ hit }: { hit: SearchHit }) {
  const known = [hit.from_original, hit.from_copy].filter((p): p is number => p != null);
  const hasKnown = known.length > 0;
  // An offer of unknown authenticity that undercuts both is still the real cheapest: say so, don't hide it.
  const unknownCheaper = hasKnown && hit.from_unknown != null && hit.from_unknown < Math.min(...known);
  const nothingInStock = !hasKnown && hit.from_unknown == null;

  return (
    <li>
      <Link
        href={partHref(hit.part_key)}
        className="group grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-2 rounded-[var(--radius-label)] border border-line bg-label p-2.5 transition-[box-shadow,transform,border-color] duration-200 ease-[var(--ease-out-expo)] hover:-translate-y-px hover:border-line-strong hover:shadow-label sm:grid-cols-[auto_minmax(0,1fr)_minmax(0,22rem)_auto] sm:items-center sm:gap-x-4 sm:p-3"
      >
        <div className="row-span-2 sm:row-span-1">
          <PartImage src={hit.image_url} fallback={hit.package} size="md" />
        </div>

        <div className="flex min-w-0 flex-wrap items-center gap-x-2.5 gap-y-1">
          <PartName name={hit.name} form={hit.form} />
          {hit.form === "chip" && hit.package && (
            <span className="ltr rounded-[4px] border border-line-strong px-1.5 text-xs font-bold leading-6 text-ink-2">
              {hit.package}
            </span>
          )}
          <span className={`basis-full whitespace-nowrap text-sm ${hit.in_stock_shops ? "text-ink-2" : "text-ink-3"}`}>
            {hit.in_stock_shops ? (
              <>
                موجود در <b className="num font-bold text-ink">{toFaDigits(hit.in_stock_shops)}</b> فروشگاه
              </>
            ) : (
              "ناموجود"
            )}
            {hit.flagged_offers > 0 && (
              <span className="ms-2.5 inline-flex items-center gap-1 text-flag">
                <TriangleAlert className="size-3.5" aria-hidden />
                {toFaDigits(hit.flagged_offers)} قیمت مشکوک
              </span>
            )}
          </span>
        </div>

        <div className="col-start-2 sm:col-start-auto">
          {nothingInStock ? (
            <p className="text-sm text-ink-3">الان هیچ فروشگاهی موجود ندارد.</p>
          ) : (
            <>
              <div className={`grid gap-2 ${hasKnown ? "grid-cols-2" : "grid-cols-1"}`}>
                {hasKnown ? (
                  <>
                    <PriceField band="orig" price={hit.from_original} />
                    <PriceField band="copy" price={hit.from_copy} />
                  </>
                ) : (
                  <PriceField band="unk" price={hit.from_unknown} />
                )}
              </div>
              {unknownCheaper && (
                <p className="mt-1 text-xs text-ink-2">
                  اصالت نامشخص از <span className="num font-bold text-ink">{formatToman(hit.from_unknown)}</span> تومان
                </p>
              )}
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
