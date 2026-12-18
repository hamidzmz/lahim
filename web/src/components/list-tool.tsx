"use client";

import { useState } from "react";
import Link from "next/link";
import { Download, Minus, Plus, Trash2 } from "lucide-react";

import { optimizeBom, partHref, type BomPlan } from "@/lib/api";
import { toAsciiDigits, toFaDigits } from "@/lib/format";
import { SHOP_NAMES, describePart, AUTH_NAMES } from "@/lib/labels";
import { myList, useMyList } from "@/lib/my-list";
import { BomTool, PlanView, POLICIES } from "./bom-tool";
import { BomUpload } from "./bom-upload";
import { messageForError } from "@/lib/errors";
import { PartImage } from "./part-image";
import { PartName } from "./part-name";

type Mode = "list" | "paste" | "upload";

/** My list (saved in this browser) or a pasted BOM, both ending in the same optimized plan. */
const MODES: Mode[] = ["list", "paste", "upload"];

export function ListTool({ initialMode = "list" }: { initialMode?: Mode }) {
  const items = useMyList();
  const [mode, setModeState] = useState<Mode>(initialMode);
  // The open tab lives in the URL (L3), so a shared link or the back button returns to it.
  function setMode(next: Mode) {
    setModeState(next);
    const url = new URL(window.location.href);
    if (next === "list") url.searchParams.delete("mode");
    else url.searchParams.set("mode", next);
    window.history.replaceState(window.history.state, "", url);
  }
  function onTabKey(e: React.KeyboardEvent) {
    // Tab-list keyboard pattern; in RTL the next tab is to the left.
    const step = e.key === "ArrowLeft" ? 1 : e.key === "ArrowRight" ? -1 : 0;
    const at = MODES.indexOf(mode);
    const next = e.key === "Home" ? 0 : e.key === "End" ? MODES.length - 1 : step ? (at + step + MODES.length) % MODES.length : -1;
    if (next < 0) return;
    e.preventDefault();
    setMode(MODES[next]);
    document.getElementById(`tab-${MODES[next]}`)?.focus();
  }
  const [policy, setPolicy] = useState<BomPlan["policy"]>("any");
  const [plan, setPlan] = useState<BomPlan | null>(null);
  const [state, setState] = useState<"idle" | "busy" | "error">("idle");
  const [message, setMessage] = useState("");

  async function build() {
    if (!items.length) return;
    setState("busy");
    try {
      // One line per item; the chosen part is pinned by key so the optimizer never re-guesses it.
      const text = items.map((i) => `${i.qty}x ${describePart(i.name, i.form).code || i.name}`).join("\n");
      const keys = Object.fromEntries(items.map((i, n) => [n, i.key]));
      setPlan(await optimizeBom(text, policy, keys));
      setState("idle");
    } catch (e) {
      setMessage(messageForError(e, "ساختن سفارش انجام نشد. دوباره امتحان کنید."));
      setState("error");
    }
  }

  return (
    <div className="mt-5">
      <div className="flex border-b border-line sm:gap-1" role="tablist" aria-label="روش ساختن لیست" onKeyDown={onTabKey}>
        <Tab id="list" on={mode === "list"} onClick={() => setMode("list")}>
          لیست من {items.length > 0 && <span className="num text-xs">({toFaDigits(items.length)})</span>}
        </Tab>
        <Tab id="paste" on={mode === "paste"} onClick={() => setMode("paste")}>
          <span className="sm:hidden">چسباندن لیست</span>
          <span className="hidden sm:inline">چسباندن لیست قطعات</span>
        </Tab>
        <Tab id="upload" on={mode === "upload"} onClick={() => {
                      setMode("upload");
                      requestAnimationFrame(() => document.getElementById("tab-upload")?.focus());
                    }}>
          بارگذاری فایل
        </Tab>
      </div>
      <div role="tabpanel" id={`panel-${mode}`} aria-labelledby={`tab-${mode}`}>

      {mode === "upload" ? (
        <BomUpload />
      ) : mode === "paste" ? (
        <BomTool />
      ) : (
        <div className="mt-6 grid gap-6 lg:grid-cols-[24rem_minmax(0,1fr)] lg:items-start">
          <div className="flex flex-col gap-4 rounded-[var(--radius-label)] border border-line bg-label p-4 lg:sticky lg:top-20">
            {items.length === 0 ? (
              <div className="text-sm leading-7 text-ink-2">
                <p className="font-bold text-ink">لیست شما خالی است.</p>
                <p>در صفحهٔ هر قطعه «افزودن به لیست من» را بزنید. اگر لیست آماده دارید، آن را بچسبانید یا فایلش را بارگذاری کنید.</p>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setMode("paste");
                      requestAnimationFrame(() => document.getElementById("tab-paste")?.focus());
                    }}
                    className="flex min-h-11 items-center rounded-[var(--radius-control)] bg-brand px-4 font-bold text-white transition-colors duration-150 hover:bg-brand-dark sm:min-h-10"
                  >
                    چسباندن لیست
                  </button>
                  <button
                    type="button"
                    onClick={() => setMode("upload")}
                    className="flex min-h-11 items-center rounded-[var(--radius-control)] border border-line-strong bg-label px-4 font-bold text-ink-2 transition-colors duration-150 hover:border-brand hover:text-brand sm:min-h-10"
                  >
                    بارگذاری فایل
                  </button>
                </div>
                <Link href="/search?sort=shops" className="mt-2 inline-flex min-h-11 items-center font-semibold text-brand underline underline-offset-4">
                  دیدن قطعه‌های پرتکرار
                </Link>
              </div>
            ) : (
              <>
                <ul className="divide-y divide-line">
                  {items.map((item) => (
                    <li key={item.key} className="flex items-center gap-3 py-2.5">
                      <PartImage src={item.image} size="sm" />
                      <Link href={partHref(item.key)} className="min-w-0 flex-1">
                        <PartName name={item.name} form={item.form} size="sm" />
                      </Link>
                      <Stepper value={item.qty} onChange={(n) => myList.setQty(item.key, n)} />
                      <button
                        type="button"
                        onClick={() => myList.remove(item.key)}
                        className="flex size-9 items-center justify-center rounded-md text-ink-3 hover:bg-flag-tint hover:text-flag"
                        aria-label="حذف از لیست"
                      >
                        <Trash2 className="size-4" aria-hidden />
                      </button>
                    </li>
                  ))}
                </ul>
                <fieldset>
                  <legend className="text-sm font-bold text-ink">اصالت قطعه‌ها</legend>
                  <div className="mt-2 grid grid-cols-3 overflow-hidden rounded-[var(--radius-control)] border border-line-strong">
                    {POLICIES.map((p) => (
                      <label
                        key={p.value}
                        className={`flex min-h-11 cursor-pointer items-center justify-center border-s border-line-strong px-1 text-center text-sm font-bold first:border-s-0 has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-link ${
                          policy === p.value ? "bg-brand text-white" : "bg-label text-ink-2 hover:bg-ground"
                        }`}
                      >
                        <input type="radio" name="list-policy" value={p.value} checked={policy === p.value} onChange={() => setPolicy(p.value)} className="sr-only" />
                        {p.label}
                      </label>
                    ))}
                  </div>
                </fieldset>
                <button
                  type="button"
                  onClick={build}
                  disabled={state === "busy"}
                  className="min-h-12 rounded-[var(--radius-control)] bg-brand px-4 font-bold text-white transition-colors duration-150 hover:bg-brand-dark disabled:border disabled:border-line disabled:bg-ground disabled:text-ink-3"
                >
                  {state === "busy" ? "در حال مقایسهٔ فروشگاه‌ها…" : "ساختن ارزان‌ترین سفارش"}
                </button>
                <button type="button" onClick={() => myList.clear()} className="text-sm font-semibold text-ink-3 underline underline-offset-4 hover:text-flag">
                  پاک کردن لیست
                </button>
                {state === "error" && (
                  <p role="alert" className="rounded-[var(--radius-control)] bg-flag-tint p-3 text-sm text-flag">
                    {message}
                  </p>
                )}
              </>
            )}
          </div>

          <div aria-live="polite">
            {plan ? (
              <>
                <div className="mb-3 flex justify-end">
                  <button
                    type="button"
                    onClick={() => downloadCsv(plan)}
                    className="flex min-h-10 items-center gap-1.5 rounded-[var(--radius-control)] border border-line-strong bg-label px-3 text-sm font-semibold text-ink-2 hover:border-brand hover:text-ink"
                  >
                    <Download className="size-4" aria-hidden />
                    خروجی CSV سفارش
                  </button>
                </div>
                <PlanView plan={plan} />
              </>
            ) : items.length === 0 ? null : (
              <div className="rounded-[var(--radius-label)] border border-dashed border-line-strong p-6 text-sm leading-7 text-ink-2">
                <p className="font-bold text-ink">سفارش اینجا ساخته می‌شود.</p>
                <p>برای هر فروشگاه یک بستهٔ ارسالی، قطعه‌هایی که از آن می‌خرید، قیمت هر ردیف و دلیل انتخابش.</p>
              </div>
            )}
          </div>
        </div>
      )}
      </div>
    </div>
  );
}

