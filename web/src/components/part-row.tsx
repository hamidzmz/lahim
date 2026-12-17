import Link from "next/link";
import { ChevronLeft, TriangleAlert } from "lucide-react";

import { partHref, type SearchHit } from "@/lib/api";
import { formatNumber, toFaDigits } from "@/lib/format";
import { PartName } from "./part-name";
import { PriceField } from "./price-field";

/**
 * One part as a reel label. Line 1: identity (part number block, package, shops in stock).
 * Line 2 (phone) / end column (wider): original and copy prices on one shared scale.
 */
export function PartRow({ hit }: { hit: SearchHit }) {
  // Unknown authenticity is shown only when the part has no original/copy price to show.
  const showUnknown = hit.from_original == null && hit.from_copy == null;

  return (
    <li>
      <Link
        href={partHref(hit.part_key)}
        className="group grid gap-2 rounded-[var(--radius-label)] bg-label p-2.5 shadow-label ring-1 ring-line transition-[box-shadow,transform] duration-200 ease-[var(--ease-out-expo)] hover:-translate-y-px hover:shadow-[0_2px_4px_rgb(17_24_39/0.08),0_10px_24px_-10px_rgb(17_24_39/0.25)] sm:grid-cols-[minmax(0,1fr)_minmax(0,22rem)_auto] sm:items-center sm:gap-4 sm:p-4"
      >
        <div className="flex min-w-0 flex-wrap items-center gap-x-3 gap-y-1">
          <PartName name={hit.name} form={hit.form} />
          {hit.form === "chip" && hit.package && (
            <span className="ltr rounded-[4px] border border-line-strong px-1.5 text-xs font-bold leading-6 text-ink-2">
              {hit.package}
            </span>
          )}
          <span className={`ms-auto text-sm sm:ms-0 sm:basis-full ${hit.in_stock_shops ? "text-ink-2" : "text-ink-3"}`}>
            {hit.in_stock_shops ? (
              <>
                موجود در <b className="num font-bold text-ink">{toFaDigits(hit.in_stock_shops)}</b> فروشگاه
              </>
            ) : (
              "ناموجود"
            )}
            {hit.flagged_offers > 0 && (
              <span className="ms-3 hidden items-center gap-1 text-flag sm:inline-flex">
                <TriangleAlert className="size-3.5" aria-hidden />
                {formatNumber(hit.flagged_offers)} قیمت مشکوک کنار گذاشته شد
              </span>
            )}
          </span>
        </div>

        <div className={`grid gap-2 ${showUnknown ? "grid-cols-1" : "grid-cols-2"}`}>
          {showUnknown ? (
            <PriceField band="unk" price={hit.from_unknown} />
          ) : (
            <>
              <PriceField band="orig" price={hit.from_original} />
              <PriceField band="copy" price={hit.from_copy} />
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
