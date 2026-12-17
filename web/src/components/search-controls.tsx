"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowDownWideNarrow, SlidersHorizontal, X } from "lucide-react";

import { toFaDigits } from "@/lib/format";
import { searchHref, type SearchState } from "@/lib/search-url";

export function SortSelect({ state }: { state: SearchState }) {
  const router = useRouter();
  return (
    <label className="flex items-center gap-2 text-sm text-ink-2">
      <ArrowDownWideNarrow className="hidden size-4 sm:block" aria-hidden />
      <span className="sr-only sm:not-sr-only">مرتب‌سازی</span>
      <select
        value={state.sort ?? (state.q ? "relevance" : "shops")}
        onChange={(e) => router.push(searchHref(state, { sort: e.target.value }), { scroll: false })}
        className="min-h-10 max-w-[7.25rem] rounded-[var(--radius-control)] border border-line-strong bg-label px-1.5 text-sm font-semibold text-ink sm:max-w-none sm:px-2"
      >
        {state.q && <option value="relevance">مرتبط‌ترین</option>}
        <option value="shops">بیشترین فروشگاه</option>
        <option value="price">ارزان‌ترین</option>
      </select>
    </label>
  );
}

/** Phone: the facet panel in a bottom sheet behind one button. */
export function FilterSheet({ active, children }: { active: number; children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (!open) return;
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = prev;
      window.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="flex min-h-10 items-center gap-1.5 rounded-[var(--radius-control)] border border-line-strong bg-label px-2.5 text-sm font-bold text-ink lg:hidden"
      >
        <SlidersHorizontal className="size-4" aria-hidden />
        <span className="sr-only sm:not-sr-only">فیلترها</span>
        {active > 0 && (
          <span className="num rounded-full bg-ink px-1.5 text-xs leading-5 text-white">{toFaDigits(active)}</span>
        )}
      </button>
      {open && (
        <div className="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" aria-label="فیلترها">
          <button type="button" aria-label="بستن" className="absolute inset-0 bg-black/40" onClick={() => setOpen(false)} />
          <div className="absolute inset-x-0 bottom-0 flex max-h-[85dvh] flex-col rounded-t-2xl bg-label shadow-[0_-12px_40px_-12px_rgb(0_0_0/0.4)] motion-safe:animate-[sheet-in_220ms_cubic-bezier(0.16,1,0.3,1)]">
            <div className="flex items-center justify-between border-b border-line px-4 py-3">
              <span className="font-bold">فیلترها</span>
              <button type="button" onClick={() => setOpen(false)} className="flex size-10 items-center justify-center rounded-md hover:bg-ground" aria-label="بستن">
                <X className="size-5" aria-hidden />
              </button>
            </div>
            <div className="overflow-y-auto px-4 py-4" onClick={(e) => (e.target as HTMLElement).closest("a") && setOpen(false)}>
              {children}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
