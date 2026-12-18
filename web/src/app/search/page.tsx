import type { Metadata } from "next";
import Link from "next/link";
import { ChevronLeft, ChevronRight, X } from "lucide-react";

import { LatinText } from "@/components/latin-text";
import { FacetPanel } from "@/components/facet-panel";
import { PartRow } from "@/components/part-row";
import { FilterSheet, SortSelect } from "@/components/search-controls";
import { SiteHeader } from "@/components/site-header";
import { PAGE_SIZE, searchParts, type SearchResult } from "@/lib/api";
import { toFaDigits } from "@/lib/format";
import { FORM_NAMES, SHOP_NAMES } from "@/lib/labels";
import { pickState, searchHref, type SearchState } from "@/lib/search-url";

type Search = Promise<Record<string, string | string[] | undefined>>;

export async function generateMetadata({ searchParams }: { searchParams: Search }): Promise<Metadata> {
  const s = pickState(await searchParams);
  return { title: s.q ? `«${s.q}»` : "قطعات" };
}

export default async function SearchPage({ searchParams }: { searchParams: Search }) {
  const state = pickState(await searchParams);
  const page = Math.max(1, Number(state.page ?? 1) || 1);
  const result = await searchParts({
    q: state.q ?? "",
    category: state.category,
    form: state.form,
    package: state.package,
    shop: state.shop,
    sort: state.sort,
    page,
    in_stock: !!state.in_stock,
    original_only: !!state.original_only,
  });
  const chips = activeChips(state, result);
  const title = state.q
    ? `نتایج «${state.q}»`
    : state.category
      ? result.category_names[state.category] ?? "قطعات"
      : "همهٔ قطعات";

  return (
    <>
      <SiteHeader query={state.q} />
      <main id="main" className="mx-auto max-w-[1360px] px-4 pb-10 pt-3 sm:px-5 sm:pt-6">
        <div className="grid gap-5 lg:grid-cols-[16rem_minmax(0,1fr)]">
          <aside className="hidden lg:block" aria-label="پالایش نتایج">
            <div className="sticky top-20 max-h-[calc(100dvh-6rem)] overflow-y-auto pe-1">
              <div className="rounded-[var(--radius-label)] border border-line bg-label p-4"><FacetPanel state={state} result={result} hideStatus /></div>
            </div>
          </aside>

          <div className="min-w-0">
            <div className="flex flex-wrap items-end justify-between gap-x-3 gap-y-2">
              <div className="flex min-w-0 basis-full items-baseline gap-2 sm:block sm:basis-0 sm:flex-1">
                <h1 className="min-w-0 truncate text-base font-black text-ink sm:text-2xl" dir="auto" title={state.q ? `نتایج «${state.q}»` : title}>
                  {/* Phones: the query alone ("«lm2596»") so it is never cut; wider screens: "نتایج «…»". */}
                  {state.q ? (
                    <>
                      <span className="hidden sm:inline">نتایج </span>«{state.q}»
                    </>
                  ) : (
                    title
                  )}
                </h1>
                <p className="shrink-0 text-xs text-ink-3 sm:mt-0.5 sm:text-sm">
                  {result.total ? `${toFaDigits(result.total)} قطعه از ${toFaDigits(Object.keys(result.facets.shop ?? {}).length || 7)} فروشگاه` : "قطعه‌ای پیدا نشد"}
                </p>
              </div>
              <div className="flex w-full shrink-0 items-center justify-between gap-1.5 sm:w-auto sm:justify-start sm:gap-2">
                <FilterSheet active={chips.length}>
                  <FacetPanel state={state} result={result} />
                </FilterSheet>
                <SortSelect state={state} />
              </div>
            </div>

            <div className="mt-4 hidden flex-wrap items-center gap-3 rounded-[var(--radius-label)] border border-line bg-label p-2.5 sm:flex">
              <div className="flex gap-0.5 rounded-[10px] bg-track p-1" role="group" aria-label="وضعیت قطعه">
                {[
                  { label: "همه", on: !state.in_stock && !state.original_only, patch: { in_stock: "", original_only: "" } },
                  { label: "فقط موجود", on: !!state.in_stock && !state.original_only, patch: { in_stock: "1", original_only: "" } },
                  { label: "فقط اصل", on: !!state.original_only, patch: { in_stock: state.in_stock ? "1" : "", original_only: "1" } },
                ].map((o) => (
                  <Link
                    key={o.label}
                    href={searchHref(state, { ...o.patch, page: "" })}
                    scroll={false}
                    aria-pressed={o.on}
                    className={`flex min-h-9 items-center rounded-lg px-3.5 text-sm font-semibold transition-colors duration-150 ${
                      o.on ? "bg-white text-brand shadow-[0_1px_3px_rgb(38_54_68/0.1)]" : "text-ink-3 hover:text-ink"
                    }`}
                  >
                    {o.label}
                  </Link>
                ))}
              </div>
              <p className="ms-auto text-xs text-ink-3">قیمت‌ها برای هر عدد و به تومان؛ اصل، کپی و نامشخص جدا</p>
            </div>

            {chips.length > 0 && (
              <div className="mt-3 flex flex-wrap items-center gap-2">
                {chips.map((c) => (
                  <Link
                    key={c.key}
                    href={searchHref(state, { [c.key]: "" })}
                    scroll={false}
                    className="flex min-h-11 sm:min-h-9 items-center gap-1.5 rounded-full border border-brand-line bg-brand-soft ps-3 pe-2 text-sm font-semibold text-brand hover:bg-brand-line"
                    aria-label={`حذف فیلتر ${c.label}`}
                  >
                    <span className={c.ltr ? "ltr" : ""}>{c.label}</span>
                    <X className="size-4" aria-hidden />
                  </Link>
                ))}
                <Link
                  href={searchHref({ q: state.q, sort: state.sort })}
                  className="text-sm font-semibold text-ink-2 underline decoration-line-strong underline-offset-4 hover:text-ink"
                >
                  حذف همه
                </Link>
              </div>
            )}

            {result.results.length > 0 ? (
              <>
                <p className="mt-2.5 text-xs text-ink-3 sm:hidden">قیمت‌ها برای هر عدد و به تومان</p>
                <ol className="mt-1.5 flex flex-col gap-2 sm:mt-4 sm:gap-2.5" aria-label="قطعه‌ها">
                  {result.results.map((hit) => (
                    <PartRow key={hit.part_key} hit={hit} from={searchHref(state)} />
                  ))}
                </ol>
                <Pagination state={state} page={page} total={result.total} />
              </>
            ) : (
              <EmptyResult state={state} filtered={chips.length > 0} />
            )}
          </div>
        </div>
      </main>
    </>
  );
}

