import Link from "next/link";
import { ArrowRight } from "lucide-react";

/** Back link on every detail route (ParsPardaz law). RTL: "back" points right. */
export function BackLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link
      href={href}
      className="inline-flex min-h-11 items-center gap-1.5 rounded-md text-sm font-semibold text-ink-2 hover:text-ink"
    >
      <ArrowRight className="size-4" aria-hidden />
      {children}
    </Link>
  );
}
