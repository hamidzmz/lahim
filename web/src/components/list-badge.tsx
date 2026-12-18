"use client";

import Link from "next/link";
import { ListChecks } from "lucide-react";

import { toFaDigits } from "@/lib/format";
import { useMyList } from "@/lib/my-list";

export function ListBadge() {
  const items = useMyList();
  const count = items.length;
  return (
    <Link
      href="/list"
      className="relative flex min-h-11 items-center gap-1.5 rounded-[var(--radius-control)] bg-brand-soft px-3 min-w-11 justify-center text-sm font-bold text-brand transition-colors duration-150 hover:bg-brand-line"
      aria-label={count ? `لیست من، ${toFaDigits(count)} قطعه` : "لیست من"}
    >
      <ListChecks className="size-[18px]" aria-hidden />
      <span className="hidden sm:inline">لیست من</span>
      {count > 0 && (
        <span className="num flex min-w-5 items-center justify-center rounded-full bg-brand px-1 text-xs font-bold leading-5 text-white">
          {toFaDigits(count)}
        </span>
      )}
    </Link>
  );
}
