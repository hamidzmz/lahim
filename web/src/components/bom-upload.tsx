"use client";

import { useEffect, useId, useRef, useState } from "react";
import { Download, FileSpreadsheet, Minus, Plus, Trash2, TriangleAlert, Upload, X } from "lucide-react";

import { importBom, optimizeBomLines, type BomPlan, type ImportColumn, type ImportOptions, type ImportPreview } from "@/lib/api";
import { messageForError } from "@/lib/errors";
import { formatNumber, toAsciiDigits, toFaDigits } from "@/lib/format";
import { FLAG_LABELS, IMPORT_WARNING_LABELS, ROLE_LABELS, SKIP_LABELS } from "@/lib/labels";
import { AppSelect } from "./app-select";
import { PlanView, POLICIES } from "./bom-tool";
import { FieldLabel, RequiredLegend } from "./field-label";
import { LatinText } from "./latin-text";

const MAX_BYTES = 5 * 1024 * 1024;
const ACCEPT = ".xlsx,.xlsm,.csv,.tsv,.txt";
const MAX_QTY = 100_000;
/** Roles that exist once per sheet: choosing one for a column frees it from the column that had it. */
const UNIQUE_ROLES = new Set(["mpn", "qty", "value", "package", "description", "manufacturer", "designators", "row", "dnp"]);
const ROLE_OPTIONS = Object.entries(ROLE_LABELS).map(([value, label]) => ({ value, label }));

interface EditLine {
  id: number;
  qty: number | null;
  query: string;
  note: string;
  sourceRow: number;
  flags: string[];
  excluded: boolean;
}

function colName(i: number): string {
  let n = i + 1;
  let out = "";
  while (n > 0) {
    out = String.fromCharCode(65 + ((n - 1) % 26)) + out;
    n = Math.floor((n - 1) / 26);
  }
  return out;
}

function sizeText(bytes: number): string {
  return bytes >= 1024 * 1024 ? `${formatNumber(Math.round((bytes / 1024 / 1024) * 10) / 10)} مگابایت` : `${formatNumber(Math.max(1, Math.round(bytes / 1024)))} کیلوبایت`;
}

