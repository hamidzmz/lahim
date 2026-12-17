import Link from "next/link";
import { ListChecks, Search } from "lucide-react";

/** Slate shell: wordmark, search (the main job), the BOM tool. */
export function SiteHeader({ query = "", compact = false }: { query?: string; compact?: boolean }) {
  return (
    <header className="sticky top-0 z-30 bg-shell text-shell-ink shadow-[0_1px_0_rgb(255_255_255/0.06)]">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-4 gap-y-2 px-4 py-2.5 sm:flex-nowrap">
        <Link href="/" className="flex shrink-0 items-center gap-2 rounded-md py-1" aria-label="لحیم، صفحهٔ اصلی">
          <Mark />
          <span className="text-xl font-black tracking-tight">لحیم</span>
        </Link>
        {!compact && <SearchForm query={query} />}
        <nav className="ms-auto flex shrink-0 items-center sm:ms-0" aria-label="ابزارها">
          <Link
            href="/bom"
            className="flex min-h-11 items-center gap-1.5 rounded-[var(--radius-control)] px-3 text-sm font-semibold text-shell-ink transition-colors duration-150 hover:bg-shell-2"
          >
            <ListChecks className="size-[18px]" aria-hidden />
            لیست قطعات
          </Link>
        </nav>
      </div>
    </header>
  );
}

export function SearchForm({ query = "", size = "md" }: { query?: string; size?: "md" | "lg" }) {
  const big = size === "lg";
  return (
    <form action="/search" role="search" className="order-last w-full sm:order-none sm:flex-1">
      <label htmlFor={big ? "q-hero" : "q"} className="sr-only">
        شمارهٔ قطعه یا نام آن
      </label>
      <div
        className={`flex items-stretch overflow-hidden rounded-[var(--radius-control)] bg-white ring-1 ring-line-strong focus-within:ring-2 focus-within:ring-link ${big ? "h-14" : "h-11"}`}
      >
        <input
          id={big ? "q-hero" : "q"}
          name="q"
          defaultValue={query}
          required
          autoComplete="off"
          spellCheck={false}
          enterKeyHint="search"
          placeholder={big ? "شمارهٔ قطعه، مثل IRF3205 یا «مقاومت ۱۰ کیلو»" : "شمارهٔ قطعه، مثل IRF3205"}
          className={`min-w-0 flex-1 bg-transparent px-3 text-ink outline-none ${big ? "text-lg" : "text-base"}`}
        />
        <button
          type="submit"
          className="flex items-center gap-1.5 bg-ink px-4 font-bold text-white transition-colors duration-150 hover:bg-shell-2 active:bg-black"
        >
          <Search className="size-[18px]" aria-hidden />
          <span className={big ? "" : "sr-only sm:not-sr-only"}>جست‌وجو</span>
        </button>
      </div>
    </form>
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
