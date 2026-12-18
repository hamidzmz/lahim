import type { Metadata, Viewport } from "next";
import "./globals.css";

import { SiteFooter } from "@/components/site-footer";

// Every page reads live prices from the API: render per request (API responses are still cached by fetch),
// never prerender at build time, when the API is not running (e.g. inside the Docker build).
export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { default: "لحیم | جست‌وجوی قطعات الکترونیکی", template: "%s | لحیم" },
  description:
    "قیمت هر قطعهٔ الکترونیکی در فروشگاه‌های ایران، جدا برای اصل و کپی، به‌ازای هر عدد؛ و ارزان‌ترین سفارش کامل برای لیست قطعات.",
};

export const viewport: Viewport = {
  themeColor: "#f5f7fa",
  width: "device-width",
  initialScale: 1,
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fa" dir="rtl">
      <body className="antialiased">
        <a
          href="#main"
          className="sr-only focus:not-sr-only focus:fixed focus:start-3 focus:top-3 focus:z-50 focus:rounded-md focus:bg-white focus:px-3 focus:py-2 focus:font-bold"
        >
          رفتن به محتوا
        </a>
        {children}
        <SiteFooter />
      </body>
    </html>
  );
}
