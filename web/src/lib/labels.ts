/** Persian labels for API values. One place, so no English leaks into the UI. */

import type { Authenticity, Form } from "./api";

export const SHOP_NAMES: Record<string, string> = {
  ickala: "آی‌سی‌کالا",
  eca: "فروشگاه ECA",
  roboeq: "روبوایکیو",
  skytech: "اسکای‌تک",
  voltatech: "ولتاتک",
  electrohertz: "الکتروهرتز",
  giga: "گیگا الکترونیک",
};

export const FORM_NAMES: Record<Form, string> = {
  chip: "قطعه",
  module: "ماژول",
  board: "برد",
  passive: "پسیو",
  accessory: "لوازم جانبی",
  unknown: "سایر",
};

export const AUTH_NAMES: Record<Authenticity, string> = {
  original: "اصل",
  genuine: "اصل (ساخت سازنده)",
  copy: "کپی",
  unknown: "نامشخص",
  refurbished: "استوک",
};

export type AuthBand = "orig" | "copy" | "unk";

export function authBand(a: Authenticity): AuthBand {
  if (a === "original" || a === "genuine") return "orig";
  if (a === "copy") return "copy";
  return "unk";
}

/** Short name of each authenticity class, as printed on status badges and price tags. */
export const BAND_NAMES: Record<AuthBand, string> = { orig: "اصل", copy: "کپی", unk: "نامشخص" };

/**
 * The single price a compact card or suggestion shows: the cheapest trusted original, else the cheapest of
 * unknown authenticity, else the cheapest copy, always named with its own class (L2: never the blended
 * `from_any`, which can be a copy price).
 */
export function headlinePrice(p: {
  from_original: number | null;
  from_copy: number | null;
  from_unknown: number | null;
}): { band: AuthBand; price: number } | null {
  if (p.from_original != null) return { band: "orig", price: p.from_original };
  if (p.from_unknown != null) return { band: "unk", price: p.from_unknown };
  if (p.from_copy != null) return { band: "copy", price: p.from_copy };
  return null;
}

/** Package names stay as engineers write them; only "unknown" is translated. */
export function packageName(pkg: string): string {
  return pkg || "پکیج نامشخص";
}

/** Display name of a part: model for boards/modules, family + package for chips. */
export function partTitle(name: string, form: Form): string {
  if (form === "chip") return name.split(" · ")[0];
  return name;
}

const MODULE_KIND_FA: [RegExp, string][] = [
  [/(\d+)-channel relay/i, "رلهٔ $1 کاناله"],
  [/buck converter/i, "کاهندهٔ ولتاژ"],
  [/boost converter/i, "افزایندهٔ ولتاژ"],
  [/charger/i, "شارژر"],
  [/relay/i, "رله"],
  [/driver/i, "درایور"],
  [/display/i, "نمایشگر"],
  [/sensor/i, "سنسور"],
];

const PASSIVE_FA: [RegExp, string][] = [
  [/^resistor/i, "مقاومت"],
  [/^capacitor/i, "خازن"],
  [/^crystal/i, "کریستال"],
];

/**
 * Split a canonical part name into the Latin code (shown in the black part-number block) and a Persian
 * description, so no English UI words leak: "TP4056 charger" -> {code: "TP4056", text: "ماژول شارژر"}.
 */
export function describePart(name: string, form: Form): { code: string; text: string } {
  const base = name.split(" · ")[0];
  if (form === "chip") return { code: base, text: "" };
  if (form === "board") {
    const pins = base.match(/(\d+)-pin/);
    const unknownPins = /pin count unknown/i.test(base);
    const model = base
      .replace(/\s*\(pin count unknown\)/i, "")
      .replace(/\s*dev board/i, "")
      .replace(/\s*\d+-pin/i, "")
      .trim();
    const extra = pins ? `${toFa(pins[1])} پایه` : unknownPins ? "تعداد پایه نامشخص" : "";
    return { code: model, text: ["برد توسعه", extra].filter(Boolean).join("، ") };
  }
  if (form === "module") {
    const unspecified = /unspecified chip/i.test(base);
    const kind = MODULE_KIND_FA.find(([re]) => re.test(base));
    const kindFa = kind ? base.match(kind[0])![0].replace(kind[0], kind[1]) : "";
    const code = unspecified
      ? ""
      : base.replace(/\s*(\d+-channel relay|buck converter|boost converter|charger|relay|driver|display|sensor|module).*$/i, "").trim();
    return { code, text: ["ماژول", kindFa].filter(Boolean).join(" ") };
  }
  if (form === "passive") {
    let text = base;
    for (const [re, fa] of PASSIVE_FA) text = text.replace(re, fa);
    text = text
      .replace(/\belectrolytic\b/i, "الکترولیت")
      .replace(/\bceramic\b/i, "سرامیکی")
      .replace(/\btantalum\b/i, "تانتالیوم")
      .replace(/\bTHT\b/i, "پایه‌دار")
      .replace(/\baxial\b/i, "پایه‌دار")
      .replace(/(\d+\/\d+|\d+(?:\.\d+)?)w\b/i, "$1 وات");
    return { code: "", text: faDigitsOutsideCodes(text) };
  }
  return { code: "", text: faDigitsOutsideCodes(base) };
}

