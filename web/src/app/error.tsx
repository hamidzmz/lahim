"use client";

import { SiteHeader } from "@/components/site-header";

export default function ErrorPage({ reset }: { error: Error; reset: () => void }) {
  return (
    <>
      <SiteHeader />
      <main id="main" className="mx-auto max-w-3xl px-4 py-16">
        <h1 className="text-2xl font-black text-ink">اطلاعات قیمت الان در دسترس نیست</h1>
        <p className="mt-2 text-ink-2">ارتباط با سرویس قیمت برقرار نشد. چند لحظه بعد دوباره امتحان کنید.</p>
        <button
          type="button"
          onClick={reset}
          className="mt-6 inline-flex min-h-11 items-center rounded-[var(--radius-control)] bg-ink px-4 font-bold text-white"
        >
          تلاش دوباره
        </button>
      </main>
    </>
  );
}
