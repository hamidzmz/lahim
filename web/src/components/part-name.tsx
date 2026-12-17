import type { Form } from "@/lib/api";
import { describePart } from "@/lib/labels";
import { PartNumber } from "./part-number";

/** Part identity: Latin code in the black block, Persian description beside it. */
export function PartName({ name, form, size = "md" }: { name: string; form: Form; size?: "sm" | "md" | "lg" }) {
  const { code, text } = describePart(name, form);
  const textSize = size === "lg" ? "text-[clamp(1.25rem,4vw,1.75rem)] font-black" : size === "md" ? "text-base font-bold" : "text-sm font-bold";
  return (
    <span className="inline-flex flex-wrap items-center gap-x-2 gap-y-1">
      {code && <PartNumber size={size}>{code}</PartNumber>}
      {text && <span className={`${textSize} text-ink`}>{text}</span>}
    </span>
  );
}