/** Persian digits in Persian text, but Latin part-number tokens (NE555, 1N4007, 10kΩ) stay as written. */
function faDigitsOutsideCodes(s: string): string {
  return s
    .split(/(\s+)/)
    .map((tok) => (/[A-Za-zΩ]/.test(tok) ? tok : toFa(tok)))
    .join("");
}

function toFa(s: string): string {
  return s.replace(/\d/g, (d) => "۰۱۲۳۴۵۶۷۸۹"[Number(d)]);
}

export const PRICE_FLAG_TEXT: Record<string, string> = {
  too_low: "قیمت به‌طور غیرعادی پایین است؛ احتمالاً قیمت نمایشی است یا مربوط به کالای دیگری",
  too_high: "قیمت از بقیهٔ فروشگاه‌ها خیلی بالاتر است",
};

// ------------------------------------------------------------------------------------------------ BOM file import
export const ROLE_LABELS: Record<string, string> = {
  mpn: "شمارهٔ قطعه",
  qty: "تعداد",
  value: "مقدار (مثل 10k)",
  package: "پکیج",
  description: "توضیحات",
  manufacturer: "سازنده",
  designators: "شمارهٔ مرجع",
  supplier: "کد فروشنده",
  row: "شمارهٔ ردیف",
  dnp: "نصب نشود",
  note: "یادداشت",
  price: "قیمت",
  url: "لینک",
  ignore: "نادیده بگیر",
};

export const FLAG_LABELS: Record<string, string> = {
  qty_missing: "تعداد نوشته نشده؛ ۱ در نظر گرفته شد",
  qty_invalid: "تعداد معتبر نیست",
  qty_fractional: "تعداد اعشاری بود؛ به بالا گرد شد",
  qty_ambiguous_separator: "جداکنندهٔ عدد مبهم بود؛ جداکنندهٔ هزارگان در نظر گرفته شد",
  qty_from_designators: "تعداد از شمارهٔ مرجع‌ها شمرده شد",
  qty_designator_mismatch: "تعداد با شمارهٔ مرجع‌ها جور نیست",
  qty_formula_not_calculated: "مقدار فرمول هنوز محاسبه نشده",
  qty_large: "تعداد خیلی زیاد است",
  cell_error: "سلول خطا دارد",
  cell_truncated: "متن سلول بلند بود و کوتاه شد",
  multi_part_cell: "چند قطعه در یک سلول است؛ جدایشان کنید",
  optional: "اختیاری",
  part_date_cell: "اکسل شمارهٔ قطعه را به تاریخ تبدیل کرده است",
  part_numeric_cell: "اکسل شمارهٔ قطعه را به عدد تبدیل کرده است",
  supplier_code_only: "فقط کد فروشنده آمده، نه شمارهٔ قطعهٔ سازنده",
  designator_duplicate: "شمارهٔ مرجع تکراری",
  designator_mixed_prefixes: "پیشوند شمارهٔ مرجع‌ها یکی نیست",
  digits_normalized: "ارقام فارسی به انگلیسی تبدیل شد",
  merged_rows: "چند ردیف یکسان با هم جمع شد",
  dnp: "نصب نشود",
};

export const SKIP_LABELS: Record<string, string> = {
  blank: "ردیف خالی",
  subtotal: "ردیف جمع",
  hidden: "ردیف مخفی",
  dnp: "نصب‌نشده",
  group_label: "عنوان گروه",
  other: "ردیف نامرتبط",
  zero_qty: "تعداد صفر",
};

export const IMPORT_WARNING_LABELS: Record<string, string> = {
  macro_ignored: "فایل ماکرو داشت که اجرا نشد.",
  external_links_ignored: "فایل به فایل دیگری لینک داشت که باز نشد.",
  hidden_sheets: "شیت‌های مخفی خوانده نشدند.",
  sheets_truncated: "فقط ۲۰ شیت اول نمایش داده شد.",
  hidden_rows_skipped: "ردیف‌های مخفی خوانده نشدند.",
  hidden_rows_unchecked: "در فایل xls و ods ردیف‌های مخفی تشخیص داده نمی‌شوند. اگر ردیفی را مخفی کرده‌اید، فایل را به xlsx ذخیره کنید.",
  dnp_skipped: "ردیف‌های «نصب نشود» خوانده نشدند.",
  formula_not_calculated: "بعضی فرمول‌های فایل محاسبه نشده بودند. فایل را در اکسل باز کنید و دوباره ذخیره کنید.",
  no_identifying_column: "ستونی برای شمارهٔ قطعه پیدا نشد. نقش ستون‌ها را خودتان انتخاب کنید.",
};
