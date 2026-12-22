import Link from "next/link";

import { getCategories, getStats } from "@/lib/api";
import { formatDate, formatNumber, toFaDigits } from "@/lib/format";
import { SHOP_NAMES } from "@/lib/labels";

export async function SiteFooter() {
  const [categories, stats] = await Promise.all([
    getCategories().catch(() => []),
    getStats().catch(() => null),
  ]);
  return (
    <footer className="mt-12 border-t border-line bg-label">
      <div className="mx-auto grid max-w-[1360px] grid-cols-2 gap-x-6 gap-y-8 px-4 py-10 sm:px-5 md:grid-cols-4 md:gap-x-8">
        <div className="col-span-2 md:col-span-1">
          <div className="text-lg font-black text-ink">لحیم</div>
          <p className="mt-2 text-sm leading-7 text-ink-2">
            جست‌وجو و مقایسهٔ قیمت قطعات الکترونیکی؛ برای هر قطعه یک صفحه، با قیمت هر عدد و اصل و کپی جدا از هم.
          </p>
          {stats && (
            <p className="mt-3 text-xs leading-6 text-ink-3">
              <span className="num">{formatNumber(stats.offers)}</span> قیمت از {toFaDigits(stats.shops)} فروشگاه، به‌روزشده در{" "}
              {formatDate(stats.last_crawl)}
            </p>
          )}
        </div>
        <FooterCol title="دسته‌ها">
          {categories
            .filter((c) => !["other", "accessory", "ic"].includes(c.slug))
            .slice(0, 7)
            .map((c) => (
              <FooterLink key={c.slug} href={`/search?category=${c.slug}`}>
                {c.name}
              </FooterLink>
            ))}
        </FooterCol>
        <FooterCol title="فروشگاه‌ها">
          {Object.entries(SHOP_NAMES).map(([slug, name]) => (
            <FooterLink key={slug} href={`/search?shop=${slug}`}>
              {name}
            </FooterLink>
          ))}
        </FooterCol>
        <FooterCol title="لحیم">
          <FooterLink href="/how">روش گروه‌بندی و مقایسه با ترب</FooterLink>
          <FooterLink href="/list">لیست قطعات و ارزان‌ترین خرید</FooterLink>
          <FooterLink href="/shops">فروشگاه‌ها</FooterLink>
        </FooterCol>
      </div>
    </footer>
  );
}

function FooterCol({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <nav aria-label={title}>
      <div className="text-sm font-bold text-ink">{title}</div>
      <ul className="mt-2 space-y-1">{children}</ul>
    </nav>
  );
}

function FooterLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <li>
      <Link href={href} className="inline-flex min-h-11 min-w-11 items-center text-sm leading-6 sm:min-h-9 text-ink-2 transition-colors duration-150 hover:text-brand">
        {children}
      </Link>
    </li>
  );
}
