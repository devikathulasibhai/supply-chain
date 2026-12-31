// The Inventory page's only API module (constitution §3.3.2): the stock list, one product's
// details and the inventory agent's explanation. Every number comes from the server.

export type StatusKey =
  | "out_of_stock"
  | "low_stock"
  | "future_risk"
  | "not_enough_data"
  | "overstocked"
  | "healthy";

export type ActionKey =
  | "order_now"
  | "order_soon"
  | "wait_for_incoming"
  | "reduce_or_pause"
  | "no_action"
  | "not_enough_data";

export interface Category {
  key: string;
  name: string;
}

export interface StatusCount {
  status: StatusKey;
  label: string;
  count: number;
}

export interface PositionRow {
  store_id: string;
  product_id: string;
  category: Category;
  location: string;
  available: number;
  expected_28: number | null;
  daily_demand: number | null;
  days_left: number | null;
  status: StatusKey;
  status_label: string;
  action: ActionKey;
  action_label: string;
  quantity: number | null;
  order_by: string | null;
  missing: string[];
  summary: string;
}

export interface Limits {
  cover_days: number;
  lookahead_days: number;
  overstock_days: number;
  safety_factor: number;
  order_soon_days: number;
}

export interface InventoryList {
  data_date: string;
  stock_date: string;
  simulated_note: string;
  coverage: { products: number; locations: number; positions: number };
  counts: StatusCount[];
  matching: number;
  page: number;
  page_size: number;
  pages: number;
  filters: { statuses: StatusCount[]; categories: Category[]; locations: string[] };
  limits: Limits;
  positions: PositionRow[];
}

export interface PositionDetail extends PositionRow {
  stock_date: string;
  simulated_note: string;
  on_hand: number;
  reserved: number | null;
  units_sold_28: number;
  lead_time: number | null;
  lead_demand: number | null;
  cover_demand: number | null;
  safety_stock: number | null;
  reorder_point: number | null;
  incoming: { ordered_on: string; arrives_on: string; units: number }[];
  incoming_units: number;
  runs_out_on: string | null;
  inputs: { name: string; value: string; source: "Recorded" | "Estimate" | "Simulated" }[];
  quantity_parts: { label: string; units: number }[];
  quantity_before_rounding: number | null;
  why_no_order: string | null;
  limits: Limits;
}

export interface Explanation {
  status: "ready" | "not_enough_data" | "no_explanation" | "unavailable";
  explanation: string | null;
  ai_generated: boolean;
  action: ActionKey;
  action_label: string;
  quantity: number | null;
  order_by: string | null;
  simulated_note: string;
  suggestion_only: string;
}

export interface InventoryQuery {
  status: StatusKey | "";
  category: string;
  location: string;
  q: string;
  page: number;
}

export const NO_QUERY: InventoryQuery = { status: "", category: "", location: "", q: "", page: 1 };

/** Error kinds the components act on; never HTTP codes or server text (constitution §3.3.3). */
export type InventoryErrorKind = "unavailable" | "invalid-filter" | "not-found";

export class InventoryError extends Error {
  constructor(public readonly kind: InventoryErrorKind) {
    super(kind);
    this.name = "InventoryError";
  }
}

const BASE = "/api/inventory/positions";

export function inventoryQuery(query: InventoryQuery): string {
  const params = new URLSearchParams();
  if (query.status) params.set("status", query.status);
  if (query.category) params.set("category", query.category);
  if (query.location) params.set("location", query.location);
  if (query.q.trim()) params.set("q", query.q.trim());
  if (query.page > 1) params.set("page", String(query.page));
  const text = params.toString();
  return text ? `?${text}` : "";
}

const STATUS_KEYS: readonly string[] = [
  "out_of_stock",
  "low_stock",
  "future_risk",
  "not_enough_data",
  "overstocked",
  "healthy",
];

