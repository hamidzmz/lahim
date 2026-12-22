import Link from "next/link";
import { Check } from "lucide-react";

import type { SearchResult } from "@/lib/api";
import { toFaDigits } from "@/lib/format";
import { FORM_NAMES, SHOP_NAMES } from "@/lib/labels";
import { searchHref, type SearchState } from "@/lib/search-url";

/** Facet groups with counts. Each count already reflects every other active filter. */
export function FacetPanel({ state, result, hideStatus = false }: { state: SearchState; result: SearchResult; hideStatus?: boolean }) {
  const f = result.facets;
  const cats = Object.entries(f.category ?? {}).filter(([c]) => c !== "other");
  const forms = Object.entries(f.form ?? {}).filter(([k]) => k !== "unknown");
  const packages = Object.entries(f.package ?? {}).slice(0, 10);
  const shops = Object.entries(f.shop ?? {});

  return (
    <div className="flex flex-col divide-y divide-line [&>section]:py-4 [&>section:first-child]:pt-0">
      {!hideStatus && <Group title="وضعیت">
        <Option on={!!state.in_stock} href={searchHref(state, { in_stock: state.in_stock ? "" : "1" })}>
          فقط موجود
        </Option>
        <Option on={!!state.original_only} href={searchHref(state, { original_only: state.original_only ? "" : "1" })}>
          فقط قطعهٔ اصل
        </Option>
      </Group>}
      {cats.length > 1 || state.category ? (
        <Group title="دسته">
          {cats.slice(0, 12).map(([slug, n]) => (
            <Option
              key={slug}
              on={state.category === slug}
              href={searchHref(state, { category: state.category === slug ? "" : slug })}
              count={n}
            >
              {result.category_names[slug] ?? slug}
            </Option>
          ))}
        </Group>
      ) : null}
      {forms.length > 1 || state.form ? (
        <Group title="نوع">
          {forms.map(([form, n]) => (
            <Option key={form} on={state.form === form} href={searchHref(state, { form: state.form === form ? "" : form })} count={n}>
              {FORM_NAMES[form as keyof typeof FORM_NAMES] ?? form}
            </Option>
          ))}
        </Group>
      ) : null}
      {packages.length > 1 || state.package ? (
        <Group title="پکیج">
          {packages.map(([pkg, n]) => (
            <Option key={pkg} on={state.package === pkg} href={searchHref(state, { package: state.package === pkg ? "" : pkg })} count={n} ltr>
              {pkg}
            </Option>
          ))}
        </Group>
      ) : null}
      {shops.length > 1 || state.shop ? (
        <Group title="فروشگاه (تعداد موجود)">
          {shops.map(([shop, n]) => (
            <Option key={shop} on={state.shop === shop} href={searchHref(state, { shop: state.shop === shop ? "" : shop })} count={n}>
              {SHOP_NAMES[shop] ?? shop}
            </Option>
          ))}
        </Group>
      ) : null}
    </div>
  );
}

function Group({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section>
      <h2 className="mb-1 px-1 text-sm font-extrabold text-ink">{title}</h2>
      <ul className="flex flex-col">{children}</ul>
    </section>
  );
}

function Option({
  on,
  href,
  count,
  ltr = false,
  children,
}: {
  on: boolean;
  href: string;
  count?: number;
  ltr?: boolean;
  children: React.ReactNode;
}) {
  return (
    <li>
      <Link
        href={href}
        scroll={false}
        aria-pressed={on}
        className={`flex min-h-10 items-center gap-2.5 rounded-md px-2 text-sm transition-colors duration-150 ${
          on ? "bg-brand-soft font-bold text-brand" : "text-ink-2 hover:bg-ground hover:text-ink"
        }`}
      >
        <span
          className={`flex size-4 shrink-0 items-center justify-center rounded-[3px] border ${on ? "border-brand bg-brand" : "border-line-strong bg-label"}`}
          aria-hidden
        >
          {on && <Check className="size-3 text-white" strokeWidth={3} />}
        </span>
        <span className={`min-w-0 flex-1 truncate ${ltr ? "ltr text-start" : ""}`} title={typeof children === "string" ? children : undefined}>
          {children}
        </span>
        {count != null && <span className={`num text-xs ${on ? "text-brand" : "text-ink-3"}`}>{toFaDigits(count)}</span>}
      </Link>
    </li>
  );
}
