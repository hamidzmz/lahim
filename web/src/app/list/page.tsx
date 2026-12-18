import type { Metadata } from "next";

import { ListTool } from "@/components/list-tool";
import { SiteHeader } from "@/components/site-header";

export const metadata: Metadata = { title: "لیست من و سفارش بهینه" };

type Search = Promise<Record<string, string | string[] | undefined>>;

export default async function ListPage({ searchParams }: { searchParams: Search }) {
  const { mode } = await searchParams;
  return (
    <>
      <SiteHeader />
      <main id="main" className="mx-auto max-w-[1360px] px-4 pb-6 pt-6 sm:px-5">
        <h1 className="text-2xl font-black text-ink">ارزان‌ترین سفارش کامل برای لیست قطعات</h1>
        <p className="mt-1 max-w-[72ch] text-sm leading-7 text-ink-2">
          برای هر ردیف همهٔ فروشگاه‌ها را می‌سنجیم و ترکیبی را انتخاب می‌کنیم که جمع قیمت و هزینهٔ ارسال کمترین شود؛ گاهی
          خرید یک قطعهٔ کمی گران‌تر از همان فروشگاه، یک بستهٔ ارسالی را حذف می‌کند.
        </p>
        <ListTool initialMode={mode === "paste" ? "paste" : mode === "upload" ? "upload" : "list"} />
      </main>
    </>
  );
}
