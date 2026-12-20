import { formatToman } from "@/lib/format";
import type { AuthBand } from "@/lib/labels";
import { AuthIcon } from "./auth-badge";

/**
 * Price for one authenticity class: a status-badge label (icon + name, the platform's status language) over
 * the per-piece price on a tint of that status. With no offer in the class it collapses to one quiet line.
 */
const BAND: Record<AuthBand, { tint: string; line: string; text: string; name: string; short: string }> = {
  orig: { tint: "bg-orig-tint", line: "border-orig-line", text: "text-orig", name: "اصل", short: "اصل" },
  copy: { tint: "bg-copy-tint", line: "border-copy-line", text: "text-copy", name: "کپی", short: "کپی" },
  unk: { tint: "bg-unk-tint", line: "border-unk-line", text: "text-unk", name: "اصالت نامشخص", short: "نامشخص" },
};

export function PriceField({
  band,
  price,
  size = "md",
  caption,
}: {
  band: AuthBand;
  price: number | null;
  size?: "md" | "lg";
  caption?: string;
}) {
  const b = BAND[band];
  if (price == null) {
    return (
      // A class with no offer is a quiet slot (no tint, no line) so the classes that do have a price stand out,
      // while the column stays in place and the word says it plainly.
      <div className="flex min-h-12 min-w-0 flex-col justify-center rounded-[var(--radius-control)] bg-ground px-2.5 py-1">
        <span className="flex items-center gap-1.5 text-xs font-bold text-ink-3">
          <AuthIcon band={band} className="size-3.5 !text-line-strong" />
          {size === "md" ? b.short : b.name}
        </span>
        <span className="text-sm leading-5 text-ink-3">ندارد</span>
      </div>
    );
  }
  if (size === "md") {
    // Stacked: the status badge over the price, so every tag has the same shape and nothing is cut off
    // whatever the number's length (three tags share a phone row). The unit is printed once by the caller.
    return (
      <div className={`flex min-h-12 min-w-0 flex-col justify-center rounded-[var(--radius-control)] border px-2.5 py-1 ${b.line} ${b.tint}`}>
        <span className={`flex min-w-0 items-center gap-1.5 text-xs font-bold ${b.text}`}>
          <AuthIcon band={band} />
          {b.short}
        </span>
        <span className="num text-[0.9375rem] font-bold leading-5 text-ink sm:text-base sm:leading-6">{formatToman(price)}</span>
        {caption && <span className="text-xs leading-5 text-ink-3">{caption}</span>}
      </div>
    );
  }
  // The card is half of a 24rem column, so a 7 or 8 digit price must shrink to fit instead of running past the
  // card edge: the number gets its own line (unit below it) and its size follows the card's inner width.
  const text = formatToman(price);
  const digits = (text.match(/[۰-۹0-9]/g) ?? []).length;
  const em = digits * 0.7 + (text.length - digits) * 0.35; // width of the number in em, measured on Yekan Bakh ExtraBold
  return (
    <div className={`@container min-w-0 rounded-[var(--radius-control)] border ${b.line} ${b.tint} px-3.5 py-2.5`}>
      <div className={`flex items-center gap-1.5 text-xs font-bold ${b.text}`}>
        <AuthIcon band={band} className="size-4" />
        {b.name}
      </div>
      <div className="mt-0.5">
        <div
          className="num whitespace-nowrap font-extrabold leading-9 text-ink"
          style={{ fontSize: `min(1.75rem, calc(96cqw /${em.toFixed(2)}))` }}
        >
          {text}
        </div>
        <div className="text-xs font-semibold leading-5 text-ink-3">تومان</div>
        {caption && <div className="text-xs leading-5 text-ink-3">{caption}</div>}
      </div>
    </div>
  );
}
