import Link from "next/link";
import { ListChecks } from "lucide-react";

import { PartRow } from "@/components/part-row";
import { SearchForm, SiteHeader } from "@/components/site-header";
import { getStats, searchParts, type SearchHit } from "@/lib/api";
import { formatDate, formatNumber, toFaDigits } from "@/lib/format";

const EXAMPLES = ["IRF3205", "LM2596", "NE555", "ATMEGA328P-PU", "1N4007", "مقاومت ۱۰ کیلو"];

async function sample(): Promise<SearchHit | undefined> {
  try {
    return (await searchParts({ q: "ATMEGA328P-PU" })).results[0];
  } catch {
    return undefined;
  }
}

export default async function Home() {
  const [stats, hit] = await Promise.all([getStats().catch(() => null), sample()]);

  return (
    <>
      <SiteHeader compact />
      <main id="main">
        <section className="bg-shell pb-10 pt-8 text-shell-ink sm:pb-14 sm:pt-14">
          <div className="mx-auto max-w-3xl px-4">
            <h1 className="text-[clamp(1.75rem,5.2vw,2.9rem)] font-black leading-[1.35] tracking-tight">
              قیمت واقعی هر قطعهٔ الکترونیکی،
              <br className="hidden sm:block" /> اصل و کپی جدا، به‌ازای یک عدد
            </h1>
            <p className="mt-3 max-w-[58ch] text-base text-shell-muted">
              شمارهٔ قطعه را از روی برد بخوانید و بنویسید. قیمت همهٔ فروشگاه‌ها برای همان شماره و همان پکیج کنار هم
              می‌آید؛ قیمت‌های نمایشی و مشکوک کنار گذاشته می‌شوند.
            </p>
            <div className="mt-6">
              <SearchForm size="lg" />
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
              <span className="text-shell-muted">نمونه:</span>
              {EXAMPLES.map((q) => (
                <Link
                  key={q}
                  href={`/search?q=${encodeURIComponent(q)}`}
                  className="flex min-h-9 items-center rounded-full border border-white/25 px-3 font-semibold text-shell-ink transition-colors duration-150 hover:border-white hover:bg-white/10"
                >
                  <span className={/[A-Za-z]/.test(q) ? "ltr" : ""}>{q}</span>
                </Link>
              ))}
            </div>
          </div>
        </section>

        <div className="mx-auto max-w-3xl px-4">
          {hit && (
            <section aria-labelledby="sample-h" className="-mt-5 sm:-mt-7">
              <h2 id="sample-h" className="sr-only">
                نمونهٔ یک نتیجه
              </h2>
              <ol>
                <PartRow hit={hit} />
              </ol>
              <p className="mt-2 text-xs leading-6 text-ink-3">
                یک نتیجهٔ واقعی: هر ردیف یک قطعه با یک پکیج است. نسخهٔ <span className="ltr">TQFP</span> همین میکروکنترلر
                ردیف جداست، چون روی برد جای آن را نمی‌گیرد.
              </p>
            </section>
          )}

          <section aria-labelledby="bom-h" className="mt-10 grid gap-4 rounded-[var(--radius-label)] border border-line bg-label p-5 sm:grid-cols-[1fr_auto] sm:items-center">
            <div>
              <h2 id="bom-h" className="text-lg font-extrabold text-ink">
                لیست قطعات یک پروژه یا تعمیر را دارید؟
              </h2>
              <p className="mt-1 text-sm text-ink-2">
                لیست را بچسبانید؛ ارزان‌ترین سفارش کامل را با حساب هزینهٔ ارسال، حداقل سفارش و تخفیف تعدادی می‌سازیم.
              </p>
            </div>
            <Link
              href="/bom"
              className="flex min-h-12 items-center justify-center gap-2 rounded-[var(--radius-control)] bg-ink px-5 font-bold text-white transition-colors duration-150 hover:bg-shell-2"
            >
              <ListChecks className="size-5" aria-hidden />
              ساختن سفارش
            </Link>
          </section>

          {stats && (
            <p className="mb-14 mt-6 text-sm leading-7 text-ink-3">
              پوشش فعلی: <span className="num font-semibold text-ink-2">{formatNumber(stats.offers)}</span> پیشنهاد از{" "}
              <span className="num font-semibold text-ink-2">{toFaDigits(stats.shops)}</span> فروشگاه، گروه‌بندی‌شده در{" "}
              <span className="num font-semibold text-ink-2">{formatNumber(stats.parts)}</span> قطعه. آخرین بررسی قیمت‌ها:{" "}
              {formatDate(stats.last_crawl)}.
            </p>
          )}
        </div>
      </main>
    </>
  );
}
