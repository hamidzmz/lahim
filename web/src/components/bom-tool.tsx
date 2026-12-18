"use client";

import { useState } from "react";
import Link from "next/link";
import { ExternalLink, Package, TriangleAlert } from "lucide-react";

import { optimizeBom, partHref, type BomChoice, type BomLine, type BomPlan, type Form } from "@/lib/api";
import { messageForError } from "@/lib/errors";
import { formatToman, formatTomanShort, toAsciiDigits, toFaDigits } from "@/lib/format";
import { AUTH_NAMES, SHOP_NAMES, authBand } from "@/lib/labels";
import { FieldLabel, RequiredLegend } from "./field-label";
import { LatinText } from "./latin-text";
import { PartName } from "./part-name";

export const EXAMPLES: { label: string; text: string }[] = [
  {
    label: "تعمیر منبع تغذیه",
    text: "LM2596\nL7805CV\nLM317T\n2x 1N5819\n2 عدد خازن 2200uF 25V\n2x 100nF\nIRFZ44N\nNE555\nLM358",
  },
  {
    label: "پروژهٔ ESP32",
    text: "ESP32 DevKit\nAMS1117-3.3\nTP4056\nBME280\nHC-SR501\nSSD1306\nماژول رله 1 کانال\n2x 2N2222\n2x 1N4007\n4x مقاومت 10k\n2x 100nF",
  },
  {
    label: "ایستگاه هواشناسی آردوینو",
    text: "Arduino Uno\nATMEGA328P-PU\nکریستال 16MHz\n2x 22pF\nDHT22\nBMP280\nLCD 1602 I2C\nDS3231\nLM2596\n2x مقاومت 10k\n7805\n2x خازن 100uF 25V",
  },
];

export const POLICIES: { value: BomPlan["policy"]; label: string; hint: string }[] = [
  { value: "any", label: "هر کدام ارزان‌تر", hint: "اصل، کپی یا نامشخص" },
  { value: "no_copy", label: "بدون کپی", hint: "اصل یا نامشخص" },
  { value: "original", label: "فقط اصل", hint: "فقط پیشنهادهای اصل" },
];

const MAX_LINES = 100;
const MAX_CHARS = 20000;

