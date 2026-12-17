import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ExternalLink } from "lucide-react";

import { BackLink } from "@/components/back-link";
import { OffersTable } from "@/components/offers-table";
import { PartImage } from "@/components/part-image";
import { PartName } from "@/components/part-name";
import { PriceField } from "@/components/price-field";
import { SiteHeader } from "@/components/site-header";
import { ApiError, getPart, partHref, type Offer, type PartDetail } from "@/lib/api";
import { formatDate, formatToman, toFaDigits } from "@/lib/format";
import { FORM_NAMES, SHOP_NAMES, authBand, describePart, packageName, partTitle } from "@/lib/labels";

type Params = Promise<{ key: string }>;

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

export default async function PartPage({ params }: { params: Params }) {
  const part = await load((await params).key);
  const title = partTitle(part.name, part.form);
  const best = cheapest(part.offers, "orig") ?? cheapest(part.offers, "unk") ?? cheapest(part.offers, "copy");
  const lastSeen = part.offers.map((o) => o.fetched_at).sort().at(-1);
  const bestOrig = cheapest(part.offers, "orig");
  const bestCopy = cheapest(part.offers, "copy");
  const bestUnk = cheapest(part.offers, "unk");

  return (
    <>
      <SiteHeader query={part.family || title} />
      <main id="main" className="mx-auto max-w-6xl px-4 pb-20 pt-3">
        <BackLink href={`/search?q=${encodeURIComponent(part.family || title)}`}>نتایج جست‌وجو</BackLink>

        <section className="mt-2 rounded-[var(--radius-label)] border border-line bg-label p-4 sm:p-6">
          {/* Phones read: photo + part number, price + buy, then the facts. Wide screens: facts under the name, prices beside. */}
          <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,26rem)] lg:gap-x-6">
            <div className="flex min-w-0 items-center gap-4 lg:col-start-1 lg:row-start-1">
              <PartImage src={part.image_url} fallback={part.package} size="lg" />
              <h1 className="min-w-0">
                <PartName name={part.name} form={part.form} size="lg" />
              </h1>
            </div>
            <div className="min-w-0 lg:col-start-1 lg:row-start-2">
              <dl className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm sm:grid-cols-4">
                <Fact label="نوع" value={FORM_NAMES[part.form]} />
                {part.form === "chip" && <Fact label="پکیج" value={packageName(part.package)} ltr={!!part.package} />}
                <Fact label="فروشگاه‌ها" value={`${toFaDigits(part.in_stock_shops)} از ${toFaDigits(part.shops)} موجود`} />
                <Fact label="آخرین بررسی قیمت" value={formatDate(lastSeen)} />
              </dl>
              {part.variants.length > 0 && (
                <div className="mt-5">
                  <div className="text-xs font-semibold text-ink-3">همین قطعه در پکیج‌های دیگر</div>
                  <div className="mt-1.5 flex flex-wrap gap-2">
                    {part.variants.map((v) => (
                      <Link
                        key={v.part_key}
                        href={partHref(v.part_key)}
                        className="flex min-h-10 items-center gap-2 rounded-full border border-line-strong px-3 text-sm font-semibold text-ink-2 hover:border-ink hover:text-ink"
                      >
                        <span className={v.package ? "ltr" : ""}>{packageName(v.package)}</span>
                        <span className="text-xs text-ink-3">{toFaDigits(v.shops)} فروشگاه</span>
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="row-start-2 flex flex-col gap-3 lg:col-start-2 lg:row-span-2 lg:row-start-1">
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
              {(bestOrig || bestCopy) && bestUnk &&
                bestUnk.unit_price_toman! < Math.min(...[bestOrig, bestCopy].filter(Boolean).map((o) => o!.unit_price_toman!)) && (
                  <PriceField band="unk" price={bestUnk.unit_price_toman}
                    caption={`ارزان‌ترین پیشنهاد، ${SHOP_NAMES[bestUnk.shop] ?? bestUnk.shop}؛ اصل یا کپی بودنش را فروشنده نگفته`} />
                )}
              {best ? (
                <a
                  href={best.url}
                  target="_blank"
                  rel="noopener noreferrer nofollow"
                  className="flex min-h-12 items-center justify-center gap-2 rounded-[var(--radius-control)] bg-ink px-4 font-bold text-white transition-colors duration-150 hover:bg-shell-2 active:bg-black"
                >
                  خرید ارزان‌ترین {authBand(best.authenticity) === "orig" ? "اصل" : ""} از {SHOP_NAMES[best.shop] ?? best.shop}
                  <span className="num hidden sm:inline">({formatToman(best.unit_price_toman)} تومان)</span>
                  <ExternalLink className="size-4" aria-hidden />
                </a>
              ) : (
                <p className="rounded-[var(--radius-control)] bg-ground p-3 text-sm text-ink-2">
                  الان هیچ فروشگاهی این قطعه را موجود ندارد.
                </p>
              )}
              {part.flagged_offers > 0 && (
                <p className="text-xs leading-6 text-ink-3">
                  {toFaDigits(part.flagged_offers)} قیمت با بقیه خیلی فاصله داشت و در «ارزان‌ترین» حساب نشد؛ در جدول خط‌خورده
                  آمده است.
                </p>
              )}
            </div>
          </div>
        </section>

        <OffersTable offers={part.offers} />
      </main>
    </>
  );
}

function Fact({ label, value, ltr = false }: { label: string; value: string; ltr?: boolean }) {
  return (
    <div>
      <dt className="text-xs text-ink-3">{label}</dt>
      <dd className={`mt-0.5 font-bold text-ink ${ltr ? "ltr" : ""}`}>{value}</dd>
    </div>
  );
}
