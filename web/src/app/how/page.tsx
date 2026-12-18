import type { Metadata } from "next";

import { LatinText } from "@/components/latin-text";
import { PartNumber } from "@/components/part-number";
import { SiteHeader } from "@/components/site-header";
import { getEvidence } from "@/lib/api";
import { formatPercent, toFaDigits } from "@/lib/format";

export const metadata: Metadata = { title: "روش گروه‌بندی قطعات" };

const pct = (x: number) => formatPercent(x, 1);

const RULES: { same: [string, string]; verdict: "same" | "split"; why: string }[] = [
  { same: ["L7805CV", "LM7805"], verdict: "same", why: "پیشوند و پسوند سازنده؛ همان رگولاتور TO-220" },
  { same: ["NE555P", "NE555N"], verdict: "same", why: "دو سازنده، همان تایمر DIP-8" },
  { same: ["ATMEGA328P-PU", "ATMEGA328P-AU"], verdict: "split", why: "پکیج فرق دارد: DIP-28 جای TQFP-32 روی برد نمی‌نشیند" },
  { same: ["ATMEGA328P", "ATMEGA328PB"], verdict: "split", why: "سیلیکون متفاوت، نه پسوند" },
  { same: ["ESP32 30-pin", "ESP32 38-pin"], verdict: "split", why: "پایه‌ها و سیم‌بندی متفاوت" },
  { same: ["LM2596", "LM2596HV"], verdict: "split", why: "ولتاژ ورودی ۴۰ در برابر ۶۰ ولت" },
];

export default async function HowPage() {
  const e = await getEvidence().catch(() => null);
  return (
    <>
      <SiteHeader />
      <main id="main" className="mx-auto max-w-5xl px-4 pb-6 pt-6">
        <h1 className="text-2xl font-black text-ink">لحیم چطور قطعه‌ها را گروه‌بندی می‌کند</h1>
        <p className="mt-2 max-w-[70ch] leading-8 text-ink-2">
          هر پیشنهاد فروشگاه به یک «قطعهٔ واقعی» نسبت داده می‌شود: چیزی که یک تعمیرکار بدون بررسی دوبارهٔ مدار جایگزین
          می‌کند. شمارهٔ قطعه و پکیج هویت قطعه‌اند؛ اصل یا کپی بودن و تعداد بسته ویژگی پیشنهادند، نه قطعهٔ جدا.
        </p>

        <section aria-labelledby="rules-h" className="mt-8">
          <h2 id="rules-h" className="text-lg font-extrabold text-ink">قاعده‌ها، با مثال</h2>
          <ul className="mt-3 divide-y divide-line overflow-hidden rounded-[var(--radius-label)] border border-line bg-label">
            {RULES.map((r) => (
              <li key={r.same.join()} className="flex flex-wrap items-center gap-3 px-4 py-3">
                <PartNumber size="sm">{r.same[0]}</PartNumber>
                <span className={`rounded-[4px] px-2 text-xs font-bold leading-6 ${r.verdict === "same" ? "border border-brand text-ink" : "bg-brand text-white"}`}>
                  {r.verdict === "same" ? "یک قطعه" : "دو قطعه"}
                </span>
                <PartNumber size="sm">{r.same[1]}</PartNumber>
                <span className="text-sm text-ink-2">
                  <LatinText>{r.why}</LatinText>
                </span>
              </li>
            ))}
          </ul>
        </section>

        {e && (
          <section aria-labelledby="eval-h" className="mt-10">
            <h2 id="eval-h" className="text-lg font-extrabold text-ink">مقایسه با ترب، روی داده‌های خود ترب</h2>
            <p className="mt-1 max-w-[70ch] text-sm leading-7 text-ink-2">
              {toFaDigits(e.groups)} گروه محصول ترب و {toFaDigits(e.torob.labelled)} پیشنهاد قابل‌تشخیص داخل آن‌ها با همین
              قاعده‌ها برچسب خوردند؛ گروه‌بندی ترب و گروه‌بندی لحیم روی همان عنوان‌ها سنجیده شد.
            </p>
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              <Compare label="ادغام اشتباه (قطعهٔ دیگر در یک محصول)" torob={pct(e.torob.lenient_rate)} ours={pct(e.ours.lenient_rate)} />
              <Compare label="سخت‌گیرانه (برد CC/CV جدا حساب شود)" torob={pct(e.torob.rate)} ours={pct(e.ours.rate)} />
              <div className="rounded-[var(--radius-label)] border border-line bg-label p-4">
                <div className="text-xs font-semibold text-ink-3">کارت تکراری در نتایج جست‌وجوی ترب</div>
                <div className="num mt-2 text-3xl font-black text-ink">
                  {pct(e.splits.duplicate_cards_same_pack / e.splits.cards)}
                </div>
                <div className="mt-1 text-xs leading-5 text-ink-2">
                  {toFaDigits(e.splits.duplicate_cards_same_pack)} از {toFaDigits(e.splits.cards)} کارت، همان قطعه با همان
                  تعداد بسته
                </div>
              </div>
            </div>
            <p className="mt-3 text-xs leading-6 text-ink-3">
              نمونه کوچک است و همین اندازه گزارش می‌شود؛ برچسب‌ها پیش از تنظیم قاعده‌ها ثابت شدند و بخشی از داده‌های خود
              لحیم کنار گذاشته شد تا قاعده‌ها روی آن تنظیم نشوند.
            </p>
          </section>
        )}
      </main>
    </>
  );
}

function Compare({ label, torob, ours }: { label: string; torob: string; ours: string }) {
  return (
    <div className="rounded-[var(--radius-label)] border border-line bg-label p-4">
      <div className="text-xs font-semibold text-ink-3">{label}</div>
      <div className="mt-2 flex items-end gap-4">
        <div>
          <div className="num text-3xl font-black text-ink">{ours}</div>
          <div className="text-xs font-bold text-ink">لحیم</div>
        </div>
        <div>
          <div className="num text-xl font-bold text-ink-3">{torob}</div>
          <div className="text-xs text-ink-3">ترب</div>
        </div>
      </div>
    </div>
  );
}