export function BomTool() {
  const [text, setText] = useState("");
  const [policy, setPolicy] = useState<BomPlan["policy"]>("any");
  const [plan, setPlan] = useState<BomPlan | null>(null);
  const [state, setState] = useState<"idle" | "busy" | "error" | "toolong">("idle");
  const [message, setMessage] = useState("");

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!text.trim()) return;
    // Mirror the API caps (100 lines, 20,000 characters) so the person learns the real reason before any request.
    if (text.length > MAX_CHARS || text.split("\n").filter((l) => l.trim()).length > MAX_LINES) {
      setState("toolong");
      return;
    }
    setState("busy");
    try {
      setPlan(await optimizeBom(toAsciiDigits(text), policy));
      setState("idle");
    } catch (e) {
      setMessage(messageForError(e, "ساختن سفارش انجام نشد. اتصال را بررسی کنید و دوباره امتحان کنید."));
      setState("error");
    }
  }

  return (
    <div className="mt-6 grid gap-6 lg:grid-cols-[22rem_minmax(0,1fr)] lg:items-start">
      <form onSubmit={submit} noValidate className="flex flex-col gap-4 rounded-[var(--radius-label)] border border-line bg-label p-4 lg:sticky lg:top-20">
        <div>
          <FieldLabel htmlFor="bom-text" required>
            لیست قطعات
          </FieldLabel>
          <p id="bom-help" className="text-xs leading-6 text-ink-3">
            <LatinText>
              هر قطعه در یک خط، با تعداد اگر بیش از یکی است؛ مثل «2x NE555» یا «۳ عدد LM7805». فایل CSV با ستون‌های qty و
              part هم قبول است.
            </LatinText>
          </p>
          <textarea
            id="bom-text"
            aria-describedby="bom-help"
            aria-required="true"
            required
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={6}
            dir="auto"
            style={{ unicodeBidi: "plaintext" }}
            spellCheck={false}
            className="mt-2 w-full resize-y rounded-[var(--radius-control)] border border-line-strong bg-white p-3 font-sans text-sm leading-7 text-ink outline-none focus:border-brand focus:ring-2 focus:ring-brand/30"
          />
          <div className="mt-2 flex flex-wrap gap-2">
            {EXAMPLES.map((ex) => (
              <button
                key={ex.label}
                type="button"
                onClick={() => setText(ex.text)}
                className="min-h-11 rounded-full border border-line-strong bg-label px-3 text-xs font-semibold text-ink-2 hover:border-brand hover:text-brand sm:min-h-9"
              >
                نمونه: <LatinText>{ex.label}</LatinText>
              </button>
            ))}
          </div>
        </div>

        <RequiredLegend />

        <fieldset>
          <legend className="font-bold text-ink">اصالت قطعه‌ها</legend>
          <div className="mt-2 grid grid-cols-3 overflow-hidden rounded-[var(--radius-control)] border border-line-strong">
            {POLICIES.map((p) => (
              <label
                key={p.value}
                className={`flex min-h-12 cursor-pointer flex-col items-center justify-center border-s border-line-strong px-1 text-center first:border-s-0 has-[:focus-visible]:outline has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-brand ${
                  policy === p.value ? "bg-brand text-white" : "bg-label text-ink-2 hover:bg-ground"
                }`}
              >
                <input
                  type="radio"
                  name="policy"
                  value={p.value}
                  checked={policy === p.value}
                  onChange={() => setPolicy(p.value)}
                  className="sr-only"
                />
                <span className="text-sm font-bold">{p.label}</span>
              </label>
            ))}
          </div>
          <p className="mt-1 text-xs text-ink-3">{POLICIES.find((p) => p.value === policy)?.hint}</p>
        </fieldset>

        <button
          type="submit"
          disabled={!text.trim() || state === "busy"}
          className="min-h-12 rounded-[var(--radius-control)] bg-brand px-4 font-bold text-white transition-colors duration-150 hover:bg-brand-dark disabled:cursor-not-allowed disabled:border disabled:border-line disabled:bg-ground disabled:text-ink-3"
        >
          {state === "busy" ? "در حال مقایسهٔ فروشگاه‌ها…" : "ساختن ارزان‌ترین سفارش"}
        </button>
        {state === "toolong" && (
          <p role="alert" className="rounded-[var(--radius-control)] bg-flag-tint p-3 text-sm text-flag">
            لیست بیش از حد بلند است. حداکثر {toFaDigits(MAX_LINES)} ردیف و {toFaDigits(MAX_CHARS)} نویسه پذیرفته می‌شود؛ لیست را کوتاه‌تر کنید یا
            در چند بخش بفرستید.
          </p>
        )}
        {state === "error" && (
          <p role="alert" className="rounded-[var(--radius-control)] bg-flag-tint p-3 text-sm text-flag">
            {message}
          </p>
        )}
      </form>

      <div aria-live="polite">{plan ? <PlanView plan={plan} /> : <EmptyPlan />}</div>
    </div>
  );
}

function EmptyPlan() {
  return (
    <div className="rounded-[var(--radius-label)] border border-dashed border-line-strong p-6 text-sm leading-7 text-ink-2">
      <p className="font-bold text-ink">سفارش اینجا ساخته می‌شود.</p>
      <p>
        برای هر فروشگاه یک بستهٔ ارسالی می‌بینید با قطعه‌هایی که از آن می‌خرید، قیمت هر ردیف و دلیل انتخاب آن. یکی از
        نمونه‌ها را بزنید تا ببینید.
      </p>
    </div>
  );
}

