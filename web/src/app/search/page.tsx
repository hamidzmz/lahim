import type { Metadata } from "next";
import Link from "next/link";

import { FilterBar } from "@/components/filter-bar";
import { PartRow } from "@/components/part-row";
import { SiteHeader } from "@/components/site-header";
import { searchParts } from "@/lib/api";
import { toFaDigits } from "@/lib/format";

type Search = Promise<Record<string, string | undefined>>;

export async function generateMetadata({ searchParams }: { searchParams: Search }): Promise<Metadata> {
  const { q = "" } = await searchParams;
  return { title: q ? `«${q}»` : "جست‌وجو" };
}

export default async function SearchPage({ searchParams }: { searchParams: Search }) {
  const params = await searchParams;
  const q = (params.q ?? "").trim();
  const filters = {
    q,
    form: params.form,
    package: params.package,
    in_stock: params.in_stock,
    original_only: params.original_only,
  };
  const result = q
    ? await searchParts({
        q,
        form: params.form,
        package: params.package,
        in_stock: !!params.in_stock,
        original_only: !!params.original_only,
      })
    : null;

  return (
    <>
      <SiteHeader query={q} />
      <main id="main" className="mx-auto max-w-6xl px-4 pb-16 pt-5">
        {!result ? (
          <p className="text-ink-2">برای شروع، شمارهٔ قطعه را بنویسید.</p>
        ) : (
          <>
            <div className="mb-4 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
              <h1 className="text-lg font-bold text-ink">
                نتایج «<span className="ltr">{q}</span>»
              </h1>
              <p className="text-sm text-ink-3">
                {result.total ? `${toFaDigits(result.total)} قطعه` : "قطعه‌ای پیدا نشد"}
              </p>
            </div>
            {result.total > 0 || Object.values(filters).some(Boolean) ? (
              <FilterBar params={filters} facets={result.facets} />
            ) : null}
            {result.results.length > 0 ? (
              <ol className="mt-4 flex flex-col gap-2.5" aria-label="قطعه‌ها">
                {result.results.map((hit) => (
                  <PartRow key={hit.part_key} hit={hit} />
                ))}
              </ol>
            ) : (
              <EmptyResult q={q} filtered={!!(params.form || params.package || params.in_stock || params.original_only)} />
            )}
          </>
        )}
      </main>
    </>
  );
}

function EmptyResult({ q, filtered }: { q: string; filtered: boolean }) {
  return (
    <div className="mt-6 rounded-[var(--radius-label)] bg-label p-5 ring-1 ring-line">
      <h2 className="font-bold text-ink">برای «<span className="ltr">{q}</span>» چیزی در فروشگاه‌ها پیدا نکردیم.</h2>
      <ul className="mt-2 list-disc ps-5 text-sm text-ink-2">
        {filtered && (
          <li>
            فیلترها را بردارید:{" "}
            <Link className="font-semibold text-ink underline underline-offset-4" href={`/search?q=${encodeURIComponent(q)}`}>
              همهٔ نتایج
            </Link>
          </li>
        )}
        <li>شمارهٔ قطعه را بدون پسوند بنویسید؛ مثلاً ATMEGA328P به‌جای ATMEGA328P-PU-TR.</li>
        <li>برای قطعات پسیو مقدار را بنویسید؛ مثلاً «خازن ۱۰۰ نانو».</li>
      </ul>
    </div>
  );
}