/** Upload a spreadsheet or CSV: read it on the server, check what it understood, fix anything, then build the cheapest order. */
export function BomUpload() {
  const inputId = useId();
  const stepTwo = useRef<HTMLHeadingElement>(null);
  const request = useRef(0);
  const [file, setFile] = useState<File | null>(null);
  const [opts, setOpts] = useState<ImportOptions>({});
  const [preview, setPreview] = useState<ImportPreview | null>(null);
  const [lines, setLines] = useState<EditLine[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [over, setOver] = useState(false);
  const [boards, setBoards] = useState(1);
  const [policy, setPolicy] = useState<BomPlan["policy"]>("any");
  const [plan, setPlan] = useState<BomPlan | null>(null);
  const [building, setBuilding] = useState(false);
  const [buildError, setBuildError] = useState<string | null>(null);
  const [announce, setAnnounce] = useState("");

  async function read(next: File, nextOpts: ImportOptions) {
    const mine = ++request.current;
    setBusy(true);
    setError(null);
    try {
      const result = await importBom(next, nextOpts);
      if (mine !== request.current) return;
      setPreview(result);
      setLines(result.lines.map((l, i) => ({ id: i, qty: l.qty, query: l.query ?? "", note: l.note, sourceRow: l.source_row, flags: l.flags, excluded: l.excluded })));
      setPlan(null);
      setBuildError(null);
      setAnnounce(`فایل خوانده شد: ${toFaDigits(result.lines.length)} ردیف`);
    } catch (e) {
      if (mine !== request.current) return;
      setError(messageForError(e));
      setPreview(null);
      setLines([]);
    } finally {
      if (mine === request.current) setBusy(false);
    }
  }

  function pick(list: FileList | null) {
    const next = list?.[0];
    if (!next) return;
    setFile(next);
    setOpts({});
    setPlan(null);
    setPreview(null);
    if (next.size > MAX_BYTES) {
      setError(messageForError({ code: "import_file_too_large" }));
      return;
    }
    void read(next, {});
  }

  function reset() {
    request.current++;
    setFile(null);
    setOpts({});
    setPreview(null);
    setLines([]);
    setPlan(null);
    setError(null);
    setBusy(false);
    setBoards(1);
  }

  function change(patch: ImportOptions) {
    if (!file) return;
    const next = { ...opts, ...patch };
    setOpts(next);
    void read(file, next);
  }

  function setRole(column: ImportColumn, role: string) {
    const mapping: Record<number, string> = { ...(opts.mapping ?? {}) };
    if (UNIQUE_ROLES.has(role) && preview) {
      for (const other of preview.columns) {
        if (other.index !== column.index && other.role === role) mapping[other.index] = "ignore";
      }
    }
    mapping[column.index] = role;
    change({ mapping });
  }

  // Move focus to the columns step when a file has just been read, so keyboard and screen-reader users land on it.
  const readCount = useRef(0);
  useEffect(() => {
    if (preview && readCount.current === 0) stepTwo.current?.focus();
    readCount.current = preview ? readCount.current + 1 : 0;
  }, [preview]);

  const limit = preview?.limits.max_lines ?? 100;
  const needsFix = lines.filter((l) => l.qty === null || l.qty < 1 || !l.query.trim() || l.qty * boards > MAX_QTY);
  const tooMany = lines.length > limit;
  const canBuild = lines.length > 0 && needsFix.length === 0 && !tooMany && !building;

  async function build() {
    setBuilding(true);
    setBuildError(null);
    try {
      setPlan(await optimizeBomLines(lines.map((l) => ({ qty: (l.qty ?? 1) * boards, query: l.query.trim(), note: l.note })), policy));
    } catch (e) {
      setBuildError(messageForError(e));
    } finally {
      setBuilding(false);
    }
  }

  const update = (id: number, patch: Partial<EditLine>) =>
    setLines((all) => all.map((l) => (l.id === id ? { ...l, ...patch, excluded: patch.qty !== undefined || patch.query !== undefined ? false : l.excluded } : l)));
  const visibleSheets = preview?.sheets.filter((s) => s.visible) ?? [];
  const skippedTotal = preview ? Object.values(preview.skipped).reduce((a, b) => a + b, 0) : 0;

  return (
    <div className="mt-6 grid gap-6 lg:grid-cols-[24rem_minmax(0,1fr)] lg:items-start">
      <div className="flex flex-col gap-4 lg:sticky lg:top-20">
        {/* ---- step 1: the file */}
        <section aria-labelledby="up-file-h" className="rounded-[var(--radius-label)] border border-line bg-label p-4">
          <h2 id="up-file-h" className="text-lg font-extrabold text-ink">
            ۱. فایل
          </h2>
          <div className="mt-3">
            <FieldLabel htmlFor={inputId} required>
              فایل لیست قطعات
            </FieldLabel>
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setOver(true);
              }}
              onDragLeave={() => setOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setOver(false);
                pick(e.dataTransfer.files);
              }}
              className={`mt-2 rounded-[var(--radius-control)] border-2 border-dashed transition-colors duration-150 focus-within:border-brand focus-within:ring-3 focus-within:ring-brand/25 ${
                over ? "border-brand bg-brand-soft" : "border-line-strong bg-ground/60 hover:border-brand/60"
              }`}
            >
              <input
                id={inputId}
                type="file"
                accept={ACCEPT}
                aria-required="true"
                aria-describedby={`${inputId}-help`}
                className="peer sr-only"
                onChange={(e) => {
                  pick(e.target.files);
                  e.target.value = "";
                }}
              />
              <label htmlFor={inputId} className="flex cursor-pointer flex-col items-center gap-2 px-4 py-6 text-center">
                <Upload className="size-7 text-brand" aria-hidden />
                <span className="font-bold text-ink">فایل را اینجا رها کنید یا انتخاب کنید</span>
                <span className="flex min-h-11 items-center rounded-[var(--radius-control)] bg-brand px-4 text-sm font-bold text-white">انتخاب فایل</span>
              </label>
            </div>
            <p id={`${inputId}-help`} className="mt-2 text-xs leading-6 text-ink-3">
              <LatinText>اکسل (xlsx) یا csv، تا ۵ مگابایت. فایل فقط خوانده می‌شود و ذخیره نمی‌شود.</LatinText>
            </p>
            <div className="mt-1 flex flex-wrap gap-x-4">
              <a href="/bom-template.xlsx" download className="inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-brand hover:underline sm:min-h-9">
                <Download className="size-4" aria-hidden />
                فایل نمونه (اکسل)
              </a>
              <a href="/bom-template.csv" download className="inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-brand hover:underline sm:min-h-9">
                <Download className="size-4" aria-hidden />
                فایل نمونه (csv)
              </a>
            </div>
          </div>
          <RequiredLegend />
          {file && (
            <div className="mt-3 flex items-center gap-2 rounded-[var(--radius-control)] border border-line bg-ground px-3 py-2">
              <FileSpreadsheet className="size-5 shrink-0 text-ink-3" aria-hidden />
              <span className="min-w-0 flex-1">
                <span className="ltr block truncate text-sm font-semibold text-ink" title={file.name}>
                  {file.name}
                </span>
                <span className="text-xs text-ink-3">{sizeText(file.size)}</span>
              </span>
              <button type="button" onClick={reset} aria-label="حذف فایل" className="flex size-11 shrink-0 items-center justify-center rounded-lg text-ink-2 hover:bg-label sm:size-9">
                <X className="size-4" aria-hidden />
              </button>
            </div>
          )}
          {busy && <p className="mt-3 text-sm font-semibold text-ink-2">در حال خواندن فایل…</p>}
          {error && (
            <p role="alert" className="mt-3 rounded-[var(--radius-control)] bg-flag-tint p-3 text-sm leading-7 text-flag">
              {error}
            </p>
          )}
        </section>
      </div>

      <div className="min-w-0" aria-live="polite">
        <p role="status" className="sr-only">
          {announce}
        </p>
        {!preview ? (
          <div className="rounded-[var(--radius-label)] border border-dashed border-line-strong p-6 text-sm leading-7 text-ink-2">
            <p className="font-bold text-ink">اینجا می‌بینید فایل را چطور خواندیم.</p>
            <p>ستون‌ها را خودکار تشخیص می‌دهیم، نشان می‌دهیم چه خوانده‌ایم و چه ردیف‌هایی کنار گذاشته شده، و شما قبل از ساختن سفارش همه‌چیز را اصلاح می‌کنید.</p>
          </div>
        ) : (
          <div className="flex flex-col gap-5">
            {preview.warnings.length > 0 && (
              <ul className="flex flex-col gap-1.5">
                {preview.warnings.map((w) => (
                  <li
                    key={w.code}
                    className={`flex items-start gap-2 rounded-[var(--radius-control)] border p-3 text-sm leading-7 ${
                      w.code === "no_identifying_column" ? "border-flag/30 bg-flag-tint text-flag" : "border-line bg-label text-ink-2"
                    }`}
                  >
                    <TriangleAlert className="mt-1 size-4 shrink-0" aria-hidden />
                    {IMPORT_WARNING_LABELS[w.code] ?? w.code}
                  </li>
                ))}
              </ul>
            )}

            {/* ---- step 2: the columns */}
            <section aria-labelledby="up-cols-h" className="rounded-[var(--radius-label)] border border-line bg-label p-4">
              <h2 id="up-cols-h" ref={stepTwo} tabIndex={-1} className="text-lg font-extrabold text-ink outline-none">
                ۲. ستون‌ها
              </h2>
              <p className="mt-1 text-sm text-ink-2">نقش هر ستون را بررسی کنید. اگر چیزی اشتباه بود، اینجا درستش کنید.</p>
              <div className="mt-3 flex flex-wrap gap-4">
                {visibleSheets.length > 1 && (
                  <div className="w-56">
                    <span id="up-sheet-l" className="text-sm font-bold text-ink">
                      برگه
                    </span>
                    <AppSelect
                      label="برگه"
                      value={preview.sheets.find((s) => s.chosen)?.name ?? ""}
                      onValueChange={(v) => change({ sheet: v, headerRow: null, mapping: {} })}
                      options={visibleSheets.map((s) => ({ value: s.name, label: s.name }))}
                      className="mt-1"
                    />
                  </div>
                )}
                <div className="w-56">
                  <span className="text-sm font-bold text-ink">ردیف عنوان</span>
                  <AppSelect
                    label="ردیف عنوان"
                    value={String(preview.header_row ?? 1)}
                    onValueChange={(v) => change({ headerRow: Number(v), mapping: {} })}
                    options={Array.from({ length: 30 }, (_, i) => ({ value: String(i + 1), label: `ردیف ${toFaDigits(i + 1)}` }))}
                    className="mt-1"
                  />
                </div>
              </div>
              <ul className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
                {preview.columns.map((c) => (
                  <li key={c.index} className={`rounded-[var(--radius-control)] border p-3 ${c.role === "ignore" ? "border-line bg-ground/60" : "border-brand-line bg-brand-soft/40"}`}>
                    <div className="flex items-baseline justify-between gap-2 text-xs text-ink-3">
                      <span>ستون {colName(c.index)}</span>
                      <span className="min-w-0 truncate font-semibold text-ink-2" title={c.header} dir="auto">
                        {c.header || "بدون عنوان"}
                      </span>
                    </div>
                    <AppSelect
                      label={`نقش ستون ${colName(c.index)}`}
                      value={c.role}
                      onValueChange={(v) => setRole(c, v)}
                      options={ROLE_OPTIONS}
                      className="mt-2"
                    />
                    {c.samples.length > 0 && (
                      <p className="mt-2 truncate text-xs text-ink-3" title={c.samples.join(" | ")} dir="auto">
                        {/* Plain numbers from the file (quantities) read in Persian digits; part numbers stay Latin. */}
                        {c.samples.map((v) => (/^[\d.,\s]+$/.test(v) ? toFaDigits(v) : v)).join(" ، ")}
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            </section>

            {/* ---- step 3: review and build */}
            <section aria-labelledby="up-review-h" className="rounded-[var(--radius-label)] border border-line bg-label p-4">
              <h2 id="up-review-h" className="text-lg font-extrabold text-ink">
                ۳. بررسی و ساخت سفارش
              </h2>
              <p className="mt-1 text-sm text-ink-2">
                {toFaDigits(lines.length)} ردیف خوانده شد
                {skippedTotal > 0 && <>؛ {toFaDigits(skippedTotal)} ردیف کنار گذاشته شد</>}.
              </p>
              {skippedTotal > 0 && (
                <details className="mt-2 text-sm text-ink-2">
                  <summary className="flex min-h-11 cursor-pointer items-center font-semibold text-brand sm:min-h-9">جزئیات ردیف‌های کنار گذاشته‌شده</summary>
                  <ul className="mt-1 list-disc ps-5 leading-7">
                    {Object.entries(preview.skipped)
                      .filter(([, n]) => n > 0)
                      .map(([k, n]) => (
                        <li key={k}>
                          {SKIP_LABELS[k] ?? k}: {toFaDigits(n)}
                        </li>
                      ))}
                  </ul>
                </details>
              )}
              <div className="mt-3 flex flex-wrap items-end gap-x-6 gap-y-3">
                <div>
                  <FieldLabel htmlFor="up-boards">تعداد بُرد</FieldLabel>
                  <div className="mt-1 flex h-11 items-stretch overflow-hidden rounded-[var(--radius-control)] border border-line-strong bg-white lg:h-10">
                    <button type="button" onClick={() => setBoards((b) => Math.max(1, b - 1))} aria-label="یکی کمتر" className="min-w-11 px-2 hover:bg-ground">
                      <Minus className="mx-auto size-4" aria-hidden />
                    </button>
                    <input
                      id="up-boards"
                      inputMode="numeric"
                      value={toFaDigits(boards)}
                      onChange={(e) => setBoards(Math.min(1000, Math.max(1, Number(toAsciiDigits(e.target.value).replace(/\D/g, "")) || 1)))}
                      className="num w-16 border-x border-line-strong bg-white text-center font-bold text-ink outline-none"
                    />
                    <button type="button" onClick={() => setBoards((b) => Math.min(1000, b + 1))} aria-label="یکی بیشتر" className="min-w-11 px-2 hover:bg-ground">
                      <Plus className="mx-auto size-4" aria-hidden />
                    </button>
                  </div>
                </div>
                {(preview.skipped.hidden || preview.params.include_hidden) && (
                  <label className="flex min-h-11 items-center gap-2 text-sm text-ink-2 sm:min-h-9">
                    <input type="checkbox" checked={!!opts.includeHidden} onChange={(e) => change({ includeHidden: e.target.checked })} className="size-4" />
                    ردیف‌های مخفی هم باشند
                  </label>
                )}
                {(preview.skipped.dnp || preview.params.include_dnp) && (
                  <label className="flex min-h-11 items-center gap-2 text-sm text-ink-2 sm:min-h-9">
                    <input type="checkbox" checked={!!opts.includeDnp} onChange={(e) => change({ includeDnp: e.target.checked })} className="size-4" />
                    ردیف‌های «نصب نشود» هم باشند
                  </label>
                )}
              </div>

              {lines.length === 0 ? (
                <p className="mt-4 rounded-[var(--radius-control)] bg-ground p-3 text-sm text-ink-2">ردیفی برای سفارش پیدا نشد. نقش ستون‌ها را بالا بررسی کنید.</p>
              ) : (
                <ul className="mt-4 flex flex-col gap-2" aria-label="ردیف‌های لیست">
                  {lines.map((l, n) => {
                    const bad = l.qty === null || l.qty < 1 || !l.query.trim() || l.qty * boards > MAX_QTY;
                    return (
                      <li key={l.id} className={`rounded-[var(--radius-control)] border p-3 ${bad ? "border-flag/40 bg-flag-tint/50" : "border-line"}`}>
                        <div className="flex flex-wrap items-end gap-3">
                          <div>
                            <label htmlFor={`up-q-${l.id}`} className="text-xs font-bold text-ink-2">
                              تعداد
                            </label>
                            <div className="mt-0.5 flex h-11 items-stretch overflow-hidden rounded-[var(--radius-control)] border border-line-strong bg-white lg:h-10">
                              <button type="button" onClick={() => update(l.id, { qty: Math.max(1, (l.qty ?? 1) - 1) })} aria-label={`یکی کمتر، ردیف ${toFaDigits(n + 1)}`} className="min-w-11 px-2 hover:bg-ground">
                                <Minus className="mx-auto size-4" aria-hidden />
                              </button>
                              <input
                                id={`up-q-${l.id}`}
                                inputMode="numeric"
                                value={l.qty === null ? "" : toFaDigits(l.qty)}
                                placeholder="؟"
                                aria-invalid={l.qty === null || l.qty < 1}
                                onChange={(e) => {
                                  const digits = toAsciiDigits(e.target.value).replace(/\D/g, "");
                                  update(l.id, { qty: digits ? Math.min(MAX_QTY, Number(digits)) : null });
                                }}
                                className="num w-16 border-x border-line-strong bg-white text-center font-bold text-ink outline-none"
                              />
                              <button type="button" onClick={() => update(l.id, { qty: Math.min(MAX_QTY, (l.qty ?? 0) + 1) })} aria-label={`یکی بیشتر، ردیف ${toFaDigits(n + 1)}`} className="min-w-11 px-2 hover:bg-ground">
                                <Plus className="mx-auto size-4" aria-hidden />
                              </button>
                            </div>
                          </div>
                          <div className="min-w-[10rem] flex-1">
                            <label htmlFor={`up-p-${l.id}`} className="text-xs font-bold text-ink-2">
                              قطعه
                            </label>
                            <input
                              id={`up-p-${l.id}`}
                              value={l.query}
                              dir="auto"
                              maxLength={500}
                              spellCheck={false}
                              aria-invalid={!l.query.trim()}
                              onChange={(e) => update(l.id, { query: e.target.value })}
                              className="mt-0.5 h-11 w-full rounded-[var(--radius-control)] border border-line-strong bg-white px-3 text-sm text-ink outline-none focus:border-brand focus:ring-2 focus:ring-brand/30 lg:h-10"
                            />
                          </div>
                          <button type="button" onClick={() => setLines((all) => all.filter((x) => x.id !== l.id))} aria-label={`حذف ردیف ${toFaDigits(n + 1)}`} className="flex size-11 shrink-0 items-center justify-center rounded-[var(--radius-control)] border border-line-strong text-ink-2 hover:border-flag hover:text-flag lg:size-10">
                            <Trash2 className="size-4" aria-hidden />
                          </button>
                        </div>
                        <p className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-ink-3">
                          <span>ردیف {toFaDigits(l.sourceRow)} فایل</span>
                          {boards > 1 && l.qty !== null && <span>× {toFaDigits(boards)} بُرد = {toFaDigits(l.qty * boards)}</span>}
                          {l.note && <span dir="auto">{l.note}</span>}
                        </p>
                        {(l.flags.length > 0 || bad) && (
                          <ul className="mt-1 flex flex-col gap-0.5 text-xs leading-6">
                            {l.flags.map((f) => (
                              <li key={f} className={`flex items-start gap-1.5 ${["qty_invalid", "cell_error", "qty_formula_not_calculated", "part_date_cell", "part_numeric_cell"].includes(f) ? "text-flag" : "text-ink-2"}`}>
                                <TriangleAlert className="mt-1 size-3.5 shrink-0" aria-hidden />
                                {FLAG_LABELS[f] ?? f}
                              </li>
                            ))}
                            {bad && l.qty !== null && l.qty * boards > MAX_QTY && <li className="text-flag">تعداد نهایی بیش از ۱۰۰٬۰۰۰ می‌شود.</li>}
                            {bad && (l.qty === null || l.qty < 1) && <li className="text-flag">برای این ردیف تعداد بنویسید.</li>}
                            {bad && !l.query.trim() && <li className="text-flag">برای این ردیف نام یا شمارهٔ قطعه بنویسید.</li>}
                          </ul>
                        )}
                      </li>
                    );
                  })}
                </ul>
              )}

              <fieldset className="mt-5">
                <legend className="font-bold text-ink">اصالت قطعه‌ها</legend>
                <div className="mt-2 grid max-w-lg grid-cols-3 overflow-hidden rounded-[var(--radius-control)] border border-line-strong">
                  {POLICIES.map((p) => (
                    <label
                      key={p.value}
                      className={`flex min-h-12 cursor-pointer flex-col items-center justify-center border-s border-line-strong px-1 text-center first:border-s-0 has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-brand ${
                        policy === p.value ? "bg-brand text-white" : "bg-label text-ink-2 hover:bg-ground"
                      }`}
                    >
                      <input type="radio" name="upload-policy" value={p.value} checked={policy === p.value} onChange={() => setPolicy(p.value)} className="sr-only" />
                      <span className="text-sm font-bold">{p.label}</span>
                    </label>
                  ))}
                </div>
                <p className="mt-1 text-xs text-ink-3">{POLICIES.find((p) => p.value === policy)?.hint}</p>
              </fieldset>

              <button
                type="button"
                onClick={build}
                disabled={!canBuild}
                className="mt-4 min-h-12 rounded-[var(--radius-control)] bg-brand px-5 font-bold text-white transition-colors duration-150 hover:bg-brand-dark disabled:cursor-not-allowed disabled:border disabled:border-line disabled:bg-ground disabled:text-ink-3"
              >
                {building ? "در حال مقایسهٔ فروشگاه‌ها…" : "ساختن ارزان‌ترین سفارش"}
              </button>
              {!canBuild && !building && lines.length > 0 && (
                <p role="alert" className="mt-2 text-sm leading-7 text-flag">
                  {tooMany
                    ? `لیست ${toFaDigits(lines.length)} ردیف است و هر سفارش حداکثر ${toFaDigits(limit)} ردیف می‌گیرد؛ ${toFaDigits(lines.length - limit)} ردیف را حذف کنید.`
                    : `${toFaDigits(needsFix.length)} ردیف هنوز نیاز به اصلاح دارد (علامت قرمز).`}
                </p>
              )}
              {buildError && (
                <p role="alert" className="mt-3 rounded-[var(--radius-control)] bg-flag-tint p-3 text-sm text-flag">
                  {buildError}
                </p>
              )}
            </section>

            {plan && (
              <div aria-live="polite">
                <p className="mb-2 text-sm text-ink-3">
                  از فایل «<span className="ltr" translate="no">{file?.name}</span>»
                </p>
                <PlanView plan={plan} />
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
