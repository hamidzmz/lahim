"use client";

import Link from "next/link";

/** Error boundary. A client component, so it cannot use the async server SiteHeader; it draws a plain bar. */
export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  return (
    <>
      <header className="border-b border-line bg-label">
        <div className="mx-auto flex max-w-[1360px] items-center px-5 py-3">
          <Link href="/" className="text-xl font-black text-ink">
            لحیم
          </Link>
        </div>
      </header>
      <main id="main" className="mx-auto max-w-3xl px-4 py-16">
        <h1 className="text-2xl font-black text-ink">فعلاً نمی‌توانیم قیمت‌ها را نشان دهیم</h1>
        <p className="mt-2 text-ink-2">ارتباط با سرور برقرار نشد. چند لحظهٔ دیگر دوباره امتحان کنید.</p>
        <button
          type="button"
          onClick={reset}
          className="mt-6 inline-flex min-h-11 items-center rounded-[var(--radius-control)] bg-brand px-4 font-bold text-white"
        >
          تلاش دوباره
        </button>
      </main>
    </>
  );
}
