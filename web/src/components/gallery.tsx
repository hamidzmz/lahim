"use client";

import { useState } from "react";

import { PartImage } from "./part-image";

/** Photos the shops use for this part (one per shop listing, de-duplicated), with thumbnails. */
export function Gallery({ images, fallback }: { images: string[]; fallback: string }) {
  const [current, setCurrent] = useState(0);
  if (images.length === 0) return <PartImage src="" fallback={fallback} size="lg" />;
  return (
    <div className="flex flex-col items-center gap-2">
      <PartImage src={images[current]} fallback={fallback} size="lg" key={images[current]} />
      {images.length > 1 && (
        <div className="flex gap-1.5" role="group" aria-label="عکس‌های دیگر">
          {images.slice(0, 5).map((src, i) => (
            <button
              key={src}
              type="button"
              onClick={() => setCurrent(i)}
              aria-pressed={i === current}
              aria-label={`عکس ${i + 1}`}
              className={`rounded-[var(--radius-label)] ring-offset-1 ${i === current ? "ring-2 ring-ink" : "opacity-80 hover:opacity-100"}`}
            >
              <PartImage src={src} fallback={fallback} size="sm" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
