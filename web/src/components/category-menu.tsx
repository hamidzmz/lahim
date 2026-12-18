"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ChevronDown } from "lucide-react";

import { toFaDigits } from "@/lib/format";

/** "All categories" menu in the header: closes on Escape (focus returns to the button), outside click and navigation. */
export function CategoryMenu({ categories }: { categories: { slug: string; name: string; in_stock: number }[] }) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const button = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setOpen(false);
        button.current?.focus();
      }
    };
    const onDown = (e: MouseEvent) => {
      if (root.current && !root.current.contains(e.target as Node)) setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    window.addEventListener("mousedown", onDown);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("mousedown", onDown);
    };
  }, [open]);

  return (
    <div ref={root} className="relative">
      <button
        ref={button}
        type="button"
        aria-expanded={open}
        aria-haspopup="true"
        aria-controls="all-categories"
        onClick={() => setOpen((o) => !o)}
        className="flex min-h-10 cursor-pointer items-center gap-1.5 rounded-lg px-3 text-sm font-bold text-brand hover:bg-brand-soft"
      >
        همهٔ دسته‌ها
        <ChevronDown className={`size-4 transition-transform ${open ? "rotate-180" : ""}`} aria-hidden />
      </button>
      {open && (
        <div
          id="all-categories"
          className="pp-pop absolute start-0 top-full z-40 mt-1 grid w-[36rem] grid-cols-2 gap-x-2 rounded-[var(--radius-label)] border border-line bg-label p-2 text-ink shadow-[0_16px_40px_-16px_rgb(27_41_59/0.35)]"
        >
          {categories.map((c) => (
            <Link
              key={c.slug}
              href={`/search?category=${c.slug}`}
              onClick={() => setOpen(false)}
              className="flex items-center justify-between rounded-lg px-3 py-2 text-sm hover:bg-ground"
            >
              <span className="font-semibold">{c.name}</span>
              <span className="num text-xs text-ink-3">{toFaDigits(c.in_stock)}</span>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
