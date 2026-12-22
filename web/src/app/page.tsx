import Link from "next/link";
import {
  ArrowLeft,
  AudioWaveform,
  Binary,
  BatteryCharging,
  BatteryMedium,
  Boxes,
  CircuitBoard,
  Cpu,
  Gauge,
  ListChecks,
  Omega,
  Radar,
  ShieldCheck,
  Triangle,
  Zap,
  type LucideIcon,
} from "lucide-react";

import { PartCard } from "@/components/part-card";
import { PartImage } from "@/components/part-image";
import { PartNumber } from "@/components/part-number";
import { SearchBox } from "@/components/search-box";
import { SiteHeader } from "@/components/site-header";
import { getCategories, getEvidence, getPopular, getStats, partHref } from "@/lib/api";
import { formatDate, formatNumber, formatPercent, formatTimes, formatToman, toFaDigits } from "@/lib/format";
import { BAND_NAMES, SHOP_NAMES, describePart, headlinePrice } from "@/lib/labels";

const EXAMPLES = ["IRF3205", "LM2596", "NE555", "ATMEGA328P-PU", "ESP32", "مقاومت ۱۰ کیلو"];
const FEATURED = ["mcu", "power-ic", "power-module", "sensor", "transistor", "analog", "board", "logic", "driver", "diode", "resistor", "capacitor"];
const ICONS: Record<string, LucideIcon> = {
  mcu: Cpu,
  "power-ic": Zap,
  "power-module": BatteryCharging,
  sensor: Radar,
  transistor: Triangle,
  analog: AudioWaveform,
  board: CircuitBoard,
  logic: Binary,
  driver: Gauge,
  diode: Zap,
  resistor: Omega,
  capacitor: BatteryMedium,
};

