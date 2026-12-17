import Link from "next/link";
import { Check, X } from "lucide-react";

import type { SearchResult } from "@/lib/api";
import { toFaDigits } from "@/lib/format";
import { FORM_NAMES } from "@/lib/labels";

type Params = Record<string, string | undefined>;

/** Filters live in the URL (shareable, back-button safe), rendered as standard toggle chips. */
export function FilterBar({ params, facets }: { params: Params; facets: SearchResult["facets"] }) {
  const href = (patch: Params) => {
    const next = new URLSearchParams();
    for (const [k, v] of Object.entries({ ...params, ...patch })) if (v) next.set(k, v);
    return `/search?${next}`;
  };
  const forms = Object.entries(facets.form ?? {}).filter(([f]) => f !== "unknown").slice(0, 5);
  const packages = Object.entries(facets.package ?? {}).slice(0, 6);
  const active = ["form", "package", "in_stock", "original_only"].filter((k) => params[k]);

  return (
    <div className="flex flex-col gap-2.5" aria-label="پالایش نتایج">
      <div className="-mx-4 flex gap-2 overflow-x-auto px-4 pb-1 [scrollbar-width:none] sm:mx-0 sm:flex-wrap sm:overflow-visible sm:px-0 sm:pb-0">
        <Toggle on={!!params.in_stock} href={href({ in_stock: params.in_stock ? undefined : "1" })}>
          فقط موجود
        </Toggle>
        <Toggle on={!!params.original_only} href={href({ original_only: params.original_only ? undefined : "1" })}>
          فقط اصل
        </Toggle>
        {forms.map(([form, count]) => (
          <Toggle
            key={form}
            on={params.form === form}
            href={href({ form: params.form === form ? undefined : form })}
            count={count}
          >
            {FORM_NAMES[form as keyof typeof FORM_NAMES] ?? form}
          </Toggle>
        ))}
      </div>
      {packages.length > 1 && (
        <div className="-mx-4 flex items-center gap-2 overflow-x-auto px-4 pb-1 [scrollbar-width:none] sm:mx-0 sm:flex-wrap sm:overflow-visible sm:px-0 sm:pb-0">
          <span className="shrink-0 text-xs font-semibold text-ink-3">پکیج</span>
          {packages.map(([pkg, count]) => (
            <Toggle
              key={pkg}
              on={params.package === pkg}
              href={href({ package: params.package === pkg ? undefined : pkg })}
              count={count}
              ltr
            >
              {pkg}
            </Toggle>
          ))}
        </div>
      )}
      {active.length > 0 && (
        <Link
          href={href({ form: undefined, package: undefined, in_stock: undefined, original_only: undefined })}
          className="flex w-fit items-center gap-1 text-sm font-semibold text-link underline-offset-4 hover:underline"
        >
          <X className="size-4" aria-hidden />
          حذف همهٔ فیلترها
        </Link>
      )}
    </div>
  );
}

function Toggle({
  on,
  href,
  children,
  count,
  ltr = false,
}: {
  on: boolean;
  href: string;
  children: React.ReactNode;
  count?: number;
  ltr?: boolean;
}) {
  return (
    <Link
      href={href}
      aria-pressed={on}
      scroll={false}
      className={`flex min-h-10 shrink-0 items-center gap-1.5 rounded-full border px-3.5 text-sm font-semibold transition-colors duration-150 ${
        on ? "border-ink bg-ink text-white" : "border-line-strong bg-label text-ink-2 hover:border-ink hover:text-ink"
      }`}
    >
      {on && <Check className="size-4" aria-hidden />}
      <span className={ltr ? "ltr" : ""}>{children}</span>
      {count != null && (
        <span className={`num text-xs ${on ? "text-shell-muted" : "text-ink-3"}`}>{toFaDigits(count)}</span>
      )}
    </Link>
  );
}
