/** The reel label's identity block: the part number in white on black, always left-to-right. */

type Size = "sm" | "md" | "lg";

const SIZES: Record<Size, string> = {
  sm: "text-sm px-2 py-0.5",
  md: "text-lg px-2.5 py-0.5",
  lg: "text-[clamp(1.75rem,6vw,2.75rem)] leading-tight px-3.5 py-1",
};

export function PartNumber({ children, size = "md" }: { children: string; size?: Size }) {
  return (
    <span
      className={`ltr inline-block shrink-0 whitespace-nowrap rounded-[4px] bg-ink font-extrabold tracking-[0.01em] text-white ${SIZES[size]}`}
      translate="no"
    >
      {children}
    </span>
  );
}
