import type { Metadata } from "next";

import { ListTool } from "@/components/list-tool";
import { SiteHeader } from "@/components/site-header";

export const metadata: Metadata = { title: "لیست قطعات و ارزان‌ترین خرید" };

type Search = Promise<Record<string, string | string[] | undefined>>;

export default async function ListPage({ searchParams }: { searchParams: Search }) {
  const { mode } = await searchParams;
  return (
    <>
      <SiteHeader />
      <main id="main" className="mx-auto max-w-[1360px] px-4 pb-6 pt-6 sm:px-5">
        <h1 className="text-2xl font-black text-ink">ارزان‌ترین راه خرید لیست قطعات</h1>
        <p className="mt-1 max-w-[72ch] text-sm leading-7 text-ink-2">
          قیمت هر ردیف را در همهٔ فروشگاه‌ها مقایسه می‌کنیم و ترکیبی را پیشنهاد می‌دهیم که جمع قیمت قطعه‌ها و هزینهٔ ارسال
          کمترین باشد. گاهی خرید یک قطعهٔ کمی گران‌تر از فروشگاهی که بقیهٔ قطعه‌ها را هم از آن می‌خرید، در کل ارزان‌تر
          تمام می‌شود.
        </p>
        <ListTool initialMode={mode === "paste" ? "paste" : mode === "upload" ? "upload" : "list"} />
      </main>
    </>
  );
}
