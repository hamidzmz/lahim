import { formatToman } from "@/lib/format";
import type { AuthBand } from "@/lib/labels";

/**
 * A label field for one authenticity class: a coloured band naming the class (the world's signature,
 * like the colour-coded header on a reel label) over the per-piece price. With no offer in this class the
 * field collapses to one quiet line.
 */
const BAND: Record<AuthBand, { band: string; tint: string; border: string; text: string }> = {
  orig: { band: "bg-orig", tint: "bg-orig-tint", border: "border-orig", text: "اصل" },
  copy: { band: "bg-copy", tint: "bg-copy-tint", border: "border-copy", text: "کپی" },
  unk: { band: "bg-unk", tint: "bg-unk-tint", border: "border-unk", text: "اصالت نامشخص" },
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
      <div className="flex h-full items-center justify-between gap-2 rounded-[var(--radius-label)] border border-line bg-label px-2 py-1 text-xs">
        <span className="font-bold text-ink-3">{b.text}</span>
        <span className="text-ink-3">ندارد</span>
      </div>
    );
  }
  return (
    <div className={`overflow-hidden rounded-[var(--radius-label)] border ${b.border} ${b.tint}`}>
      <div className={`px-2 text-xs font-bold text-white ${b.band} ${size === "lg" ? "leading-6" : "leading-5"}`}>
        {b.text}
      </div>
      <div className={`px-2 ${size === "lg" ? "pb-1.5 pt-1" : "py-0.5 leading-7"}`}>
        <span className={`num font-extrabold text-ink ${size === "lg" ? "text-2xl" : "text-lg"}`}>
          {formatToman(price)}
          <span className="ms-1 text-xs font-semibold text-ink-3">تومان</span>
        </span>
        {caption && <div className="text-xs text-ink-3">{caption}</div>}
      </div>
    </div>
  );
}
