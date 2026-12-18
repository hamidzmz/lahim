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
import { formatDate, formatNumber, formatToman, toFaDigits } from "@/lib/format";
import { SHOP_NAMES, describePart } from "@/lib/labels";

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
    getPopular(12).catch(() => []),
    getEvidence().catch(() => null),
  ]);
  const featured = FEATURED.map((s) => categories.find((c) => c.slug === s)).filter((c): c is NonNullable<typeof c> => !!c);
  const preview = popular.slice(0, 4);

  return (
    <>
      <SiteHeader compact />
      <main id="main" className="mx-auto max-w-[1360px] px-4 pb-6 pt-4 sm:px-5 sm:pt-6">
        {/* Hero surface: the job (search) beside live data, not a poster. */}
        <section className="grid grid-cols-1 gap-6 overflow-hidden rounded-2xl border border-line bg-label p-5 sm:p-8 lg:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] lg:gap-10 [&>*]:min-w-0">
          <div className="flex flex-col justify-center">
            <h1 className="text-[clamp(1.75rem,4.2vw,2.75rem)] font-black leading-[1.45] tracking-tight text-ink">
              قیمت واقعی هر قطعهٔ الکترونیکی،
              <br className="hidden sm:block" /> <span className="text-brand">اصل و کپی جدا</span>، به‌ازای یک عدد
            </h1>
            <p className="mt-3 max-w-[56ch] text-base leading-8 text-ink-2">
              شمارهٔ قطعه را از روی برد بخوانید و بنویسید. پیشنهاد همهٔ فروشگاه‌ها برای همان شماره و همان پکیج کنار هم
              می‌آید؛ قیمت‌های نمایشی و مشکوک کنار گذاشته می‌شوند.
            </p>
            <div className="mt-6 max-w-2xl">
              <SearchBox size="lg" />
            </div>
            <div className="mt-3 flex flex-wrap items-center gap-2 text-sm">
              <span className="text-ink-3">نمونه:</span>
              {EXAMPLES.map((q) => (
                <Link
                  key={q}
                  href={`/search?q=${encodeURIComponent(q)}`}
                  className="flex min-h-9 items-center rounded-full border border-brand-line bg-brand-soft px-3 font-semibold text-brand transition-colors duration-150 hover:bg-brand-line"
                >
                  <span className={/[A-Za-z]/.test(q) ? "ltr" : ""}>{q}</span>
                </Link>
              ))}
            </div>
          </div>

          {preview.length > 0 && (
            <div className="rounded-[var(--radius-label)] border border-line bg-ground/70" aria-label="پرفروش‌ترین قطعه‌ها">
              <div className="flex items-center justify-between gap-3 px-4 pb-2 pt-3.5">
                <h2 className="font-extrabold text-ink">پرفروش‌ترین‌ها</h2>
                {stats && (
                  <span className="inline-flex items-center gap-1.5 rounded-md bg-brand-soft px-2 text-xs font-semibold leading-6 text-brand-dark">
                    <span className="size-1.5 rounded-full bg-brand" aria-hidden />
                    به‌روز تا {formatDate(stats.last_crawl)}
                  </span>
                )}
              </div>
              <ul className="px-2 pb-2">
                {preview.map((p) => {
                  const { code, text } = describePart(p.name, p.form);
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
                            {text && <span className="truncate text-sm font-bold text-ink">{text}</span>}
                          </span>
                          <span className="mt-0.5 block text-xs text-ink-3">
                            موجود در <b className="num font-bold text-ink-2">{toFaDigits(p.in_stock_shops)}</b> فروشگاه
                          </span>
                        </span>
                        <span className="shrink-0 text-end">
                          <span className="block text-xs text-ink-3">{p.from_original != null ? "اصل از" : "نامشخص از"}</span>
                          <span className="num block text-base font-extrabold text-ink">
                            {formatToman(p.from_original ?? p.from_any)}
                            <span className="ms-1 text-xs font-semibold text-ink-3">تومان</span>
                          </span>
                        </span>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          )}
        </section>

        {stats && (
          <dl className="mt-4 grid grid-cols-2 overflow-hidden rounded-[var(--radius-label)] border border-line bg-label sm:grid-cols-4">
            <Metric label="پیشنهاد قیمت" value={formatNumber(stats.offers)} />
            <Metric label="قطعهٔ گروه‌بندی‌شده" value={formatNumber(stats.parts)} />
            <Metric label="فروشگاه" value={toFaDigits(stats.shops)} />
            <Metric label="آخرین بررسی قیمت" value={formatDate(stats.last_crawl)} small />
          </dl>
        )}

        <div className="mt-6 grid grid-cols-1 gap-5 lg:grid-cols-[minmax(0,1.7fr)_minmax(0,1fr)]">
          <section aria-labelledby="cats-h" className="overflow-hidden rounded-[var(--radius-label)] border border-line bg-label">
            <SectionHead id="cats-h" title="دسته‌بندی قطعات" sub="بر اساس موجودی همین حالا" href="/search" link="همهٔ قطعات" />
            <ul className="grid grid-cols-2 gap-px border-t border-line bg-line sm:grid-cols-3 xl:grid-cols-4">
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
                        <span className="line-clamp-2 font-bold leading-6 text-ink">{c.name}</span>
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
              <h2 className="mt-3 text-lg font-extrabold text-ink">لیست قطعات یک پروژه یا تعمیر</h2>
              <p className="mt-1 text-sm leading-7 text-ink-2">
                لیست را بچسبانید؛ ارزان‌ترین سفارش کامل را با هزینهٔ ارسال، حداقل سفارش و تخفیف تعدادی می‌سازیم.
              </p>
              <Link
                href="/list"
                className="mt-4 flex min-h-12 w-fit items-center gap-2 rounded-[var(--radius-control)] bg-brand px-5 font-bold text-white transition-colors duration-150 hover:bg-brand-dark"
              >
                ساختن سفارش بهینه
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
                    value={new Intl.NumberFormat("fa-IR", { style: "percent", maximumFractionDigits: 0 }).format(
                      evidence.splits.duplicate_cards_same_pack / evidence.splits.cards,
                    )}
                    label="کارت تکراری در جست‌وجوی ترب"
                  />
                  <Figure
                    value={`${toFaDigits((evidence.torob.lenient_rate / Math.max(evidence.ours.lenient_rate, 0.001)).toFixed(0))}×`}
                    label="ادغام اشتباه کمتر"
                  />
                </div>
                <p className="mt-3 text-sm leading-7 text-shell-muted">روی همان عنوان‌های ترب سنجیدیم؛ روش و اعداد را ببینید.</p>
                <span className="mt-1 inline-flex items-center gap-1 text-sm font-bold underline underline-offset-4">
                  روش کار
                  <ArrowLeft className="size-4 transition-transform group-hover:-translate-x-0.5" aria-hidden />
                </span>
              </Link>
            )}
          </div>
        </div>

        {popular.length > 0 && (
          <section aria-labelledby="pop-h" className="mt-6 overflow-hidden rounded-[var(--radius-label)] border border-line bg-label">
            <SectionHead id="pop-h" title="موجود در بیشترین فروشگاه‌ها" sub="قطعه‌هایی که تقریباً همه‌جا پیدا می‌شوند" href="/search?sort=shops" link="بیشتر" />
            <ul className="grid grid-cols-2 gap-3 border-t border-line bg-ground/50 p-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">
              {popular.map((p) => (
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
              فروشگاه‌های زیر نظر
            </h2>
            <Link href="/shops" className="inline-flex min-h-9 items-center gap-1 text-sm font-semibold text-brand hover:underline">
              پوشش و تازگی قیمت‌ها
              <ArrowLeft className="size-4" aria-hidden />
            </Link>
          </div>
          <ul className="mt-3 flex flex-wrap gap-2">
            {Object.entries(SHOP_NAMES).map(([slug, name]) => (
              <li key={slug}>
                <Link
                  href={`/search?shop=${slug}`}
                  className="flex min-h-10 items-center rounded-[10px] border border-line bg-ground px-3.5 text-sm font-semibold text-ink-2 transition-colors duration-150 hover:border-brand-line hover:bg-brand-soft hover:text-brand"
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

function Metric({ label, value, small = false }: { label: string; value: string; small?: boolean }) {
  return (
    <div className="border-line px-5 py-4 [&:nth-child(n+3)]:border-t sm:[&:nth-child(n+3)]:border-t-0 sm:[&:not(:first-child)]:border-s [&:nth-child(even)]:border-s">
      <dt className="text-sm text-ink-3">{label}</dt>
      <dd className={`num mt-0.5 font-black text-ink ${small ? "text-xl leading-9" : "text-2xl"}`}>{value}</dd>
    </div>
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
      <Link href={href} className="inline-flex min-h-9 shrink-0 items-center gap-1 text-sm font-semibold text-brand hover:underline">
        {link}
        <ArrowLeft className="size-4" aria-hidden />
      </Link>
    </div>
  );
}
