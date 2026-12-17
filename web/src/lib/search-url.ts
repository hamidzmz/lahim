/** Search state lives in the URL (shareable, back-button safe). */

export type SearchState = Partial<
  Record<"q" | "category" | "form" | "package" | "shop" | "sort" | "page" | "in_stock" | "original_only", string>
>;

export const STATE_KEYS = ["q", "category", "form", "package", "shop", "sort", "page", "in_stock", "original_only"] as const;

export function searchHref(state: SearchState, patch: SearchState = {}): string {
  const next = new URLSearchParams();
  const merged: SearchState = { ...state, ...patch };
  // Any filter change returns to page 1.
  if (Object.keys(patch).some((k) => k !== "page")) delete merged.page;
  for (const k of STATE_KEYS) {
    const v = merged[k];
    if (v) next.set(k, v);
  }
  const qs = next.toString();
  return qs ? `/search?${qs}` : "/search";
}

export function pickState(params: Record<string, string | string[] | undefined>): SearchState {
  const out: SearchState = {};
  for (const k of STATE_KEYS) {
    const v = params[k];
    if (typeof v === "string" && v.trim()) out[k] = v.trim();
  }
  return out;
}
