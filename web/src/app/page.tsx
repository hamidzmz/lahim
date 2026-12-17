import Link from "next/link";
import { ArrowLeft, ListChecks } from "lucide-react";

import { PartCard } from "@/components/part-card";
import { PartImage } from "@/components/part-image";
import { SearchBox } from "@/components/search-box";
import { SiteHeader } from "@/components/site-header";
import { getCategories, getEvidence, getPopular, getStats } from "@/lib/api";
import { formatNumber, toFaDigits } from "@/lib/format";

const EXAMPLES = ["IRF3205", "LM2596", "NE555", "ATMEGA328P-PU", "ESP32", "مقاومت ۱۰ کیلو"];
const FEATURED = ["mcu", "power-ic", "power-module", "sensor", "transistor", "analog", "board", "logic", "driver", "diode", "resistor", "capacitor"];

export default async function Home() {
  const [stats, categories, popular, evidence] = await Promise.all([
    getStats().catch(() => null),
    getCategories().catch(() => []),
    getPopular(12).catch(() => []),
    getEvidence().catch(() => null),
  ]);
  const featured = FEATURED.map((s) => categories.find((c) => c.slug === s)).filter((c): c is NonNullable<typeof c> => !!c);

  return (
    <>
      <SiteHeader compact />
      <main id="main">
        <section className="bg-shell text-shell-ink">
          <div className="mx-auto grid max-w-7xl gap-8 px-4 pb-12 pt-8 sm:pt-12 lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-end">
            <div>
              <h1 className="text-[clamp(1.75rem,4.6vw,2.75rem)] font-black leading-[1.35] tracking-tight">
                قیمت واقعی هر قطعهٔ الکترونیکی،
                <br className="hidden sm:block" /> اصل و کپی جدا، به‌ازای یک عدد
              </h1>
              <p className="mt-3 max-w-[60ch] text-base leading-8 text-shell-muted">
                شمارهٔ قطعه را از روی برد بخوانید و بنویسید. پیشنهاد همهٔ فروشگاه‌ها برای همان شماره و همان پکیج کنار هم
                می‌آید؛ قیمت‌های نمایشی و مشکوک کنار گذاشته می‌شوند.
              </p>
              <div className="mt-6 max-w-3xl">
                <SearchBox size="lg" />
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
            {stats && (
              <dl className="grid grid-cols-3 gap-px overflow-hidden rounded-[var(--radius-label)] bg-white/15 lg:grid-cols-1">
                <Stat label="پیشنهاد قیمت" value={formatNumber(stats.offers)} />
                <Stat label="قطعهٔ گروه‌بندی‌شده" value={formatNumber(stats.parts)} />
                <Stat label="فروشگاه" value={toFaDigits(stats.shops)} />
              </dl>
            )}
          </div>
        </section>

        <div className="mx-auto max-w-7xl px-4">
          <section aria-labelledby="cats-h" className="mt-10">
            <SectionHead id="cats-h" title="دسته‌بندی قطعات" href="/search" link="همهٔ قطعات" />
            <ul className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">
              {featured.map((c) => (
                <li key={c.slug}>
                  <Link
                    href={`/search?category=${c.slug}`}
                    className="group flex h-full flex-col gap-3 rounded-[var(--radius-label)] border border-line bg-label p-3 transition-[border-color,box-shadow,transform] duration-200 ease-[var(--ease-out-expo)] hover:-translate-y-px hover:border-line-strong hover:shadow-label"
                  >
                    <div className="grid grid-cols-2 gap-1.5">
                      {c.top.slice(0, 4).map((p) => (
                        <PartImage key={p.part_key} src={p.image_url} size="sm" />
                      ))}
                    </div>
                    <div>
                      <div className="font-bold leading-6 text-ink">{c.name}</div>
                      <div className="text-xs text-ink-3">
                        <span className="num">{toFaDigits(c.in_stock)}</span> قطعهٔ موجود
                      </div>
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          </section>

          {popular.length > 0 && (
            <section aria-labelledby="pop-h" className="mt-12">
              <SectionHead id="pop-h" title="پرفروش‌ترین‌ها در فروشگاه‌ها" href="/search?sort=shops" link="بیشتر" />
              <p className="mt-1 text-sm text-ink-2">قطعه‌هایی که بیشترین فروشگاه‌ها موجود دارند.</p>
              <ul className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">
                {popular.map((p) => (
                  <li key={p.part_key}>
                    <PartCard part={p} />
                  </li>
                ))}
              </ul>
            </section>
          )}

          <section className="mt-12 grid gap-4 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
            {evidence && (
              <Link
                href="/how"
                className="group grid gap-5 rounded-[var(--radius-label)] bg-shell p-6 text-shell-ink sm:grid-cols-[auto_minmax(0,1fr)] sm:items-center"
              >
                <div className="flex gap-6">
                  <Figure value={new Intl.NumberFormat("fa-IR", { style: "percent", maximumFractionDigits: 0 }).format(evidence.splits.duplicate_cards_same_pack / evidence.splits.cards)} label="کارت‌های تکراری در جست‌وجوی ترب" />
                  <Figure value={`${toFaDigits((evidence.torob.lenient_rate / Math.max(evidence.ours.lenient_rate, 0.001)).toFixed(0))}×`} label="ادغام اشتباه کمتر از ترب" />
                </div>
                <div>
                  <h2 className="text-lg font-extrabold">چرا گروه‌بندی قطعه مهم است؟</h2>
                  <p className="mt-1 text-sm leading-7 text-shell-muted">
                    روی همان عنوان‌های ترب سنجیدیم: برد ۳۰ پایه کنار ۳۸ پایه، ATmega328PB کنار 328P و یک دیود در ده‌ها
                    محصول جدا. روش و اعداد را ببینید.
                  </p>
                  <span className="mt-2 inline-flex items-center gap-1 text-sm font-bold underline underline-offset-4">
                    روش کار
                    <ArrowLeft className="size-4 transition-transform group-hover:-translate-x-0.5" aria-hidden />
                  </span>
                </div>
              </Link>
            )}
            <div className="flex flex-col justify-between gap-4 rounded-[var(--radius-label)] border border-line bg-label p-6">
              <div>
                <h2 className="text-lg font-extrabold text-ink">لیست قطعات یک پروژه یا تعمیر</h2>
                <p className="mt-1 text-sm leading-7 text-ink-2">
                  قطعه‌ها را از صفحهٔ هر قطعه به لیست اضافه کنید یا لیست را بچسبانید؛ ارزان‌ترین سفارش کامل را با هزینهٔ
                  ارسال، حداقل سفارش و تخفیف تعدادی می‌سازیم.
                </p>
              </div>
              <Link
                href="/list"
                className="flex min-h-12 w-fit items-center gap-2 rounded-[var(--radius-control)] bg-ink px-5 font-bold text-white transition-colors duration-150 hover:bg-shell-2"
              >
                <ListChecks className="size-5" aria-hidden />
                ساختن سفارش بهینه
              </Link>
            </div>
          </section>
        </div>
      </main>
    </>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-shell px-4 py-3">
      <dt className="text-xs text-shell-muted">{label}</dt>
      <dd className="num text-xl font-black sm:text-2xl">{value}</dd>
    </div>
  );
}

function Figure({ value, label }: { value: string; label: string }) {
  return (
    <div className="max-w-[9rem]">
      <div className="num text-4xl font-black leading-none">{value}</div>
      <div className="mt-1.5 text-xs leading-5 text-shell-muted">{label}</div>
    </div>
  );
}

function SectionHead({ id, title, href, link }: { id: string; title: string; href: string; link: string }) {
  return (
    <div className="flex items-baseline justify-between gap-4">
      <h2 id={id} className="text-xl font-extrabold text-ink">
        {title}
      </h2>
      <Link href={href} className="text-sm font-semibold text-ink-2 underline decoration-line-strong underline-offset-4 hover:text-ink">
        {link}
      </Link>
    </div>
  );
}
