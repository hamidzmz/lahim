"use client";

import { useState } from "react";

/**
 * A shop's product photo, shown on white like the photo on a parts-bin label. Photos come through our
 * API's cached image proxy (/api/img), never hot-linked; one that fails to load falls back to the package
 * name, never a broken-image icon.
 */
export function PartImage({
  src,
  fallback,
  size = "md",
}: {
  src?: string | null;
  fallback?: string;
  size?: "sm" | "md" | "lg";
}) {
  const [failed, setFailed] = useState(false);
  const box = size === "lg" ? "size-24 sm:size-36" : size === "md" ? "size-12 sm:size-20" : "size-10";
  const show = src && !failed;
  return (
    <div
      className={`${box} flex shrink-0 items-center justify-center overflow-hidden rounded-[var(--radius-label)] border border-line bg-white`}
    >
      {show ? (
        // Remote shop images of unknown size: a plain img keeps them out of the Next image optimizer.
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={`/api/img?url=${encodeURIComponent(src)}`}
          alt=""
          loading="lazy"
          decoding="async"
          referrerPolicy="no-referrer"
          onError={() => setFailed(true)}
          className="size-full object-contain p-1"
        />
      ) : (
        <span className="ltr px-1 text-center text-xs font-bold text-ink-3">{fallback || "—"}</span>
      )}
    </div>
  );
}
