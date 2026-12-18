import { formatToman } from "@/lib/format";
import type { AuthBand } from "@/lib/labels";

/**
 * Price for one authenticity class: a status-badge label (dot + name, the platform's status language) over
 * the per-piece price on a tint of that status. With no offer in the class it collapses to one quiet line.
 */
const BAND: Record<AuthBand, { tint: string; line: string; text: string; dot: string; name: string }> = {
  orig: { tint: "bg-orig-tint", line: "border-orig-line", text: "text-orig", dot: "bg-orig", name: "اصل" },
  copy: { tint: "bg-copy-tint", line: "border-copy-line", text: "text-copy", dot: "bg-copy", name: "کپی" },
  unk: { tint: "bg-unk-tint", line: "border-unk-line", text: "text-unk", dot: "bg-unk", name: "اصالت نامشخص" },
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
      <div className="flex h-full min-h-12 items-center justify-between gap-2 rounded-[var(--radius-control)] border border-dashed border-line-strong bg-label px-2.5 text-xs">
        <span className="flex items-center gap-1.5 font-bold text-ink-3">
          <span className="size-1.5 rounded-full bg-line-strong" aria-hidden />
          {b.name}
        </span>
        <span className="text-ink-3">ندارد</span>
      </div>
    );
  }
  if (size === "md") {
    return (
      <div className={`flex min-h-12 items-center justify-between gap-2 rounded-[var(--radius-control)] border px-2.5 ${b.line} ${b.tint}`}>
        <span className={`flex shrink-0 items-center gap-1.5 text-xs font-bold ${b.text}`}>
          <span className={`size-1.5 rounded-full ${b.dot}`} aria-hidden />
          {b.name}
        </span>
        <span className="num text-end text-[1.0625rem] font-extrabold leading-7 text-ink">
          {formatToman(price)}
          <span className="ms-1 text-[0.6875rem] font-semibold text-ink-3">تومان</span>
        </span>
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
