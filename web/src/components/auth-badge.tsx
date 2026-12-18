import type { Authenticity } from "@/lib/api";
import { AUTH_NAMES, authBand, type AuthBand } from "@/lib/labels";

/** One status-badge style for authenticity everywhere: tint, matching line, coloured word and dot. */
const STYLE: Record<AuthBand, { box: string; dot: string }> = {
  orig: { box: "border-orig-line bg-orig-tint text-orig", dot: "bg-orig" },
  copy: { box: "border-copy-line bg-copy-tint text-copy", dot: "bg-copy" },
  unk: { box: "border-unk-line bg-unk-tint text-unk", dot: "bg-unk" },
};

export function AuthBadge({ authenticity }: { authenticity: Authenticity }) {
  const b = authBand(authenticity);
  const s = STYLE[b];
  return (
    <span className={`inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md border px-2 text-xs font-bold leading-6 ${s.box}`}>
      <span className={`size-1.5 shrink-0 rounded-full ${s.dot}`} aria-hidden />
      {AUTH_NAMES[authenticity]}
    </span>
  );
}
