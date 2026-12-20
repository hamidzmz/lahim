import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, ChevronLeft, ExternalLink, FileText, TriangleAlert } from "lucide-react";

import { AddToList } from "@/components/add-to-list";
import { BackLink } from "@/components/back-link";
import { Gallery } from "@/components/gallery";
import { OffersTable } from "@/components/offers-table";
import { PartCard } from "@/components/part-card";
import { PartName } from "@/components/part-name";
import { PriceField } from "@/components/price-field";
import { PriceSpread } from "@/components/price-spread";
import { QuantityCalculator } from "@/components/quantity-calculator";
import { SiteHeader } from "@/components/site-header";
import { ApiError, getPart, partHref, type Offer, type PartDetail } from "@/lib/api";
import { formatDate, toFaDigits } from "@/lib/format";
import { FORM_NAMES, SHOP_NAMES, authBand, describePart, packageName, partTitle } from "@/lib/labels";

type Params = Promise<{ key: string }>;
type Search = Promise<Record<string, string | string[] | undefined>>;

async function load(key: string): Promise<PartDetail> {
  try {
    return await getPart(decodeURIComponent(key));
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    throw e;
  }
}

export async function generateMetadata({ params }: { params: Params }): Promise<Metadata> {
  const part = await load((await params).key);
  const { code, text } = describePart(part.name, part.form);
  return { title: `قیمت ${[code, text].filter(Boolean).join(" ")}` };
}

/** Cheapest trusted, in-stock offer of one authenticity band. */
function cheapest(offers: Offer[], band: "orig" | "copy" | "unk"): Offer | undefined {
  return offers
    .filter((o) => o.in_stock && !o.price_flag && o.unit_price_toman != null && authBand(o.authenticity) === band)
    .sort((a, b) => a.unit_price_toman! - b.unit_price_toman!)[0];
}

const USB: Record<string, string> = { usb_chip: "مبدل USB", connector: "کانکتور", mcu_package: "پکیج پردازنده" };

