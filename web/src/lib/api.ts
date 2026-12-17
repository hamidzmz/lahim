/** Typed access to the FastAPI service. Server code calls it directly; the browser goes through /api. */

export type Form = "chip" | "module" | "board" | "passive" | "accessory" | "unknown";
export type Authenticity = "original" | "genuine" | "copy" | "unknown" | "refurbished";

export interface PartSummary {
  part_key: string;
  form: Form;
  name: string;
  family: string;
  package: string;
  offers: number;
  shops: number;
  in_stock_offers: number;
  in_stock_shops: number;
  from_original: number | null;
  from_copy: number | null;
  from_unknown: number | null;
  from_any: number | null;
  flagged_offers: number;
  confidence: number;
  image_url: string;
}

export interface Variant {
  part_key: string;
  package: string;
  shops: number;
  from_any: number | null;
}

export interface SearchHit extends PartSummary {
  score: number;
  matched_by: "part number" | "value" | "model" | "text";
  variants: Variant[];
}

export interface SearchResult {
  query: string;
  total: number;
  results: SearchHit[];
  facets: { form?: Record<string, number>; package?: Record<string, number> };
}

export interface PriceBreak {
  min_qty: number;
  unit_price_toman: number;
}

export interface Offer {
  shop: string;
  seller: string;
  title: string;
  url: string;
  price_toman: number | null;
  unit_price_toman: number | null;
  pack_qty: number;
  in_stock: number | null;
  stock_qty: number | null;
  min_qty: number;
  price_breaks: PriceBreak[];
  authenticity: Authenticity;
  authenticity_raw: string;
  datasheet_url: string;
  image_url: string;
  price_flag: "" | "too_low" | "too_high";
  confidence: number;
  reason: string;
  fetched_at: string;
  attrs: Record<string, string>;
}

/** The part endpoint replaces the summary's offer count with the offers themselves. */
export interface PartDetail extends Omit<PartSummary, "offers"> {
  variants: Variant[];
  offers: Offer[];
}

export interface Stats {
  offers: number;
  shops: number;
  parts: number;
  parts_in_3plus_shops: number;
  last_crawl: string;
}

export interface BomChoice {
  shop: string;
  seller: string;
  title: string;
  url: string;
  authenticity: Authenticity;
  units: number;
  pieces: number;
  unit_price: number;
  total: number;
  notes: { kind: "pack" | "break" | "min_order" | "extra"; value: number; packs?: boolean }[];
}

export type BomWhy =
  | { cheapest: true; offers_compared: number }
  | { cheapest: false; offers_compared: number; cheaper_shop: string; cheaper_by: number; parcels: number };

export interface BomLine {
  line: { qty: number; query: string; note: string; raw: string };
  part_key: string | null;
  part_name: string | null;
  alternatives: { part_key: string; name: string }[];
  choice: BomChoice | null;
  why: BomWhy | null;
}

export interface BomPlan {
  policy: "any" | "no_copy" | "original";
  lines: BomLine[];
  shops: Record<string, { items: number; shipping: number; lines: number }>;
  items_total: number;
  shipping_total: number;
  total: number;
  unavailable: string[];
  baselines: {
    cheapest_each_item: { total: number; shops: number } | null;
    best_single_shop: { shop: string; total: number } | null;
  };
  shipping_default: number;
  free_shipping: Record<string, number>;
}

export class ApiError extends Error {
  constructor(public status: number) {
    super(`api ${status}`);
  }
}

function base(): string {
  // Server-side rendering talks to the API directly; the browser uses the same-origin rewrite.
  return typeof window === "undefined" ? process.env.API_URL ?? "http://127.0.0.1:8000" : "";
}

async function get<T>(path: string, revalidate = 60): Promise<T> {
  const res = await fetch(`${base()}${path}`, { next: { revalidate } });
  if (!res.ok) throw new ApiError(res.status);
  return res.json() as Promise<T>;
}

export interface SearchParams {
  q: string;
  form?: string;
  package?: string;
  in_stock?: boolean;
  original_only?: boolean;
}

export function searchParts(params: SearchParams): Promise<SearchResult> {
  const qs = new URLSearchParams({ q: params.q, limit: "40" });
  if (params.form) qs.set("form", params.form);
  if (params.package) qs.set("package", params.package);
  if (params.in_stock) qs.set("in_stock", "true");
  if (params.original_only) qs.set("original_only", "true");
  return get<SearchResult>(`/api/search?${qs}`);
}

export function getPart(key: string): Promise<PartDetail> {
  return get<PartDetail>(`/api/parts/${encodeURIComponent(key)}`);
}

export function getStats(): Promise<Stats> {
  return get<Stats>("/api/stats", 3600);
}

export async function optimizeBom(text: string, policy: BomPlan["policy"]): Promise<BomPlan> {
  const res = await fetch(`${base()}/api/bom`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, policy }),
  });
  if (!res.ok) throw new ApiError(res.status);
  return res.json() as Promise<BomPlan>;
}

export function partHref(key: string): string {
  return `/part/${encodeURIComponent(key)}`;
}
