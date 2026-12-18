"use client";

import { useEffect, useId, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { CornerDownLeft, LayoutGrid, Search } from "lucide-react";

import { partHref, suggest, type Suggestions } from "@/lib/api";
import { formatToman, toFaDigits } from "@/lib/format";
import { describePart } from "@/lib/labels";
import { PartImage } from "./part-image";

/**
 * Search with live suggestions (ARIA combobox). Part-number prefixes match as you type; Enter on a
 * suggestion opens the part, Enter on the text runs the full search. "/" focuses the box from anywhere.
 */
export function SearchBox({ query = "", size = "md" }: { query?: string; size?: "md" | "lg" }) {
  const router = useRouter();
  const id = useId();
  const inputRef = useRef<HTMLInputElement>(null);
  const [value, setValue] = useState(query);
  const [data, setData] = useState<Suggestions | null>(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const big = size === "lg";

  useEffect(() => setValue(query), [query]);

  useEffect(() => {
    const q = value.trim();
    if (q.length < 2) {
      setData(null);
      return;
    }
    const ctrl = new AbortController();
    const timer = setTimeout(() => {
      suggest(q, ctrl.signal)
        .then((d) => {
          setData(d);
          setActive(-1);
        })
        .catch(() => {});
    }, 140);
    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, [value]);

  useEffect(() => {
    if (big) return; // the hero box on the home page does not steal the shortcut from the header box
    const onKey = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement;
      if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName)) {
        e.preventDefault();
        inputRef.current?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [big]);

  const items = [
    ...(data?.parts ?? []).map((p) => ({ kind: "part" as const, href: partHref(p.part_key), part: p })),
    ...(data?.categories ?? []).map((c) => ({
      kind: "category" as const,
      href: `/search?category=${c.slug}`,
      category: c,
    })),
  ];
  const show = open && items.length > 0;

  function go(href: string) {
    setOpen(false);
    router.push(href);
  }

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (show && active >= 0) return go(items[active].href);
    const q = value.trim();
    if (q) go(`/search?q=${encodeURIComponent(q)}`);
  }

  function onKeyDown(e: React.KeyboardEvent) {
    if (!show) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActive((a) => (a + 1) % items.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((a) => (a <= 0 ? items.length - 1 : a - 1));
    } else if (e.key === "Escape") {
      setOpen(false);
    }
  }

  return (
    <form onSubmit={submit} role="search" className="relative w-full">
      <label htmlFor={id} className="sr-only">
        شمارهٔ قطعه یا نام آن
      </label>
      <div
        className={`flex items-stretch overflow-hidden rounded-xl bg-white ring-1 ring-line-strong transition-shadow focus-within:ring-2 focus-within:ring-brand focus-within:shadow-[0_0_0_4px_rgb(29_78_216/0.12)] ${big ? "h-14" : "h-11"}`}
      >
        <Search className={`ms-3 shrink-0 self-center text-ink-3 ${big ? "size-5" : "size-[18px]"}`} aria-hidden />
        <input
          ref={inputRef}
          id={id}
          name="q"
          value={value}
          onChange={(e) => {
            setValue(e.target.value);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 120)}
          onKeyDown={onKeyDown}
          role="combobox"
          aria-expanded={show}
          aria-controls={`${id}-list`}
          aria-activedescendant={active >= 0 ? `${id}-opt-${active}` : undefined}
          aria-autocomplete="list"
          autoComplete="off"
          spellCheck={false}
          enterKeyHint="search"
          placeholder={big ? "شمارهٔ قطعه، مثل IRF3205 یا «مقاومت ۱۰ کیلو»" : "شمارهٔ قطعه"}
          className={`min-w-0 flex-1 bg-transparent px-2.5 text-ink outline-none ${big ? "text-lg" : "text-base"}`}
        />
        {!big && (
          <kbd className="me-2 hidden self-center rounded border border-line px-1.5 text-xs text-ink-3 lg:block" aria-hidden>
            /
          </kbd>
        )}
        <button
          type="submit"
          className="flex items-center gap-1.5 bg-brand max-sm:min-w-14 sm:m-1 sm:rounded-[9px] bg-brand px-4 font-bold text-white transition-colors duration-150 hover:bg-brand-dark"
        >
          <span className={big ? "" : "sr-only sm:not-sr-only"}>جست‌وجو</span>
          {!big && <Search className="size-[18px] sm:hidden" aria-hidden />}
        </button>
      </div>

      {show && (
        <ul
          id={`${id}-list`}
          role="listbox"
          className="absolute inset-x-0 top-full z-40 mt-1.5 max-h-[70vh] overflow-auto rounded-[var(--radius-label)] border border-line bg-label py-1.5 text-ink shadow-[0_16px_40px_-16px_rgb(27_41_59/0.35)]"
        >
          {items.map((item, i) => (
            <li
              key={item.href}
              id={`${id}-opt-${i}`}
              role="option"
              aria-selected={i === active}
              onMouseDown={(e) => {
                e.preventDefault();
                go(item.href);
              }}
              onMouseEnter={() => setActive(i)}
              className={`flex cursor-pointer items-center gap-3 px-3 py-2 ${i === active ? "bg-ground" : ""}`}
            >
              {item.kind === "part" ? (
                <SuggestPart part={item.part} />
              ) : (
                <>
                  <span className="flex size-10 items-center justify-center rounded-[var(--radius-label)] border border-line bg-ground">
                    <LayoutGrid className="size-4 text-ink-2" aria-hidden />
                  </span>
                  <span className="text-sm">
                    دستهٔ <b>{item.category.name}</b>
                  </span>
                </>
              )}
              {i === active && <CornerDownLeft className="ms-auto size-4 text-ink-3" aria-hidden />}
            </li>
          ))}
          <li className="mt-1 border-t border-line px-3 pt-2 text-xs text-ink-3">
            Enter برای همهٔ نتایج «<span className="ltr">{value.trim()}</span>»
          </li>
        </ul>
      )}
    </form>
  );
}

function SuggestPart({ part }: { part: Suggestions["parts"][number] }) {
  const { code, text } = describePart(part.name, part.form);
  const price = part.from_original ?? part.from_any;
  return (
    <>
      <PartImage src={part.image_url} fallback={part.package} size="sm" />
      <span className="min-w-0 flex-1">
        <span className="flex flex-wrap items-center gap-x-2">
          {code && <b className="ltr text-sm">{code}</b>}
          {text && <span className="text-sm text-ink-2">{text}</span>}
          {part.form === "chip" && part.package && (
            <span className="ltr rounded border border-line px-1 text-xs text-ink-3">{part.package}</span>
          )}
        </span>
        <span className="block text-xs text-ink-3">
          {part.in_stock_shops ? `${toFaDigits(part.in_stock_shops)} فروشگاه` : "ناموجود"}
          {price != null && (
            <>
              {" · از "}
              <span className="num font-semibold text-ink-2">{formatToman(price)}</span> تومان
            </>
          )}
        </span>
      </span>
    </>
  );
}
