import { SiteHeader } from "@/components/site-header";

/** Slow-route skeleton: label-shaped placeholders, no spinner. */
export default function Loading() {
  return (
    <>
      <SiteHeader />
      <main id="main" className="mx-auto max-w-[1360px] px-4 pt-5 sm:px-5" aria-busy="true" aria-label="در حال جست‌وجو">
        <div className="mb-4 h-6 w-48 rounded bg-line/70" />
        <ol className="flex flex-col gap-2.5">
          {Array.from({ length: 6 }, (_, i) => (
            <li key={i} className="grid gap-3 rounded-[var(--radius-label)] bg-label p-4 ring-1 ring-line sm:grid-cols-[1fr_22rem]">
              <div>
                <div className="h-7 w-36 rounded bg-line" />
                <div className="mt-3 h-4 w-56 rounded bg-line/70" />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <div className="h-16 rounded-[var(--radius-label)] bg-line/50" />
                <div className="h-16 rounded-[var(--radius-label)] bg-line/50" />
              </div>
            </li>
          ))}
        </ol>
      </main>
    </>
  );
}
