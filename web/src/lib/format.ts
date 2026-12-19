/** Display formatting for fa-IR: Persian digits for figures, Latin kept for part numbers and codes. */

const FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹";

export function toFaDigits(value: string | number): string {
  return String(value).replace(/\d/g, (d) => FA_DIGITS[Number(d)]);
}

export function toAsciiDigits(value: string): string {
  return value
    .replace(/[۰-۹]/g, (d) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(d)))
    .replace(/[٠-٩]/g, (d) => String("٠١٢٣٤٥٦٧٨٩".indexOf(d)));
}

const numberFormat = new Intl.NumberFormat("fa-IR", { maximumFractionDigits: 0 });

export function formatNumber(value: number): string {
  return numberFormat.format(value);
}

const percentFormat = new Intl.NumberFormat("fa-IR", { style: "percent", maximumFractionDigits: 0 });

const percentFormat1 = new Intl.NumberFormat("fa-IR", { style: "percent", maximumFractionDigits: 1 });
const ratioFormat = new Intl.NumberFormat("fa-IR", { maximumFractionDigits: 1 });

/** "۴۲٪" from a 0-1 ratio; pass 1 for one decimal ("۴٫۲٪"). */
export function formatPercent(ratio: number, digits: 0 | 1 = 0): string {
  return (digits === 1 ? percentFormat1 : percentFormat).format(ratio);
}

/** "۲٫۵": a plain figure with at most one decimal. */
export function formatDecimal(value: number): string {
  return ratioFormat.format(value);
}

/** "۳×": a ratio shown as a multiple, rounded to a whole number. */
export function formatTimes(ratio: number): string {
  return `${toFaDigits(Math.round(ratio))}×`;
}

/** "۶۳۸٬۷۷۰" (toman). The unit is printed once by the caller, not after every figure. */
export function formatToman(value: number | null | undefined): string {
  return value == null ? "—" : numberFormat.format(Math.round(value));
}

/** Compact amounts for totals: ۳٫۲ میلیون. */
export function formatTomanShort(value: number): string {
  if (value >= 1_000_000) {
    const millions = value / 1_000_000;
    return `${new Intl.NumberFormat("fa-IR", { maximumFractionDigits: millions >= 10 ? 0 : 1 }).format(millions)} میلیون`;
  }
  return formatToman(value);
}

/** Chart axis tick: ۵۰ هزار, ۲ میلیون; under a thousand the plain figure. */
export function formatTickToman(value: number): string {
  if (value >= 1_000_000) return `${formatDecimal(value / 1_000_000)} میلیون`;
  if (value >= 1_000) return `${formatNumber(Math.round(value / 1_000))} هزار`;
  return formatToman(value);
}

const relative = new Intl.RelativeTimeFormat("fa-IR", { numeric: "auto" });

export function formatAgo(iso: string | null | undefined, now: Date = new Date()): string {
  if (!iso) return "نامشخص";
  const seconds = (new Date(iso).getTime() - now.getTime()) / 1000;
  const abs = Math.abs(seconds);
  if (abs < 3600) return relative.format(Math.round(seconds / 60), "minute");
  if (abs < 86400) return relative.format(Math.round(seconds / 3600), "hour");
  return relative.format(Math.round(seconds / 86400), "day");
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "نامشخص";
  return new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
    timeZone: "Asia/Tehran",
    year: "numeric",
    month: "long",
    day: "numeric",
  }).format(new Date(iso));
}