/** The query from the address (so a filtered list can be linked to). */
export function parseInventoryQuery(search: string): InventoryQuery {
  const params = new URLSearchParams(search);
  const status = params.get("status") ?? "";
  const page = Number.parseInt(params.get("page") ?? "1", 10);
  return {
    status: STATUS_KEYS.includes(status) ? (status as StatusKey) : "",
    category: params.get("category") ?? "",
    location: params.get("location") ?? "",
    q: params.get("q") ?? "",
    page: Number.isFinite(page) && page > 0 ? page : 1,
  };
}

function isAbort(error: unknown): boolean {
  return typeof error === "object" && error !== null && (error as { name?: unknown }).name === "AbortError";
}

async function request<T>(url: string, init: RequestInit, valid: (body: unknown) => body is T): Promise<T> {
  try {
    const response = await fetch(url, init);
    if (response.status === 422) {
      const body = (await response.json().catch(() => null)) as { detail?: { code?: string } } | null;
      const code = body?.detail?.code;
      throw new InventoryError(code === "INVALID_FILTER" ? "invalid-filter" : code === "POSITION_NOT_FOUND" ? "not-found" : "unavailable");
    }
    if (!response.ok) throw new InventoryError("unavailable");
    const body: unknown = await response.json();
    if (!valid(body)) throw new InventoryError("unavailable");
    return body;
  } catch (error) {
    if (isAbort(error)) throw error;
    if (error instanceof InventoryError) throw error;
    throw new InventoryError("unavailable");
  }
}

function isObject(body: unknown): body is Record<string, unknown> {
  return typeof body === "object" && body !== null;
}

function isList(body: unknown): body is InventoryList {
  return isObject(body) && Array.isArray(body.positions) && Array.isArray(body.counts) && typeof body.matching === "number";
}

function isDetail(body: unknown): body is PositionDetail {
  return isObject(body) && typeof body.product_id === "string" && Array.isArray(body.inputs);
}

function isExplanation(body: unknown): body is Explanation {
  return isObject(body) && typeof body.status === "string" && typeof body.action_label === "string";
}

export function fetchInventory(query: InventoryQuery, signal?: AbortSignal): Promise<InventoryList> {
  return request(`${BASE}${inventoryQuery(query)}`, { signal }, isList);
}

function positionUrl(storeId: string, productId: string): string {
  return `${BASE}/${encodeURIComponent(storeId)}/${encodeURIComponent(productId)}`;
}

export function fetchPosition(storeId: string, productId: string, signal?: AbortSignal): Promise<PositionDetail> {
  return request(positionUrl(storeId, productId), { signal }, isDetail);
}

/** Only when a product is opened: the inventory agent's explanation (it may use AI). */
export function fetchExplanation(storeId: string, productId: string, signal?: AbortSignal): Promise<Explanation> {
  return request(`${positionUrl(storeId, productId)}/explanation`, { method: "POST", signal }, isExplanation);
}

// --- display formats -----------------------------------------------------------------------

const counts = new Intl.NumberFormat("en-GB");
const decimals = new Intl.NumberFormat("en-GB", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
const longDates = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

export function formatCount(value: number): string {
  return counts.format(value);
}

export function formatDecimal(value: number): string {
  return decimals.format(value);
}

export function formatLongDate(isoDate: string): string {
  return longDates.format(new Date(`${isoDate}T00:00:00Z`));
}

/** "4.0 days"; "N/A" with no expected demand; "—" when it cannot be worked out. */
export function formatDaysLeft(row: Pick<PositionRow, "days_left" | "daily_demand">): string {
  if (row.days_left !== null) return `${formatDecimal(row.days_left)} days`;
  return row.daily_demand === 0 ? "N/A" : "—";
}

export function formatUnits(value: number): string {
  return `${formatDecimal(value)} units`;
}

/** "1 unit", "5 units". */
export function formatUnitCount(value: number): string {
  return `${formatCount(value)} ${value === 1 ? "unit" : "units"}`;
}

export function shortId(id: string): string {
  return id.slice(0, 8);
}

export function categoryLabel(name: string): string {
  return name.length > 0 ? name[0].toUpperCase() + name.slice(1) : name;
}
