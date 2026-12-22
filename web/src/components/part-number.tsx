/** The part number as an identity chip: bold Latin on a cool tint, always left-to-right. */

type Size = "sm" | "md" | "lg";

const SIZES: Record<Size, string> = {
  sm: "text-sm px-2 py-0.5",
  md: "text-[1.0625rem] px-2.5 py-0.5",
  lg: "text-[clamp(1.5rem,5.5vw,2.25rem)] leading-tight px-3 py-1",
};

export function PartNumber({ children, size = "md" }: { children: string; size?: Size }) {
  return (
    <span
      className={`ltr inline-block max-w-full shrink-0 overflow-hidden text-ellipsis whitespace-nowrap rounded-lg border border-chip-line bg-chip font-extrabold tracking-[0.01em] text-ink ${SIZES[size]}`}
      translate="no"
      title={children}
    >
      {children}
    </span>
  );
}
