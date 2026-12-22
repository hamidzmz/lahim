import type { Metadata } from "next";
import Link from "next/link";

import { SiteHeader } from "@/components/site-header";
import { getShopStats } from "@/lib/api";
import { formatAgo, formatNumber, formatTomanShort } from "@/lib/format";
import { SHOP_NAMES } from "@/lib/labels";
import { AuthIcon } from "@/components/auth-badge";

export const metadata: Metadata = { title: "فروشگاه‌ها" };

const FREE_SHIPPING: Record<string, number> = { ickala: 5_000_000, eca: 10_000_000 };
const SITES: Record<string, string> = {
  ickala: "ickala.com", eca: "eshop.eca.ir", roboeq: "roboeq.ir", skytech: "skytech.ir",
  voltatech: "voltatech.ir", electrohertz: "electrohertz.ir", giga: "gigaelectronic.ir",
};

export default async function ShopsPage() {
  const shops = await getShopStats();
  const max = Math.max(...shops.map((s) => s.offers));
  return (
    <>
      <SiteHeader />
      <main id="main" className="mx-auto max-w-[1360px] px-4 pb-6 pt-6 sm:px-5">
        <h1 className="text-2xl font-black text-ink">فروشگاه‌هایی که قیمتشان را بررسی می‌کنیم</h1>
        <p className="mt-1 max-w-[70ch] text-sm leading-7 text-ink-2">
          قیمت‌ها را مستقیم از صفحهٔ محصول هر فروشگاه برمی‌داریم. خرید همیشه در سایت خود فروشگاه انجام می‌شود.
        </p>
        {/* Phones and tablets: one stacked label per shop (two columns on a tablet), every field visible without sideways scrolling. The table needs the 1024px laptop width. */}
        <ul className="mt-5 grid grid-cols-1 gap-2.5 md:grid-cols-2 lg:hidden">
          {shops.map((s) => (
            <li key={s.shop} className="rounded-[var(--radius-label)] border border-line bg-label p-3">
              <div className="flex items-baseline justify-between gap-2">
                <Link href={`/search?shop=${s.shop}&in_stock=1`} className="inline-flex min-h-11 items-center font-bold text-ink transition-colors duration-150 hover:text-brand sm:min-h-0">
                  {SHOP_NAMES[s.shop] ?? s.shop}
                </Link>
                <span className="ltr text-xs text-ink-3">{SITES[s.shop]}</span>
              </div>
              <dl className="mt-2 grid grid-cols-3 gap-2 border-t border-line pt-2 text-sm">
                <Field label="قیمت ثبت‌شده" value={formatNumber(s.offers)} />
                <Field label="موجود" value={formatNumber(s.in_stock)} />
                <Field label="قطعهٔ مختلف" value={formatNumber(s.parts)} />
                <div>
                  <dt className="text-xs text-ink-3">اصل / کپی</dt>
                  <dd className="flex flex-wrap items-center gap-1">
                    <CountPill band="orig" n={s.original} />
                    <CountPill band="copy" n={s.copy} />
                  </dd>
                </div>
                <Field label="ارسال رایگان" value={FREE_SHIPPING[s.shop] ? `از ${formatTomanShort(FREE_SHIPPING[s.shop])}` : "اعلام نشده"} />
                <Field label="آخرین به‌روزرسانی" value={formatAgo(s.last_crawl)} />
              </dl>
            </li>
          ))}
        </ul>
        <div className="mt-5 hidden overflow-x-auto rounded-[var(--radius-label)] border border-line bg-label lg:block">
          <table className="w-full min-w-[44rem] border-collapse text-sm">
            <thead className="bg-ground text-xs text-ink-3">
              <tr>
                <th scope="col" className="px-4 py-2.5 text-start font-semibold">فروشگاه</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">قیمت‌های ثبت‌شده</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">موجود</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">قطعهٔ مختلف</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">اصل / کپی اعلام‌شده</th>
                <th scope="col" className="px-3 py-2.5 text-start font-semibold">ارسال رایگان</th>
                <th scope="col" className="px-4 py-2.5 text-start font-semibold">آخرین به‌روزرسانی</th>
              </tr>
            </thead>
            <tbody>
              {shops.map((s) => (
                <tr key={s.shop} className="border-t border-line">
                  <td className="px-4 py-3">
                    <Link href={`/search?shop=${s.shop}&in_stock=1`} className="inline-flex min-h-11 items-center font-bold text-ink transition-colors duration-150 hover:text-brand sm:min-h-0">
                      {SHOP_NAMES[s.shop] ?? s.shop}
                    </Link>
                    <div className="ltr text-start text-xs text-ink-3">{SITES[s.shop]}</div>
                  </td>
                  <td className="px-3 py-3">
                    <div className="num font-bold text-ink">{formatNumber(s.offers)}</div>
                    <div className="mt-1 h-1.5 w-28 overflow-hidden rounded-full bg-ground">
                      <div className="h-full rounded-full bg-brand" style={{ width: `${(s.offers / max) * 100}%` }} />
                    </div>
                  </td>
                  <td className="num px-3 py-3 text-ink-2">{formatNumber(s.in_stock)}</td>
                  <td className="num px-3 py-3 text-ink-2">{formatNumber(s.parts)}</td>
                  <td className="px-3 py-3">
                    <span className="flex items-center gap-1">
                      <CountPill band="orig" n={s.original} />
                      <CountPill band="copy" n={s.copy} />
                    </span>
                  </td>
                  <td className="px-3 py-3 text-ink-2">
                    {FREE_SHIPPING[s.shop] ? `از ${formatTomanShort(FREE_SHIPPING[s.shop])} تومان` : "اعلام نشده"}
                  </td>
                  <td className="px-4 py-3 text-ink-3">{formatAgo(s.last_crawl)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </main>
    </>
  );
}

function Field({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs text-ink-3">{label}</dt>
      <dd className="num font-bold text-ink">{value}</dd>
    </div>
  );
}

function CountPill({ band, n }: { band: "orig" | "copy"; n: number }) {
  const style = band === "orig" ? "border-orig-line bg-orig-tint text-orig" : "border-copy-line bg-copy-tint text-copy";
  return (
    <span className={`num inline-flex items-center gap-1 rounded-md border px-1.5 text-xs font-bold leading-5 ${style}`}>
      <AuthIcon band={band} className="size-3" />
      {formatNumber(n)}
    </span>
  );
}
