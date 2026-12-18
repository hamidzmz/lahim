"use client";

import { useState } from "react";

import type { Form } from "@/lib/api";

import { PartImage } from "./part-image";

/** Photos the shops use for this part (one per shop listing, de-duplicated), with thumbnails. */
export function Gallery({ images, fallback, form }: { images: string[]; fallback: string; form?: Form }) {
  const [current, setCurrent] = useState(0);
  if (images.length === 0) return <PartImage src="" fallback={fallback} form={form} size="lg" />;
  return (
    <div className="flex flex-col items-center gap-2">
      <PartImage src={images[current]} fallback={fallback} form={form} size="lg" key={images[current]} priority />
      {images.length > 1 && (
        <div className="flex gap-1.5" role="group" aria-label="عکس‌های دیگر">
          {images.slice(0, 5).map((src, i) => (
            <button
              key={src}
              type="button"
              onClick={() => setCurrent(i)}
              aria-pressed={i === current}
              aria-label={`عکس ${i + 1}`}
              className={`rounded-[var(--radius-label)] p-0.5 ring-offset-1 ${i === current ? "ring-2 ring-brand" : "opacity-80 hover:opacity-100"}`}
            >
              <PartImage src={src} fallback={fallback} form={form} size="sm" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
