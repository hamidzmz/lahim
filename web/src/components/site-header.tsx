import Link from "next/link";
import { ChevronDown, Store } from "lucide-react";

import { getCategories } from "@/lib/api";
import { toFaDigits } from "@/lib/format";
import { ListBadge } from "./list-badge";
import { SearchBox } from "./search-box";

/** Slate shell: wordmark, search (the main job), category menu, shops, my list. */
export async function SiteHeader({ query = "", compact = false }: { query?: string; compact?: boolean }) {
  const categories = await getCategories().catch(() => []);
  return (
    <header className="sticky top-0 z-30 bg-shell text-shell-ink shadow-[0_1px_0_rgb(255_255_255/0.06)]">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-x-3 gap-y-2 px-4 py-2.5 lg:flex-nowrap">
        <Link href="/" className="flex shrink-0 items-center gap-2 rounded-md py-1" aria-label="لحیم، صفحهٔ اصلی">
          <Mark />
          <span className="text-xl font-black tracking-tight">لحیم</span>
        </Link>

        {categories.length > 0 && (
          <details className="group relative hidden lg:block">
            <summary className="flex min-h-11 cursor-pointer list-none items-center gap-1 rounded-[var(--radius-control)] px-3 text-sm font-semibold hover:bg-shell-2 [&::-webkit-details-marker]:hidden">
              دسته‌بندی قطعات
              <ChevronDown className="size-4 transition-transform group-open:rotate-180" aria-hidden />
            </summary>
            <div className="absolute start-0 top-full z-40 mt-2 grid w-[34rem] grid-cols-2 gap-x-2 rounded-[var(--radius-label)] border border-line bg-label p-2 text-ink shadow-[0_16px_40px_-16px_rgb(17_24_39/0.45)]">
              {categories
                .filter((c) => !["other", "accessory"].includes(c.slug))
                .map((c) => (
                  <Link
                    key={c.slug}
                    href={`/search?category=${c.slug}`}
                    className="flex items-center justify-between rounded-md px-3 py-2 text-sm hover:bg-ground"
                  >
                    <span className="font-semibold">{c.name}</span>
                    <span className="num text-xs text-ink-3">{toFaDigits(c.in_stock)}</span>
                  </Link>
                ))}
            </div>
          </details>
        )}

        {!compact && (
          <div className="order-last w-full lg:order-none lg:flex-1">
            <SearchBox query={query} />
          </div>
        )}

        <nav className={`flex shrink-0 items-center gap-1 ${compact ? "ms-auto" : "ms-auto lg:ms-0"}`} aria-label="ابزارها">
          <Link
            href="/shops"
            className="hidden min-h-11 items-center gap-1.5 rounded-[var(--radius-control)] px-3 text-sm font-semibold hover:bg-shell-2 md:flex"
          >
            <Store className="size-[18px]" aria-hidden />
            فروشگاه‌ها
          </Link>
          <ListBadge />
        </nav>
      </div>
    </header>
  );
}

/** A solder pad with its joint: two exact shapes, no illustration. */
function Mark() {
  return (
    <svg viewBox="0 0 24 24" className="size-7" aria-hidden>
      <rect x="2" y="2" width="20" height="20" rx="4" fill="#f9fafb" />
      <circle cx="12" cy="12" r="5.5" fill="#111827" />
      <circle cx="12" cy="12" r="2.2" fill="#f9fafb" />
    </svg>
  );
}
