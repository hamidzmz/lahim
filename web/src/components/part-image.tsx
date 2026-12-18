"use client";

import { useEffect, useRef, useState } from "react";

import type { Form } from "@/lib/api";

/**
 * A shop's product photo, shown on white like the photo on a parts-bin label. Photos come through our
 * API's cached image proxy (/api/img), never hot-linked. The part's outline (by package, else by part type)
 * is always drawn underneath and the photo fades in over it once loaded, so a frame is never blank.
 */
export function PartImage({
  src,
  fallback,
  form,
  size = "md",
  priority = false,
}: {
  src?: string | null;
  fallback?: string;
  form?: Form;
  size?: "sm" | "md" | "lg";
  priority?: boolean;
}) {
  const [state, setState] = useState<"loading" | "ok" | "failed">("loading");
  const img = useRef<HTMLImageElement>(null);
  // A cached photo can finish loading before React attaches onLoad (server-rendered <img>): check once.
  useEffect(() => {
    const el = img.current;
    if (el?.complete) setState(el.naturalWidth > 0 ? "ok" : "failed");
  }, []);
  const box = size === "lg" ? "size-24 sm:size-36" : size === "md" ? "size-12 sm:size-20" : "size-10";
  return (
    <div
      className={`${box} relative flex shrink-0 items-center justify-center overflow-hidden rounded-[var(--radius-label)] border border-line bg-white`}
    >
      {state !== "ok" && <PartGlyph pkg={fallback ?? ""} form={form} />}
      {src && state !== "failed" && (
        // Remote shop images of unknown size: a plain img keeps them out of the Next image optimizer.
        // eslint-disable-next-line @next/next/no-img-element
        <img
          ref={img}
          src={`/api/img?url=${encodeURIComponent(src)}`}
          alt=""
          loading={priority ? "eager" : "lazy"}
          fetchPriority={priority ? "high" : "auto"}
          decoding="async"
          onLoad={() => setState("ok")}
          onError={() => setState("failed")}
          className={`absolute inset-0 size-full scale-[1.18] object-contain mix-blend-multiply transition-opacity duration-200 ${state === "ok" ? "opacity-100" : "opacity-0"}`}
        />
      )}
    </div>
  );
}

/** Outline by package (DIP, TO-220, TO-92, SMD family); without a package, by part type. */
function PartGlyph({ pkg, form }: { pkg: string; form?: Form }) {
  const p = pkg.toUpperCase();
  const stroke = { stroke: "var(--color-glyph)", strokeWidth: 1.5, fill: "none", strokeLinecap: "round" as const };
  let body: React.ReactNode;
  if (p.startsWith("TO-220") || p === "TO-247") {
    body = (
      <>
        <rect x="14" y="6" width="20" height="9" rx="1.5" {...stroke} />
        <circle cx="24" cy="10.5" r="2" {...stroke} />
        <rect x="14" y="15" width="20" height="14" rx="1" {...stroke} />
        {[18, 24, 30].map((x) => <line key={x} x1={x} y1="29" x2={x} y2="42" {...stroke} />)}
      </>
    );
  } else if (p.startsWith("TO-92")) {
    body = (
      <>
        <path d="M15 24 A9 9 0 0 1 33 24 L33 28 L15 28 Z" {...stroke} />
        {[19, 24, 29].map((x) => <line key={x} x1={x} y1="28" x2={x} y2="42" {...stroke} />)}
      </>
    );
  } else if (p === "DIP" || (!p && form === "chip")) {
    // DIP, and the generic IC outline for a chip whose package is not stated.
    body = (
      <>
        <rect x="12" y="12" width="24" height="24" rx="2" {...stroke} />
        <path d="M21 12 A3 3 0 0 0 27 12" {...stroke} />
        {[16, 21, 26, 31].map((y) => (
          <g key={y}>
            <line x1="6" y1={y} x2="12" y2={y} {...stroke} />
            <line x1="36" y1={y} x2="42" y2={y} {...stroke} />
          </g>
        ))}
      </>
    );
  } else if (p) {
    // SMD family: a flat body with short gull-wing leads on all four sides.
    body = (
      <>
        <rect x="13" y="13" width="22" height="22" rx="1.5" {...stroke} />
        <circle cx="17.5" cy="17.5" r="1.3" fill="var(--color-glyph)" />
        {[18, 24, 30].map((v) => (
          <g key={v}>
            <line x1={v} y1="8" x2={v} y2="13" {...stroke} />
            <line x1={v} y1="35" x2={v} y2="40" {...stroke} />
            <line x1="8" y1={v} x2="13" y2={v} {...stroke} />
            <line x1="35" y1={v} x2="40" y2={v} {...stroke} />
          </g>
        ))}
      </>
    );
  } else if (form === "passive") {
    // An axial resistor/capacitor body with leads.
    body = (
      <>
        <line x1="4" y1="24" x2="14" y2="24" {...stroke} />
        <rect x="14" y="18" width="20" height="12" rx="5" {...stroke} />
        <line x1="34" y1="24" x2="44" y2="24" {...stroke} />
      </>
    );
  } else {
    // Modules, boards and anything else: a small board with mounting holes and one IC.
    body = (
      <>
        <rect x="6" y="11" width="36" height="26" rx="2.5" {...stroke} />
        <circle cx="10.5" cy="15.5" r="1.6" {...stroke} />
        <circle cx="37.5" cy="32.5" r="1.6" {...stroke} />
        <rect x="18" y="18" width="12" height="12" rx="1" {...stroke} />
      </>
    );
  }
  return (
    <svg viewBox="0 0 48 48" className="size-3/4" aria-hidden>
      {body}
    </svg>
  );
}
