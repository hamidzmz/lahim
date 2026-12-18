/**
 * One Persian message per stable API error `code` (law L1). The API's English `message` is for logs and is never shown.
 * Unknown or missing codes fall back to a generic message and are reported to the console for developers.
 */
export const GENERIC_ERROR = "خطایی رخ داد. دوباره تلاش کنید.";

export const ERROR_MESSAGES: Record<string, string> = {
  bom_empty: "لیست خالی است. حداقل یک قطعه وارد کنید.",
  bom_too_many_lines: "هر بار حداکثر ۳۰۰ ردیف محاسبه می‌شود. لیست را کوتاه‌تر کنید یا در چند بخش وارد کنید.",
  bom_text_too_long: "متن لیست طولانی است (حداکثر ۲۰٬۰۰۰ کاراکتر).",
  invalid_request: "اطلاعات واردشده درست نیست. لطفاً دوباره بررسی کنید.",
  import_empty_file: "فایل خالی است.",
  import_file_too_large: "فایل بزرگ‌تر از ۵ مگابایت است.",
  import_unsupported_type: "این نوع فایل پشتیبانی نمی‌شود. فایل را با فرمت xlsx یا csv ذخیره کنید.",
  import_corrupt: "فایل خراب است یا کامل بارگذاری نشده. آن را دوباره ذخیره و بارگذاری کنید.",
  import_encrypted: "فایل رمزدار است. رمز را بردارید و دوباره بارگذاری کنید.",
  import_unsafe: "این فایل ایمن نیست و خوانده نشد.",
  import_no_sheets: "شیت قابل‌خواندنی در فایل پیدا نشد.",
  import_no_rows: "ردیفی در فایل پیدا نشد.",
  import_too_many_lines: "فایل بیش از ۳۰۰ ردیف قطعه دارد. آن را به چند فایل کوچک‌تر تقسیم کنید.",
  import_too_many_rows: "فایل خیلی بزرگ است (حداکثر ۵٬۰۰۰ ردیف و ۶۰ ستون).",
  import_no_identifying_column: "ستون شمارهٔ قطعه پیدا نشد. آن را از فهرست انتخاب کنید.",
  import_timeout: "خواندن فایل خیلی طول کشید. یک فایل کوچک‌تر را امتحان کنید.",
  import_unavailable: "خواندن فایل فعلاً ممکن نیست. کمی بعد دوباره امتحان کنید.",
};

export function messageForCode(code: string | null | undefined, fallback: string = GENERIC_ERROR): string {
  if (code && ERROR_MESSAGES[code]) return ERROR_MESSAGES[code];
  if (code) console.warn("unmapped API error code:", code);
  return fallback;
}

/** Message for anything thrown by the API client: an ApiError with a code, or a network failure. */
export function messageForError(error: unknown, fallback: string = GENERIC_ERROR): string {
  const code = typeof error === "object" && error !== null && "code" in error ? (error as { code?: string | null }).code : null;
  return messageForCode(code, fallback);
}
