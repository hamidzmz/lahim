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
  category: string;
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
  offset: number;
  results: SearchHit[];
  facets: {
    form?: Record<string, number>;
    package?: Record<string, number>;
    category?: Record<string, number>;
    shop?: Record<string, number>;
  };
  category_names: Record<string, string>;
}

export interface Suggestions {
  parts: PartSummary[];
  categories: { slug: string; name: string }[];
}

export interface Category {
  slug: string;
  name: string;
  parts: number;
  in_stock: number;
  top: { part_key: string; name: string; form: Form; image_url: string }[];
}

export interface ShopStat {
  shop: string;
  offers: number;
  in_stock: number;
  parts: number;
  original: number;
  copy: number;
  last_crawl: string;
}

export interface Evidence {
  torob: { wrong_merges: number; labelled: number; rate: number; lenient_wrong_merges: number; lenient_rate: number };
  ours: { wrong_merges: number; labelled: number; rate: number; lenient_wrong_merges: number; lenient_rate: number; bcubed_recall: number };
  offers: number;
  groups: number;
  splits: { cards: number; duplicate_cards: number; duplicate_cards_same_pack: number };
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
  related: PartSummary[];
  category_name: string;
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
  constructor(
    public status: number,
    public code: string | null = null,
    public field: string | null = null,
  ) {
    super(`api ${status}${code ? ` ${code}` : ""}`);
  }
}

/** Build an ApiError from a failed response, reading the stable `code` the API sends (never its English message). */
async function apiError(res: Response): Promise<ApiError> {
  try {
    const body = (await res.json()) as { code?: string; field?: string | null };
    return new ApiError(res.status, typeof body.code === "string" ? body.code : null, body.field ?? null);
  } catch {
    return new ApiError(res.status);
  }
}

function base(): string {
  // Server-side rendering talks to the API directly; the browser uses the same-origin rewrite.
  return typeof window === "undefined" ? process.env.API_URL ?? "http://127.0.0.1:8000" : "";
}

async function get<T>(path: string, revalidate = 60): Promise<T> {
  const res = await fetch(`${base()}${path}`, { next: { revalidate } });
  if (!res.ok) throw await apiError(res);
  return res.json() as Promise<T>;
}

export interface SearchParams {
  q: string;
  form?: string;
  package?: string;
  category?: string;
  shop?: string;
  sort?: string;
  page?: number;
  in_stock?: boolean;
  original_only?: boolean;
}

export const PAGE_SIZE = 24;

export function searchParts(params: SearchParams): Promise<SearchResult> {
  const qs = new URLSearchParams({ q: params.q, limit: String(PAGE_SIZE) });
  for (const k of ["form", "package", "category", "shop", "sort"] as const) if (params[k]) qs.set(k, params[k]!);
  if (params.page && params.page > 1) qs.set("offset", String((params.page - 1) * PAGE_SIZE));
  if (params.in_stock) qs.set("in_stock", "true");
  if (params.original_only) qs.set("original_only", "true");
  return get<SearchResult>(`/api/search?${qs}`);
}

export function getCategories(): Promise<Category[]> {
  return get<Category[]>("/api/categories", 3600);
}

export function getPopular(limit = 12, category = ""): Promise<PartSummary[]> {
  const qs = new URLSearchParams({ limit: String(limit) });
  if (category) qs.set("category", category);
  return get<PartSummary[]>(`/api/popular?${qs}`, 3600);
}

export function getShopStats(): Promise<ShopStat[]> {
  return get<ShopStat[]>("/api/shop-stats", 3600);
}

export function getEvidence(): Promise<Evidence> {
  return get<Evidence>("/api/evidence", 3600);
}

export async function suggest(q: string, signal?: AbortSignal): Promise<Suggestions> {
  const res = await fetch(`/api/suggest?q=${encodeURIComponent(q)}`, { signal });
  if (!res.ok) throw await apiError(res);
  return res.json() as Promise<Suggestions>;
}

export function getPart(key: string): Promise<PartDetail> {
  return get<PartDetail>(`/api/parts/${encodeURIComponent(key)}`);
}

export function getStats(): Promise<Stats> {
  return get<Stats>("/api/stats", 3600);
}

export async function optimizeBom(
  text: string,
  policy: BomPlan["policy"],
  partKeys: Record<number, string> = {},
): Promise<BomPlan> {
  const res = await fetch(`${base()}/api/bom`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, policy, part_keys: partKeys }),
  });
  if (!res.ok) throw await apiError(res);
  return res.json() as Promise<BomPlan>;
}

export function partHref(key: string): string {
  return `/part/${encodeURIComponent(key)}`;
}

// ------------------------------------------------------------------------------------------------ BOM from a file
export interface ImportColumn {
  index: number;
  header: string;
  role: string;
  alternatives: string[];
  samples: string[];
}

export interface ImportLine {
  qty: number | null;
  query: string | null;
  note: string;
  source_row: number;
  flags: string[];
  excluded: boolean;
}

export interface ImportPreview {
  file: { kind: string; size: number };
  sheets: { name: string; rows: number; visible: boolean; chosen: boolean }[];
  header_row: number | null;
  columns: ImportColumn[];
  lines: ImportLine[];
  skipped: Record<string, number>;
  warnings: { code: string }[];
  limits: { max_lines: number; max_import_lines: number; max_rows: number; max_bytes: number };
  params: { boards: number; include_hidden: boolean; include_dnp: boolean };
}

export interface ImportOptions {
  sheet?: string;
  headerRow?: number | null;
  mapping?: Record<number, string>;
  includeHidden?: boolean;
  includeDnp?: boolean;
}

/** Upload a spreadsheet or CSV; the server reads it in memory and returns what it understood. Nothing is stored. */
export async function importBom(file: File, opts: ImportOptions = {}): Promise<ImportPreview> {
  const form = new FormData();
  form.append("file", file);
  if (opts.sheet) form.append("sheet", opts.sheet);
  if (opts.headerRow) form.append("header_row", String(opts.headerRow));
  if (opts.mapping && Object.keys(opts.mapping).length) form.append("mapping", JSON.stringify(opts.mapping));
  if (opts.includeHidden) form.append("include_hidden", "true");
  if (opts.includeDnp) form.append("include_dnp", "true");
  const res = await fetch(`${base()}/api/bom/import`, { method: "POST", body: form });
  if (!res.ok) throw await apiError(res);
  return res.json() as Promise<ImportPreview>;
}

export interface BomLineInput {
  qty: number;
  query: string;
  note?: string;
}

export async function optimizeBomLines(
  lines: BomLineInput[],
  policy: BomPlan["policy"],
  partKeys: Record<number, string> = {},
): Promise<BomPlan> {
  const res = await fetch(`${base()}/api/bom`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lines, policy, part_keys: partKeys }),
  });
  if (!res.ok) throw await apiError(res);
  return res.json() as Promise<BomPlan>;
}