export default async function Home() {
  const [stats, categories, popular, evidence] = await Promise.all([
    getStats().catch(() => null),
    getCategories().catch(() => []),
    getPopular(16).catch(() => []),
    getEvidence().catch(() => null),
  ]);
  const featured = FEATURED.map((s) => categories.find((c) => c.slug === s)).filter((c): c is NonNullable<typeof c> => !!c);
  // The four parts stocked by the most shops lead the hero; the grid below continues the same list.
  const preview = popular.slice(0, 4);
  const more = popular.slice(4);

  return (
    <>
      <SiteHeader compact />
      <main id="main" className="mx-auto max-w-[1360px] px-4 pb-6 pt-4 sm:px-5 sm:pt-6">
        {/* Hero surface: the job (search) beside live data, not a poster. */}
        <section className="grid grid-cols-1 gap-6 overflow-hidden rounded-2xl border border-line bg-label p-5 sm:p-8 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] lg:gap-10 [&>*]:min-w-0">
          <div className="flex flex-col justify-center">
            <h1 className="text-[clamp(1.75rem,4.2vw,2.75rem)] font-black leading-[1.45] tracking-tight text-ink">
              قیمت قطعات الکترونیکی در فروشگاه‌های ایران،
              <br className="hidden sm:block" /> اصل و کپی جدا از هم
            </h1>
            <p className="mt-3 max-w-[56ch] text-base leading-8 text-ink-2">
              شمارهٔ قطعه را همان‌طور که روی برد نوشته شده جست‌وجو کنید. قیمت فروشگاه‌ها برای همان قطعه و همان پکیج
              کنار هم می‌آید و قیمت‌های مشکوک در مقایسه حساب نمی‌شوند.
            </p>
            <div className="mt-6 max-w-2xl">
              <SearchBox size="lg" />
            </div>
            <div className="-mx-5 mt-3 flex items-center gap-2 overflow-x-auto px-5 pb-1 text-sm [scrollbar-width:none] sm:mx-0 sm:flex-wrap sm:overflow-visible sm:px-0 sm:pb-0">
              <span className="shrink-0 text-ink-3">مثلاً:</span>
              {EXAMPLES.map((q) => (
                <Link
                  key={q}
                  href={`/search?q=${encodeURIComponent(q)}`}
                  className="flex min-h-11 shrink-0 items-center whitespace-nowrap rounded-full border border-brand-line bg-brand-soft px-3 font-semibold text-brand transition-colors duration-150 hover:bg-brand-line sm:min-h-9"
                >
                  <span className={/[A-Za-z]/.test(q) ? "ltr" : ""}>{q}</span>
                </Link>
              ))}
            </div>
            {stats && (
              <p className="mt-4 text-sm text-ink-3">
                <span className="num font-semibold text-ink-2">{formatNumber(stats.offers)}</span> قیمت برای{" "}
                <span className="num font-semibold text-ink-2">{formatNumber(stats.parts)}</span> قطعه از{" "}
                <span className="num font-semibold text-ink-2">{toFaDigits(stats.shops)}</span> فروشگاه، به‌روزشده در{" "}
                <span className="font-semibold text-ink-2">{formatDate(stats.last_crawl)}</span>
              </p>
            )}
          </div>

          {preview.length > 0 && (
            <section className="self-center rounded-[var(--radius-label)] border border-line bg-ground/70" aria-labelledby="top-h">
              <div className="px-4 pb-1 pt-3.5">
                <h2 id="top-h" className="font-extrabold text-ink">موجود در بیشتر فروشگاه‌ها</h2>
              </div>
              <ul className="px-2 pb-2">
                {preview.map((p) => {
                  const { code, text } = describePart(p.name, p.form);
                  const head = headlinePrice(p);
                  return (
                    <li key={p.part_key}>
                      <Link
                        href={partHref(p.part_key)}
                        className="group flex items-center gap-3 rounded-[10px] px-2 py-2 transition-colors duration-150 hover:bg-label"
                      >
                        <PartImage src={p.image_url} fallback={p.package} form={p.form} size="sm" />
                        <span className="min-w-0 flex-1">
                          <span className="flex min-w-0 items-center gap-2">
                            {code && <PartNumber size="sm">{code}</PartNumber>}
                            {text && <span className="truncate text-sm font-bold text-ink" title={text}>{text}</span>}
                          </span>
                          <span className="mt-0.5 block text-xs text-ink-3">
                            موجود در <b className="num font-bold text-ink-2">{toFaDigits(p.in_stock_shops)}</b> فروشگاه
                          </span>
                        </span>
                        {head && (
                          <span className="shrink-0 text-end">
                            <span className="block text-xs text-ink-3">{BAND_NAMES[head.band]} از</span>
                            <span className="num block text-base font-extrabold text-ink">
                              {formatToman(head.price)}
                              <span className="ms-1 text-xs font-semibold text-ink-3">تومان</span>
                            </span>
                          </span>
                        )}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </section>
          )}
        </section>

        <div className="mt-6 grid grid-cols-1 gap-5 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
          <section aria-labelledby="cats-h" className="flex flex-col overflow-hidden rounded-[var(--radius-label)] border border-line bg-label">
            <SectionHead id="cats-h" title="دسته‌بندی قطعات" sub="با تعداد قطعه‌های موجود در هر دسته" href="/search" link="همهٔ قطعات" />
            <ul className="grid flex-1 auto-rows-fr grid-cols-2 gap-px border-t border-line bg-line sm:grid-cols-3 xl:grid-cols-4">
              {featured.map((c) => {
                const Icon = ICONS[c.slug] ?? Boxes;
                return (
                  <li key={c.slug} className="bg-label">
                    <Link
                      href={`/search?category=${c.slug}`}
                      className="group flex h-full items-center gap-3 p-3.5 transition-colors duration-150 hover:bg-brand-soft"
                    >
                      <span className="flex size-10 shrink-0 items-center justify-center rounded-[10px] bg-brand-soft text-brand transition-colors duration-150 group-hover:bg-label">
                        <Icon className="size-5" aria-hidden />
                      </span>
                      <span className="min-w-0">
                        <span className="line-clamp-2 font-bold leading-6 text-ink [overflow-wrap:anywhere]" title={c.name}>{c.name}</span>
                        <span className="block text-xs text-ink-3">
                          <span className="num">{toFaDigits(c.in_stock)}</span> قطعهٔ موجود
                        </span>
                      </span>
                    </Link>
                  </li>
                );
              })}
            </ul>
          </section>

          <div className="flex flex-col gap-5">
            <section className="rounded-[var(--radius-label)] border border-brand-line bg-brand-soft p-5">
              <span className="flex size-10 items-center justify-center rounded-[10px] bg-label text-brand">
                <ListChecks className="size-5" aria-hidden />
              </span>
              <h2 className="mt-3 text-lg font-extrabold text-ink">لیست قطعات دارید؟</h2>
              <p className="mt-1 text-sm leading-7 text-ink-2">
                لیست قطعات پروژه یا تعمیرتان را وارد کنید تا ارزان‌ترین راه خریدش را پیدا کنیم؛ با حساب هزینهٔ ارسال، حداقل سفارش و قیمت عمده.
              </p>
              <Link
                href="/list"
                className="mt-4 flex min-h-12 w-fit items-center gap-2 rounded-[var(--radius-control)] bg-brand px-5 font-bold text-white transition-colors duration-150 hover:bg-brand-dark"
              >
                وارد کردن لیست قطعات
                <ArrowLeft className="size-4" aria-hidden />
              </Link>
            </section>

            {evidence && (
              <Link href="/how" className="group rounded-[var(--radius-label)] bg-shell p-5 text-shell-ink">
                <span className="flex size-10 items-center justify-center rounded-[10px] bg-white/10">
                  <ShieldCheck className="size-5" aria-hidden />
                </span>
                <div className="mt-3 flex items-end gap-6">
                  <Figure
                    value={formatPercent(evidence.splits.duplicate_cards_same_pack / evidence.splits.cards)}
                    label="کارت تکراری در نتایج ترب"
                  />
                  <Figure
                    value={formatTimes(evidence.torob.lenient_rate / Math.max(evidence.ours.lenient_rate, 0.001))}
                    label="خطای ادغام کمتر از ترب"
                  />
                </div>
                <p className="mt-3 text-sm leading-7 text-shell-muted">این اعداد را روی همان محصولات ترب سنجیده‌ایم.</p>
                <span className="mt-2 inline-flex min-h-10 items-center gap-1.5 rounded-[var(--radius-control)] bg-white/10 px-3.5 text-sm font-bold transition-colors duration-150 group-hover:bg-white/20">
                  روش و جزئیات
                  <ArrowLeft className="size-4 transition-transform group-hover:-translate-x-0.5" aria-hidden />
                </span>
              </Link>
            )}
          </div>
        </div>

        {more.length > 0 && (
          <section aria-labelledby="pop-h" className="mt-6 overflow-hidden rounded-[var(--radius-label)] border border-line bg-label">
            <SectionHead id="pop-h" title="قطعه‌های رایج دیگر" sub="به ترتیب تعداد فروشگاه‌هایی که موجود دارند" href="/search?sort=shops" link="مشاهدهٔ همه" />
            <ul className="grid grid-cols-2 gap-3 border-t border-line bg-ground/50 p-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">
              {more.map((p) => (
                <li key={p.part_key}>
                  <PartCard part={p} />
                </li>
              ))}
            </ul>
          </section>
        )}

        <section aria-labelledby="shops-h" className="mt-6 rounded-[var(--radius-label)] border border-line bg-label p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 id="shops-h" className="font-extrabold text-ink">
              فروشگاه‌هایی که بررسی می‌کنیم
            </h2>
            <Link href="/shops" className="btn-soft">
              جزئیات فروشگاه‌ها
              <ArrowLeft className="size-4" aria-hidden />
            </Link>
          </div>
          <ul className="mt-3 flex flex-wrap gap-2">
            {Object.entries(SHOP_NAMES).map(([slug, name]) => (
              <li key={slug}>
                <Link
                  href={`/search?shop=${slug}`}
                  className="flex min-h-11 sm:min-h-10 items-center rounded-[10px] border border-line bg-ground px-3.5 text-sm font-semibold text-ink-2 transition-colors duration-150 hover:border-brand-line hover:bg-brand-soft hover:text-brand"
                >
                  {name}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      </main>
    </>
  );
}

function Figure({ value, label }: { value: string; label: string }) {
  return (
    <div className="max-w-[8.5rem]">
      <div className="num text-3xl font-black leading-none">{value}</div>
      <div className="mt-1.5 text-xs leading-5 text-shell-muted">{label}</div>
    </div>
  );
}

function SectionHead({ id, title, sub, href, link }: { id: string; title: string; sub?: string; href: string; link: string }) {
  return (
    <div className="flex items-center justify-between gap-4 px-5 py-4">
      <div>
        <h2 id={id} className="text-lg font-extrabold text-ink">
          {title}
        </h2>
        {sub && <p className="text-sm text-ink-3">{sub}</p>}
      </div>
      <Link href={href} className="btn-soft shrink-0">
        {link}
        <ArrowLeft className="size-4" aria-hidden />
      </Link>
    </div>
  );
}