export default async function PartPage({ params, searchParams }: { params: Params; searchParams: Search }) {
  const part = await load((await params).key);
  const { from } = await searchParams;
  // Only same-site search URLs are accepted as the way back (no open redirect).
  const back = typeof from === "string" && from.startsWith("/search") ? from : null;
  const title = partTitle(part.name, part.form);
  const bestOrig = cheapest(part.offers, "orig");
  const bestCopy = cheapest(part.offers, "copy");
  const bestUnk = cheapest(part.offers, "unk");
  const best = bestOrig ?? bestUnk ?? bestCopy;
  const lastSeen = part.offers.map((o) => o.fetched_at).sort().at(-1);
  const images = Array.from(
    new Set(part.offers.filter((o) => o.image_url && !/\.svg|lazy/.test(o.image_url)).map((o) => o.image_url)),
  );
  // The representative photo leads the gallery.
  if (part.image_url) {
    const at = images.indexOf(part.image_url);
    if (at >= 0) images.splice(at, 1);
    images.unshift(part.image_url);
  }
  const datasheet = part.offers.find((o) => o.datasheet_url)?.datasheet_url;
  const attrs = Object.assign({}, ...part.offers.map((o) => o.attrs ?? {})) as Record<string, string>;
  const knownMin = Math.min(...[bestOrig, bestCopy].filter(Boolean).map((o) => o!.unit_price_toman!));
  const showUnknown = (bestOrig || bestCopy) && bestUnk && bestUnk.unit_price_toman! < knownMin;
  const listItem = { key: part.part_key, name: part.name, form: part.form, image: part.image_url };

  return (
    <>
      <SiteHeader query={part.family || title} />
      <main id="main" className="mx-auto max-w-[1360px] px-4 pb-6 pt-3 sm:px-5 sm:pt-4">
        <div className="mb-1">
          <BackLink href={back ?? "/search"}>بازگشت به نتایج جست‌وجو</BackLink>
        </div>
        <nav aria-label="مسیر" className="flex flex-wrap items-center gap-1 text-sm text-ink-3">
          <Link href="/" className="inline-flex min-h-11 items-center hover:text-ink sm:min-h-0">لحیم</Link>
          <ChevronLeft className="size-3.5" aria-hidden />
          <Link href={`/search?category=${part.category}`} className="inline-flex min-h-11 items-center hover:text-ink sm:min-h-0">
            {part.category_name || "قطعات"}
          </Link>
          <ChevronLeft className="size-3.5" aria-hidden />
          <span className="font-semibold text-ink-2" dir="auto">{describePart(part.name, part.form).code || title}</span>
        </nav>

        {/* The label: photo, identity, facts | price decision */}
        <section className="mt-3 grid gap-6 rounded-2xl border border-line bg-label p-4 sm:p-6 lg:grid-cols-[auto_minmax(0,1fr)_minmax(0,24rem)]">
          {/* Phones: photo + name, then the price decision, then the facts (display:contents reorders the
              identity column's children into the grid). Wide screens: three columns. */}
          <div className="order-1 flex justify-center lg:order-none lg:block">
            <Gallery images={images} fallback={part.package} form={part.form} />
          </div>

          <div className="contents min-w-0 lg:block">
            <h1 className="order-1 text-center lg:order-none lg:text-start">
              <PartName name={part.name} form={part.form} size="lg" />
            </h1>
            <div className="order-3 lg:order-none">
            <dl className="grid grid-cols-2 gap-2.5 pt-1 text-sm sm:grid-cols-3 lg:mt-4">
              <Fact label="دسته" value={part.category_name || FORM_NAMES[part.form]} />
              {part.form === "chip" && <Fact label="پکیج" value={packageName(part.package)} ltr={!!part.package} />}
              {part.form === "chip" && part.family && <Fact label="خانوادهٔ قطعه" value={part.family} ltr />}
              <Fact label="موجود در" value={`${toFaDigits(part.in_stock_shops)} از ${toFaDigits(part.shops)} فروشگاه`} />
              <Fact label="قیمت‌های ثبت‌شده" value={`${toFaDigits(part.offers.length)} قیمت`} />
              <Fact label="آخرین به‌روزرسانی قیمت" value={formatDate(lastSeen)} />
              {Object.entries(attrs)
                .filter(([k]) => USB[k])
                .map(([k, v]) => (
                  <Fact key={k} label={USB[k]} value={v} ltr />
                ))}
            </dl>
            <div className="mt-4 flex flex-wrap items-center gap-2">
              {datasheet && (
                <a
                  href={datasheet}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex min-h-11 sm:min-h-10 items-center gap-1.5 rounded-[var(--radius-control)] border border-line-strong bg-label px-3 text-sm font-semibold text-ink-2 hover:border-brand hover:text-brand"
                >
                  <FileText className="size-4" aria-hidden />
                  دیتاشیت
                </a>
              )}
              {part.variants.map((v) => (
                <Link
                  key={v.part_key}
                  href={partHref(v.part_key)}
                  className="flex min-h-11 sm:min-h-10 items-center gap-2 rounded-[var(--radius-control)] border border-line-strong bg-label px-3 text-sm text-ink-2 hover:border-brand hover:text-brand"
                >
                  {v.package ? <>پکیج <b className="ltr">{v.package}</b></> : <b>پکیج نامشخص</b>}
                  <span className="text-xs text-ink-3">{toFaDigits(v.shops)} فروشگاه</span>
                </Link>
              ))}
            </div>
            </div>
          </div>

          <div className="order-2 flex flex-col gap-3 lg:order-none lg:border-s lg:border-line lg:ps-6">
            <div className={`grid gap-2 ${bestOrig || bestCopy ? "grid-cols-2" : "grid-cols-1"}`}>
              {bestOrig || bestCopy ? (
                <>
                  <PriceField band="orig" size="lg" price={bestOrig?.unit_price_toman ?? null}
                    caption={bestOrig ? SHOP_NAMES[bestOrig.shop] ?? bestOrig.shop : undefined} />
                  <PriceField band="copy" size="lg" price={bestCopy?.unit_price_toman ?? null}
                    caption={bestCopy ? SHOP_NAMES[bestCopy.shop] ?? bestCopy.shop : undefined} />
                </>
              ) : (
                <PriceField band="unk" size="lg" price={bestUnk?.unit_price_toman ?? null}
                  caption={bestUnk ? SHOP_NAMES[bestUnk.shop] ?? bestUnk.shop : undefined} />
              )}
            </div>
            {showUnknown && (
              <PriceField band="unk" price={bestUnk!.unit_price_toman}
                caption={`تومان در ${SHOP_NAMES[bestUnk!.shop] ?? bestUnk!.shop}؛ ارزان‌تر است، ولی اصالتش مشخص نیست`} />
            )}
            {best ? (
              <a
                href={best.url}
                target="_blank"
                rel="noopener noreferrer nofollow"
                className="flex min-h-12 items-center justify-center gap-2 rounded-[var(--radius-control)] bg-brand px-4 font-bold text-white transition-colors duration-150 hover:bg-brand-dark"
              >
                {
                  {
                    orig: `خرید ارزان‌ترین اصل از ${SHOP_NAMES[best.shop] ?? best.shop}`,
                    copy: `خرید ارزان‌ترین کپی از ${SHOP_NAMES[best.shop] ?? best.shop}`,
                    unk: `خرید از ${SHOP_NAMES[best.shop] ?? best.shop}، اصالت نامشخص`,
                  }[authBand(best.authenticity)]
                }
                <ExternalLink className="size-4" aria-hidden />
              </a>
            ) : (
              <p className="rounded-[var(--radius-control)] bg-ground p-3 text-sm text-ink-2">این قطعه فعلاً در هیچ فروشگاهی موجود نیست.</p>
            )}
            <AddToList part={listItem} />
            {part.flagged_offers > 0 && (
              <p className="flex gap-1.5 text-xs leading-6 text-ink-2">
                <TriangleAlert className="mt-1 size-3.5 shrink-0 text-flag" aria-hidden />
                {toFaDigits(part.flagged_offers)} قیمت با بقیه فاصلهٔ زیادی داشت و برای همین در ارزان‌ترین قیمت حساب نشد.
              </p>
            )}
          </div>
        </section>

        <div className="mt-6 grid items-start gap-4 lg:grid-cols-2">
          <QuantityCalculator offers={part.offers} part={listItem} />
          <PriceSpread offers={part.offers} />
        </div>

        <OffersTable offers={part.offers} partDatasheet={datasheet} />

        {(part.related ?? []).length > 0 && (
          <section aria-labelledby="related-h" className="mt-10">
            <div className="flex items-center justify-between">
              <h2 id="related-h" className="text-xl font-extrabold text-ink">
                قطعه‌های دیگر در {part.category_name}
              </h2>
              <Link href={`/search?category=${part.category}`} className="btn-soft">
                مشاهدهٔ همه
                <ArrowLeft className="size-4" aria-hidden />
              </Link>
            </div>
            <ul className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">
              {(part.related ?? []).slice(0, 6).map((p) => (
                <li key={p.part_key}>
                  <PartCard part={p} />
                </li>
              ))}
            </ul>
          </section>
        )}
      </main>
    </>
  );
}

function Fact({ label, value, ltr = false }: { label: string; value: string; ltr?: boolean }) {
  return (
    <div>
      <dt className="text-xs text-ink-3">{label}</dt>
      <dd className={`mt-0.5 font-bold text-ink ${ltr ? "ltr text-start" : ""}`}>{value}</dd>
    </div>
  );
}

