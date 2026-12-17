import { formatToman } from "@/lib/format";
import type { AuthBand } from "@/lib/labels";

/**
 * A label field for one authenticity class: a coloured band naming the class (the world's signature,
 * like the colour-coded header on a reel label) over the per-piece price.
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
  const empty = price == null;
  return (
    <div
      className={`overflow-hidden rounded-[var(--radius-label)] border ${empty ? "border-line bg-label" : `${b.border} ${b.tint}`}`}
    >
      <div
        className={`px-2 text-xs font-bold ${size === "lg" ? "leading-6" : "leading-5"} ${empty ? "bg-ground text-ink-3" : `${b.band} text-white`}`}
      >
        {b.text}
      </div>
      <div className={`px-2 ${size === "lg" ? "pb-1.5 pt-1" : "pb-0.5 pt-0.5"}`}>
        {empty ? (
          <span className="text-sm text-ink-3">موجود نیست</span>
        ) : (
          <span className={`num font-extrabold text-ink ${size === "lg" ? "text-2xl" : "text-lg"}`}>
            {formatToman(price)}
            <span className="ms-1 text-xs font-semibold text-ink-3">تومان</span>
          </span>
        )}
        {caption && !empty && <div className="text-xs text-ink-3">{caption}</div>}
      </div>
    </div>
  );
}