export function PlanView({ plan }: { plan: BomPlan }) {
  const naive = plan.baselines.cheapest_each_item;
  const saved = naive ? naive.total - plan.total : 0;
  const byShop = Object.entries(plan.shops).sort((a, b) => b[1].items - a[1].items);

  return (
    <div className="flex flex-col gap-4">
      <section aria-label="جمع سفارش" className="rounded-[var(--radius-label)] bg-shell p-5 text-shell-ink">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="text-sm text-shell-muted">جمع کل با ارسال</div>
            <div className="num text-[clamp(1.75rem,5vw,2.5rem)] font-black leading-tight">
              {formatToman(plan.total)} <span className="text-base font-bold text-shell-muted">تومان</span>
            </div>
          </div>
          <dl className="flex flex-wrap gap-x-6 gap-y-1 text-sm">
            <Stat label="قطعه‌ها" value={formatTomanShort(plan.items_total)} />
            <Stat label="ارسال" value={formatTomanShort(plan.shipping_total)} />
            <Stat label="بستهٔ ارسالی" value={toFaDigits(byShop.length)} />
          </dl>
        </div>
        {naive && saved > 0 && (
          <p className="mt-3 border-t border-white/15 pt-3 text-sm text-shell-muted">
            اگر هر قطعه را از ارزان‌ترین فروشگاهش بخرید، {toFaDigits(naive.shops)} بستهٔ جدا و{" "}
            <span className="num font-bold text-shell-ink">{formatToman(naive.total)}</span> تومان می‌شود؛ این ترکیب{" "}
            <span className="num font-bold text-shell-ink">{formatToman(saved)}</span> تومان ارزان‌تر است.
          </p>
        )}
      </section>

      {plan.unavailable.length > 0 && (
        <div className="flex gap-2 rounded-[var(--radius-label)] bg-flag-tint p-4 text-sm text-ink">
          <TriangleAlert className="mt-1 size-4 shrink-0 text-flag" aria-hidden />
          <p>
            این ردیف‌ها در هیچ فروشگاهی موجود نبود و در جمع حساب نشده‌اند:{" "}
            {plan.unavailable.map((u, i) => (
              <span key={u}>
                {i > 0 && "، "}
                <b dir="auto">{u}</b>
              </span>
            ))}
          </p>
        </div>
      )}

      {byShop.map(([shop, info]) => (
        <Parcel
          key={shop}
          shop={shop}
          items={info.items}
          shipping={info.shipping}
          freeOver={plan.free_shipping[shop]}
          lines={plan.lines.filter((l) => l.choice?.shop === shop)}
        />
      ))}

      <p className="text-xs leading-6 text-ink-3">
        هزینهٔ ارسال هر فروشگاه {formatToman(plan.shipping_default)} تومان فرض شده (بیشتر فروشگاه‌ها هزینه را اعلام
        نکرده‌اند)؛ آی‌سی‌کالا از ۵ میلیون و ECA از ۱۰ میلیون تومان به بالا رایگان می‌فرستند. فروشنده‌های داخل یک فروشگاه
        یک بسته حساب شده‌اند. قیمت‌ها را پیش از خرید در خود فروشگاه بررسی کنید.
      </p>
    </div>
  );
}

function Parcel({
  shop,
  items,
  shipping,
  freeOver,
  lines,
}: {
  shop: string;
  items: number;
  shipping: number;
  freeOver?: number;
  lines: BomLine[];
}) {
  const name = SHOP_NAMES[shop] ?? shop;
  return (
    <section aria-label={`بستهٔ ${name}`} className="overflow-hidden rounded-[var(--radius-label)] border border-line bg-label">
      <header className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-ground px-4 py-3">
        <h3 className="flex items-center gap-2 font-extrabold text-ink">
          <Package className="size-[18px] text-ink-2" aria-hidden />
          {name}
          <span className="text-sm font-semibold text-ink-3">{toFaDigits(lines.length)} ردیف</span>
        </h3>
        <div className="text-sm text-ink-2">
          <span className="num font-bold text-ink">{formatToman(items)}</span> تومان
          <span className="mx-1.5 text-ink-3">+</span>
          {shipping === 0 ? (
            <span className="font-semibold text-brand-dark">ارسال رایگان</span>
          ) : (
            <span>
              ارسال <span className="num">{formatToman(shipping)}</span>
              {freeOver && items < freeOver ? (
                <span className="text-ink-3"> (رایگان از {formatTomanShort(freeOver)})</span>
              ) : null}
            </span>
          )}
        </div>
      </header>
      <ul>
        {lines.map((l) => (
          <LineRow key={`${l.line.raw}-${l.part_key}`} line={l} choice={l.choice!} />
        ))}
      </ul>
    </section>
  );
}

