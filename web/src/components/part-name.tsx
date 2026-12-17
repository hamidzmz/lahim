import type { Form } from "@/lib/api";
import { describePart } from "@/lib/labels";
import { PartNumber } from "./part-number";

/**
 * Part identity: Latin code in the black block, Persian description beside it. `oneLine` keeps both on a
 * single line on phones (the description truncates; the full text is on the part page and in the tooltip).
 */
export function PartName({
  name,
  form,
  size = "md",
  oneLine = false,
}: {
  name: string;
  form: Form;
  size?: "sm" | "md" | "lg";
  oneLine?: boolean;
}) {
  const { code, text } = describePart(name, form);
  const textSize = size === "lg" ? "text-[clamp(1.25rem,4vw,1.75rem)] font-black" : size === "md" ? "text-base font-bold" : "text-sm font-bold";
  return (
    <span
      className={`items-center gap-x-2 gap-y-1 ${oneLine ? "flex min-w-0 flex-nowrap sm:inline-flex sm:flex-wrap" : "inline-flex flex-wrap"}`}
    >
      {code && <PartNumber size={size}>{code}</PartNumber>}
      {text && (
        <span className={`${textSize} text-ink ${oneLine ? "min-w-0 truncate sm:whitespace-normal" : ""}`} title={oneLine ? text : undefined}>
          {text}
        </span>
      )}
    </span>
  );
}
