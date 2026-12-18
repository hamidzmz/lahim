import { formatToman } from "@/lib/format";
import type { AuthBand } from "@/lib/labels";

/**
 * Price for one authenticity class: a status-badge label (dot + name, the platform's status language) over
 * the per-piece price on a tint of that status. With no offer in the class it collapses to one quiet line.
 */
const BAND: Record<AuthBand, { tint: string; line: string; text: string; dot: string; name: string; short: string }> = {
  orig: { tint: "bg-orig-tint", line: "border-orig-line", text: "text-orig", dot: "bg-orig", name: "اصل", short: "اصل" },
  copy: { tint: "bg-copy-tint", line: "border-copy-line", text: "text-copy", dot: "bg-copy", name: "کپی", short: "کپی" },
  unk: { tint: "bg-unk-tint", line: "border-unk-line", text: "text-unk", dot: "bg-unk", name: "اصالت نامشخص", short: "نامشخص" },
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
          <span className="size-1.5 shrink-0 rounded-full bg-line-strong" aria-hidden />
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
          <span className={`size-1.5 shrink-0 rounded-full ${b.dot}`} aria-hidden />
          {b.short}
        </span>
        <span className="num text-[0.9375rem] font-bold leading-5 text-ink sm:text-base sm:leading-6">{formatToman(price)}</span>
        {caption && <span className="text-xs leading-5 text-ink-3">{caption}</span>}
      </div>
    );
  }
  return (
    <div className={`rounded-[var(--radius-control)] border ${b.line} ${b.tint} px-3.5 py-2.5`}>
      <div className={`flex items-center gap-1.5 text-xs font-bold ${b.text}`}>
        <span className={`size-1.5 rounded-full ${b.dot}`} aria-hidden />
        {b.name}
      </div>
      <div className="mt-0.5 leading-9">
        <span className="num text-[1.75rem] font-extrabold text-ink">
          {formatToman(price)}
          <span className="ms-1 text-xs font-semibold text-ink-3">تومان</span>
        </span>
        {caption && <div className="text-xs leading-5 text-ink-3">{caption}</div>}
      </div>
    </div>
  );
}
