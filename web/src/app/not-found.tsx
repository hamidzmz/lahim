import Link from "next/link";

import { SiteHeader } from "@/components/site-header";

export default function NotFound() {
  return (
    <>
      <SiteHeader />
      <main id="main" className="mx-auto max-w-3xl px-4 py-16">
        <h1 className="text-2xl font-black text-ink">این صفحه پیدا نشد</h1>
        <p className="mt-2 text-ink-2">
          ممکن است این قطعه دیگر در هیچ فروشگاهی نباشد یا نشانی اشتباه باشد. شمارهٔ قطعه را دوباره جست‌وجو کنید.
        </p>
        <Link href="/" className="mt-6 inline-flex min-h-11 items-center rounded-[var(--radius-control)] bg-brand px-4 font-bold text-white">
          رفتن به جست‌وجو
        </Link>
      </main>
    </>
  );
}
