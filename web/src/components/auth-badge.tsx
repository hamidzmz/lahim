import { BadgeCheck, CircleHelp, Copy, type LucideIcon } from "lucide-react";
import type { Authenticity } from "@/lib/api";
import { AUTH_NAMES, authBand, type AuthBand } from "@/lib/labels";

/** Each authenticity class has its own icon, so the three never depend on colour alone. */
export const AUTH_ICON: Record<AuthBand, LucideIcon> = { orig: BadgeCheck, copy: Copy, unk: CircleHelp };
export const AUTH_MARK: Record<AuthBand, string> = { orig: "text-orig-mark", copy: "text-copy-mark", unk: "text-unk-mark" };

export function AuthIcon({ band, className = "size-3.5" }: { band: AuthBand; className?: string }) {
  const Icon = AUTH_ICON[band];
  return <Icon className={`shrink-0 ${AUTH_MARK[band]} ${className}`} strokeWidth={2.25} aria-hidden />;
}

/** One status-badge style for authenticity everywhere: tint, matching line, coloured word and icon. */
const STYLE: Record<AuthBand, string> = {
  orig: "border-orig-line bg-orig-tint text-orig",
  copy: "border-copy-line bg-copy-tint text-copy",
  unk: "border-unk-line bg-unk-tint text-unk",
};

export function AuthBadge({ authenticity }: { authenticity: Authenticity }) {
  const b = authBand(authenticity);
  return (
    <span className={`inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-md border px-2 text-xs font-bold leading-6 ${STYLE[b]}`}>
      <AuthIcon band={b} />
      {AUTH_NAMES[authenticity]}
    </span>
  );
}
