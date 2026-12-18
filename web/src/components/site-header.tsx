import Link from "next/link";
import { ChevronDown, Store, BookOpenText } from "lucide-react";

import { getCategories } from "@/lib/api";
import { toFaDigits } from "@/lib/format";
import { ListBadge } from "./list-badge";
import { SearchBox } from "./search-box";

const HIDDEN = ["other", "accessory"];

/** White workspace bar: brand, search (the main job), tools; below it a scrolling strip of categories. */
export async function SiteHeader({ query = "", compact = false }: { query?: string; compact?: boolean }) {
  const categories = (await getCategories().catch(() => [])).filter((c) => !HIDDEN.includes(c.slug));
  return (
    <header className="sticky top-0 z-30 border-b border-line bg-label/95 backdrop-blur supports-[backdrop-filter]:bg-label/90">
      <div className="mx-auto flex max-w-[1360px] items-center gap-x-2 px-3 py-2 sm:gap-x-4 sm:px-5 sm:py-2.5">
        <Link href="/" className="flex shrink-0 items-center gap-2.5 rounded-xl py-0.5" aria-label="لحیم، صفحهٔ اصلی">
          <Mark />
          <span className="leading-tight">
            <span className="block text-xl font-black tracking-tight text-ink">لحیم</span>
            <span className="hidden text-xs text-ink-3 lg:block">مقایسهٔ قیمت قطعات الکترونیکی</span>
          </span>
        </Link>

        {!compact && (
          <div className="min-w-0 flex-1 lg:mx-4 lg:max-w-3xl">
            <SearchBox query={query} />
          </div>
        )}

        <nav className="ms-auto flex shrink-0 items-center gap-1" aria-label="ابزارها">
          <Link href="/shops" className="hidden min-h-11 items-center gap-1.5 rounded-[var(--radius-control)] px-3 text-sm font-semibold text-ink-2 transition-colors duration-150 hover:bg-ground hover:text-ink md:flex">
            <Store className="size-[18px]" aria-hidden />
            فروشگاه‌ها
          </Link>
          <Link href="/how" className="hidden min-h-11 items-center gap-1.5 rounded-[var(--radius-control)] px-3 text-sm font-semibold text-ink-2 transition-colors duration-150 hover:bg-ground hover:text-ink lg:flex">
            <BookOpenText className="size-[18px]" aria-hidden />
            روش کار
          </Link>
          <ListBadge />
        </nav>
      </div>

      {categories.length > 0 && (
        <div className="hidden border-t border-line bg-ground/60 lg:block">
          <div className="mx-auto flex max-w-[1360px] items-center gap-1 px-5">
            <details className="group relative">
              <summary className="flex min-h-10 cursor-pointer list-none items-center gap-1.5 rounded-lg px-3 text-sm font-bold text-brand hover:bg-brand-soft [&::-webkit-details-marker]:hidden">
                همهٔ دسته‌ها
                <ChevronDown className="size-4 transition-transform group-open:rotate-180" aria-hidden />
              </summary>
              <div className="absolute start-0 top-full z-40 mt-1 grid w-[36rem] grid-cols-2 gap-x-2 rounded-[var(--radius-label)] border border-line bg-label p-2 text-ink shadow-[0_16px_40px_-16px_rgb(27_41_59/0.35)]">
                {categories.map((c) => (
                  <Link key={c.slug} href={`/search?category=${c.slug}`} className="flex items-center justify-between rounded-lg px-3 py-2 text-sm hover:bg-ground">
                    <span className="font-semibold">{c.name}</span>
                    <span className="num text-xs text-ink-3">{toFaDigits(c.in_stock)}</span>
                  </Link>
                ))}
              </div>
            </details>
            <span className="mx-1 h-4 w-px bg-line-strong/60" aria-hidden />
            <ul className="flex min-w-0 flex-1 items-center gap-0.5 overflow-x-auto py-0.5 [scrollbar-width:none]">
              {categories.slice(0, 12).map((c) => (
                <li key={c.slug} className="shrink-0">
                  <Link href={`/search?category=${c.slug}`} className="flex min-h-10 items-center rounded-lg px-2.5 text-sm text-ink-2 transition-colors duration-150 hover:bg-label hover:text-ink">
                    {c.name}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </header>
  );
}

/** A solder pad with its joint: two exact shapes, no illustration. */
function Mark() {
  return (
    <svg viewBox="0 0 40 40" className="size-10" aria-hidden>
      <rect width="40" height="40" rx="12" fill="#eff4ff" />
      <circle cx="20" cy="20" r="10" fill="#1d4ed8" />
      <circle cx="20" cy="20" r="4" fill="#eff4ff" />
      <path d="M20 4v6M20 30v6" stroke="#1d4ed8" strokeWidth="2.4" strokeLinecap="round" />
    </svg>
  );
}