function LineRow({ line, choice }: { line: BomLine; choice: BomChoice }) {
  const band = authBand(choice.authenticity);
  const title = (line.part_name ?? line.line.query).split(" · ")[0];
  const form = (line.part_key?.split(":")[0] ?? "unknown") as Form;
  return (
    <li className="grid gap-2 border-t border-line px-4 py-3 first:border-t-0 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center">
      <div className="min-w-0">
        <div className="flex flex-wrap items-center gap-2">
          <span className="num text-sm font-bold text-ink-2">{toFaDigits(line.line.qty)}×</span>
          {line.part_key ? (
            <Link href={partHref(line.part_key)} className="rounded hover:opacity-85">
              <PartName name={line.part_name ?? line.line.query} form={form} size="sm" />
            </Link>
          ) : (
            <span className="font-bold">{title}</span>
          )}
          <span
            className={`rounded-[4px] px-1.5 text-xs font-bold leading-5 ${
              band === "orig" ? "bg-orig text-white" : band === "copy" ? "bg-copy text-white" : "bg-unk-tint text-ink-2 ring-1 ring-line-strong"
            }`}
          >
            {AUTH_NAMES[choice.authenticity]}
          </span>
          {choice.seller && <span className="text-xs text-ink-3">فروشنده: {choice.seller}</span>}
        </div>
        <p className="mt-1 text-xs leading-6 text-ink-3">
          <Why line={line} choice={choice} />
        </p>
      </div>
      <div className="flex items-center justify-between gap-3 sm:justify-end">
        <div className="text-end">
          <div className="num font-extrabold text-ink">{formatToman(choice.total)}</div>
          <div className="text-xs text-ink-3">
            هر عدد <span className="num">{formatToman(choice.unit_price)}</span>
          </div>
        </div>
        <a
          href={choice.url}
          target="_blank"
          rel="noopener noreferrer nofollow"
          aria-label={`باز کردن ${title} در فروشگاه`}
          className="flex size-10 items-center justify-center rounded-[var(--radius-control)] border border-line-strong text-ink-2 hover:border-brand hover:text-ink"
        >
          <ExternalLink className="size-4" aria-hidden />
        </a>
      </div>
    </li>
  );
}

function Why({ line, choice }: { line: BomLine; choice: BomChoice }) {
  const bits: string[] = [];
  if (line.why?.cheapest) {
    bits.push(`ارزان‌ترین از بین ${toFaDigits(line.why.offers_compared)} پیشنهاد`);
  } else if (line.why) {
    bits.push(
      `${SHOP_NAMES[line.why.cheaper_shop] ?? line.why.cheaper_shop} برای این ردیف ${formatToman(line.why.cheaper_by)} تومان ارزان‌تر است، ولی خرید از همین بسته هزینهٔ ارسال بیشتری را حذف می‌کند`,
    );
  }
  for (const n of choice.notes) {
    if (n.kind === "pack") bits.push(`فروش در بستهٔ ${toFaDigits(n.value)} عددی`);
    if (n.kind === "break") bits.push(`قیمت عمده از ${toFaDigits(n.value)} عدد`);
    if (n.kind === "min_order") bits.push(`حداقل سفارش ${toFaDigits(n.value)} ${n.packs ? "بسته" : "عدد"}`);
    if (n.kind === "extra") bits.push(`${toFaDigits(n.value)} عدد اضافه می‌ماند`);
  }
  return <>{bits.join(" · ")}</>;
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <dt className="text-xs text-shell-muted">{label}</dt>
      <dd className="num font-bold">{value}</dd>
    </div>
  );
}
