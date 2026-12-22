import Link from "next/link";

import { partHref, type PartSummary } from "@/lib/api";
import { formatToman, toFaDigits } from "@/lib/format";
import { BAND_NAMES, describePart, headlinePrice } from "@/lib/labels";
import { PartImage } from "./part-image";
import { PartNumber } from "./part-number";

/** Compact tile for popular / related parts: photo, identity, lowest trusted price. */
export function PartCard({ part }: { part: PartSummary }) {
  const { code, text } = describePart(part.name, part.form);
  const head = headlinePrice(part);
  return (
    <Link
      href={partHref(part.part_key)}
      className="group flex h-full flex-col gap-2 rounded-[var(--radius-label)] border border-line bg-label p-3 transition-[border-color,box-shadow,transform] duration-200 ease-[var(--ease-out-expo)] hover:-translate-y-px hover:border-brand-line hover:shadow-label"
    >
      <div className="flex justify-center">
        <PartImage src={part.image_url} fallback={part.package} size="md" />
      </div>
      <div className="flex min-h-12 flex-wrap items-center gap-1.5">
        {code && <PartNumber size="sm">{code}</PartNumber>}
        {text && <span className="text-sm font-bold text-ink">{text}</span>}
        {part.form === "chip" && part.package && (
          <span className="ltr rounded border border-line px-1 text-xs text-ink-3">{part.package}</span>
        )}
      </div>
      <div className="mt-auto flex flex-wrap items-end justify-between gap-x-2 gap-y-1 border-t border-line pt-2">
        <span className="shrink-0 whitespace-nowrap text-xs text-ink-3">{toFaDigits(part.in_stock_shops)} فروشگاه</span>
        {head ? (
          <span className="flex flex-col items-end text-xs leading-5 text-ink-3">
            <span className="whitespace-nowrap">{BAND_NAMES[head.band]} از</span>
            <span className="num whitespace-nowrap text-sm font-extrabold text-ink">{formatToman(head.price)}</span>
          </span>
        ) : (
          <span className="text-xs text-ink-3">ناموجود</span>
        )}
      </div>
    </Link>
  );
}
