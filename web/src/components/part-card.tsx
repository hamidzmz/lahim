import Link from "next/link";

import { partHref, type PartSummary } from "@/lib/api";
import { formatToman, toFaDigits } from "@/lib/format";
import { describePart } from "@/lib/labels";
import { PartImage } from "./part-image";
import { PartNumber } from "./part-number";

/** Compact tile for popular / related parts: photo, identity, lowest trusted price. */
export function PartCard({ part }: { part: PartSummary }) {
  const { code, text } = describePart(part.name, part.form);
  const price = part.from_original ?? part.from_any;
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
      <div className="mt-auto flex items-end justify-between gap-2 border-t border-line pt-2">
        <span className="text-xs text-ink-3">{toFaDigits(part.in_stock_shops)} فروشگاه</span>
        {price != null ? (
          <span className="text-end text-xs text-ink-3">
            {part.from_original != null ? "اصل از" : "نامشخص از"}{" "}
            <span className="num text-sm font-extrabold text-ink">{formatToman(price)}</span>
          </span>
        ) : (
          <span className="text-xs text-ink-3">ناموجود</span>
        )}
      </div>
    </Link>
  );
}
