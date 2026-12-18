import type { Offer } from "@/lib/api";
import { formatDecimal, formatToman } from "@/lib/format";
import { SHOP_NAMES, authBand } from "@/lib/labels";

/**
 * Every in-stock offer as one tick on a shared price scale, coloured by authenticity. Flagged prices are
 * drawn hollow and outside the trusted range, so the "cheapest" a shop advertises can be seen for what it is.
 * Log scale: copy and original prices often differ by 5-20x.
 */
const COLOR = { orig: "var(--color-orig-mark)", copy: "var(--color-copy-mark)", unk: "var(--color-unk-mark)" } as const;

export function PriceSpread({ offers }: { offers: Offer[] }) {
  const points = offers.filter((o) => o.in_stock && o.unit_price_toman && o.unit_price_toman > 0);
  if (points.length < 3) return null;
  const prices = points.map((o) => o.unit_price_toman!);
  const lo = Math.min(...prices);
  const hi = Math.max(...prices);
  if (hi / lo < 1.05) return null;
  const trusted = points.filter((o) => !o.price_flag).map((o) => o.unit_price_toman!).sort((a, b) => a - b);
  const median = trusted.length ? trusted[Math.floor(trusted.length / 2)] : null;
  const x = (p: number) => 2 + (96 * Math.log(p / lo)) / Math.log(hi / lo); // percent, RTL handled by flipping
  const ratio = trusted.length ? trusted[trusted.length - 1] / trusted[0] : 1;

  return (
    <section aria-labelledby="spread-h" className="rounded-[var(--radius-label)] border border-line bg-label p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 id="spread-h" className="font-extrabold text-ink">
          بازهٔ قیمت هر عدد
        </h2>
        {ratio >= 1.5 && (
          <p className="text-sm text-ink-2">
            گران‌ترین قیمت معتبر{" "}
            <b className="num text-ink">{formatDecimal(ratio)}</b> برابر
            ارزان‌ترین است
          </p>
        )}
      </div>
      {/* The axis runs right-to-left like the page: cheapest on the right. */}
      <div className="relative mt-5 h-14" role="img" aria-label={`قیمت‌ها از ${formatToman(lo)} تا ${formatToman(hi)} تومان`}>
        <div className="absolute inset-x-0 top-7 h-px bg-line-strong" />
        {median != null && (
          <>
            <div className="absolute top-2 h-10 w-px bg-ink" style={{ right: `${x(median)}%` }} aria-hidden />
            <span className="absolute top-1.5 whitespace-nowrap text-[0.8125rem] font-bold text-ink" style={{ right: `calc(${x(median)}% + 6px)` }}>
              میانه
            </span>
          </>
        )}
        {points.map((o, i) => {
          const band = authBand(o.authenticity);
          const flagged = !!o.price_flag;
          return (
            <span
              key={`${o.url}-${o.seller}-${i}`}
              title={`${SHOP_NAMES[o.shop] ?? o.shop}${o.seller ? ` · ${o.seller}` : ""}: ${formatToman(o.unit_price_toman)} تومان`}
              className="absolute top-[22px] size-3 -translate-y-px rounded-full"
              style={{
                right: `calc(${x(o.unit_price_toman!)}% - 6px)`,
                background: flagged ? "var(--color-label)" : COLOR[band],
                border: `2px solid ${flagged ? "var(--color-flag)" : "var(--color-label)"}`,
                boxShadow: flagged ? "none" : "0 0 0 1px rgb(17 24 39 / 0.15)",
              }}
            />
          );
        })}
      </div>
      <div className="flex justify-between text-xs text-ink-3">
        <span>
          <span className="num font-semibold text-ink-2">{formatToman(lo)}</span> تومان
        </span>
        <span>
          <span className="num font-semibold text-ink-2">{formatToman(hi)}</span> تومان
        </span>
      </div>
      <ul className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-2">
        <Legend color={COLOR.orig} label="اصل" />
        <Legend color={COLOR.copy} label="کپی" />
        <Legend color={COLOR.unk} label="نامشخص" />
        <li className="flex items-center gap-1.5">
          <span className="size-2.5 rounded-full border-2 border-flag bg-white" aria-hidden />
          قیمت مشکوک
        </li>
      </ul>
    </section>
  );
}

function Legend({ color, label }: { color: string; label: string }) {
  return (
    <li className="flex items-center gap-1.5">
      <span className="size-2.5 rounded-full" style={{ background: color }} aria-hidden />
      {label}
    </li>
  );
}