function activeChips(state: SearchState, result: SearchResult) {
  const chips: { key: keyof SearchState; label: string; ltr?: boolean }[] = [];
  if (state.in_stock) chips.push({ key: "in_stock", label: "فقط موجود" });
  if (state.original_only) chips.push({ key: "original_only", label: "فقط اصل" });
  if (state.category && state.q) chips.push({ key: "category", label: result.category_names[state.category] ?? state.category });
  if (state.form) chips.push({ key: "form", label: FORM_NAMES[state.form as keyof typeof FORM_NAMES] ?? state.form });
  if (state.package) chips.push({ key: "package", label: state.package, ltr: true });
  if (state.shop) chips.push({ key: "shop", label: SHOP_NAMES[state.shop] ?? state.shop });
  return chips;
}

function Pagination({ state, page, total }: { state: SearchState; page: number; total: number }) {
  const pages = Math.ceil(total / PAGE_SIZE);
  if (pages <= 1) return null;
  const nums = Array.from(new Set([1, page - 1, page, page + 1, pages].filter((n) => n >= 1 && n <= pages))).sort((a, b) => a - b);
  const link = (n: number) => searchHref(state, { page: n > 1 ? String(n) : "" });
  return (
    <nav className="mt-6 flex items-center justify-center gap-1.5" aria-label="صفحه‌ها">
      {page > 1 && (
        <Link href={link(page - 1)} className="flex size-11 sm:size-10 items-center justify-center rounded-lg border border-line-strong bg-label hover:border-brand" aria-label="صفحهٔ قبل">
          <ChevronRight className="size-4" aria-hidden />
        </Link>
      )}
      {nums.map((n, i) => (
        <span key={n} className="flex items-center gap-1.5">
          {i > 0 && n - nums[i - 1] > 1 && <span className="text-ink-3">…</span>}
          <Link
            href={link(n)}
            aria-current={n === page ? "page" : undefined}
            className={`num flex size-11 sm:size-10 items-center justify-center rounded-lg border text-sm font-bold ${
              n === page ? "border-brand bg-brand text-white" : "border-line bg-label text-ink-2 hover:border-brand"
            }`}
          >
            {toFaDigits(n)}
          </Link>
        </span>
      ))}
      {page < pages && (
        <Link href={link(page + 1)} className="flex size-11 sm:size-10 items-center justify-center rounded-lg border border-line-strong bg-label hover:border-brand" aria-label="صفحهٔ بعد">
          <ChevronLeft className="size-4" aria-hidden />
        </Link>
      )}
    </nav>
  );
}

function EmptyResult({ state, filtered }: { state: SearchState; filtered: boolean }) {
  return (
    <div className="mt-6 rounded-[var(--radius-label)] border border-line bg-label p-5">
      <h2 className="font-bold text-ink">
        {state.q ? (
          <>
            برای «<span dir="auto">{state.q}</span>» چیزی در فروشگاه‌ها پیدا نکردیم.
          </>
        ) : (
          "با این فیلترها قطعه‌ای نیست."
        )}
      </h2>
      <ul className="mt-2 list-disc ps-5 text-sm leading-7 text-ink-2">
        {filtered && (
          <li>
            فیلترها را بردارید:{" "}
            <Link className="font-semibold text-ink underline underline-offset-4" href={searchHref({ q: state.q })}>
              همهٔ نتایج
            </Link>
          </li>
        )}
        <li>
          <LatinText>شمارهٔ قطعه را بدون پسوند بنویسید؛ مثلاً ATMEGA328P به‌جای ATMEGA328P-PU-TR.</LatinText>
        </li>
        <li>برای قطعات پسیو مقدار را بنویسید؛ مثلاً «خازن ۱۰۰ نانو».</li>
      </ul>
    </div>
  );
}
