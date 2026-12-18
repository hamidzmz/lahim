"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Check, ListPlus } from "lucide-react";

import type { Form } from "@/lib/api";
import { toFaDigits } from "@/lib/format";
import { myList, useMyList } from "@/lib/my-list";

export function AddToList({
  part,
  qty = 1,
}: {
  part: { key: string; name: string; form: Form; image: string };
  qty?: number;
}) {
  const items = useMyList();
  const inList = items.find((i) => i.key === part.key);
  const [flash, setFlash] = useState(false);
  useEffect(() => {
    if (!flash) return;
    const t = setTimeout(() => setFlash(false), 2400);
    return () => clearTimeout(t);
  }, [flash]);

  return (
    <div className="flex flex-wrap items-center gap-3">
      <button
        type="button"
        onClick={() => {
          myList.add({ key: part.key, name: part.name, form: part.form, image: part.image }, qty);
          setFlash(true);
        }}
        className="flex min-h-11 items-center gap-2 rounded-[var(--radius-control)] border border-brand px-4 font-bold text-brand transition-colors duration-150 hover:bg-brand hover:text-white active:bg-brand-dark"
      >
        <ListPlus className="size-[18px]" aria-hidden />
        افزودن {toFaDigits(qty)} عدد به لیست من
      </button>
      <span role="status" className="text-sm text-ink-2">
        {flash ? (
          <span className="flex items-center gap-1.5 font-semibold text-brand-dark motion-safe:animate-[toast-in_200ms_ease-out]">
            <Check className="size-4" aria-hidden />
            اضافه شد؛
            <Link href="/list" className="text-ink underline underline-offset-4">
              دیدن لیست
            </Link>
          </span>
        ) : inList ? (
          <>
            در لیست شما: <span className="num font-bold text-ink">{toFaDigits(inList.qty)}</span> عدد
          </>
        ) : null}
      </span>
    </div>
  );
}
