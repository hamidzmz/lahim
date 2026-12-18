"use client";

import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { cn } from "@/lib/utils";

export type SelectOption = { label: string; value: string };

/** The one dropdown used across Lahim (the platform's AppSelect: shadcn Select on Base UI). */
export function AppSelect({
  id,
  label,
  value,
  onValueChange,
  options,
  size = "default",
  className,
  triggerClassName,
}: {
  id?: string;
  /** Accessible name; a visible label, when there is one, is drawn by the caller. */
  label: string;
  value: string;
  onValueChange: (value: string) => void;
  options: SelectOption[];
  size?: "sm" | "default";
  className?: string;
  triggerClassName?: string;
}) {
  const selectedLabel = options.find((o) => o.value === value)?.label ?? "";
  return (
    <div className={cn("min-w-0", className)}>
      <Select items={options} value={value} onValueChange={(next) => onValueChange(typeof next === "string" ? next : "")}>
        <SelectTrigger id={id} size={size} aria-label={label} className={cn("w-full min-w-0", triggerClassName)}>
          <SelectValue>{selectedLabel}</SelectValue>
        </SelectTrigger>
        <SelectContent>
          <SelectGroup>
            {options.map((o) => (
              <SelectItem key={o.value} value={o.value}>
                {o.label}
              </SelectItem>
            ))}
          </SelectGroup>
        </SelectContent>
      </Select>
    </div>
  );
}