function Tab({ id, on, onClick, children }: { id: string; on: boolean; onClick: () => void; children: React.ReactNode }) {
  return (
    <button
      type="button"
      role="tab"
      id={`tab-${id}`}
      aria-selected={on}
      aria-controls={on ? `panel-${id}` : undefined}
      tabIndex={on ? 0 : -1}
      onClick={onClick}
      className={`-mb-px flex min-h-11 flex-1 items-center justify-center gap-1.5 whitespace-nowrap border-b-2 px-2 text-sm font-bold transition-colors duration-150 sm:flex-none sm:px-4 ${
        on ? "border-brand text-ink" : "border-transparent text-ink-3 hover:text-ink"
      }`}
    >
      {children}
    </button>
  );
}

function Stepper({ value, onChange }: { value: number; onChange: (n: number) => void }) {
  return (
    <div className="flex items-stretch overflow-hidden rounded-md lg:h-9 border border-line-strong">
      <button type="button" onClick={() => onChange(value - 1)} className="min-w-11 px-1.5 hover:bg-ground sm:min-w-0" aria-label="یکی کمتر">
        <Minus className="size-3.5" aria-hidden />
      </button>
      <input
        inputMode="numeric"
        aria-label="تعداد"
        value={toFaDigits(value)}
        onChange={(e) => onChange(Number(toAsciiDigits(e.target.value).replace(/\D/g, "")) || 1)}
        className="num w-10 border-x border-line-strong bg-white text-center text-sm font-bold outline-none"
      />
      <button type="button" onClick={() => onChange(value + 1)} className="min-w-11 px-1.5 hover:bg-ground sm:min-w-0" aria-label="یکی بیشتر">
        <Plus className="size-3.5" aria-hidden />
      </button>
    </div>
  );
}

function downloadCsv(plan: BomPlan) {
  const rows = [["qty", "part", "shop", "seller", "authenticity", "unit_price_toman", "total_toman", "url"]];
  for (const l of plan.lines) {
    if (!l.choice) continue;
    rows.push([
      String(l.line.qty),
      (l.part_name ?? l.line.query).split(" · ")[0],
      SHOP_NAMES[l.choice.shop] ?? l.choice.shop,
      l.choice.seller,
      AUTH_NAMES[l.choice.authenticity],
      String(l.choice.unit_price),
      String(l.choice.total),
      l.choice.url,
    ]);
  }
  rows.push(["", "", "", "", "", "ارسال", String(plan.shipping_total), ""]);
  rows.push(["", "", "", "", "", "جمع کل", String(plan.total), ""]);
  const csv = "﻿" + rows.map((r) => r.map((c) => `"${c.replace(/"/g, '""')}"`).join(",")).join("\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const a = Object.assign(document.createElement("a"), { href: url, download: "lahim-order.csv" });
  a.click();
  URL.revokeObjectURL(url);
}
