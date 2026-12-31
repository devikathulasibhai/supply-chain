// Expected demand: GET /api/demand/outlook/categories (the numbers) and
// POST /api/demand/outlook/agent (the same numbers with the demand agent's explanation).
// The server works out every number; the AI only explains them. The date and count formats
// are OV-07's, so a date or a count reads the same across the overview.

import { categoryHref, formatCount, formatLongDate, formatRange, type DateRange } from "../demand/api.ts";

export { categoryHref, formatCount, formatLongDate, formatRange };
export type { DateRange };

export type Confidence = "normal" | "low";

export interface CategoryExpected {
  /** The stored category name, or "uncategorised". */
  key: string;
  /** The English name when there is one, else the stored name, else "Uncategorised". */
  name: string;
  /** The 28 days ending on the data date. */
  units_ordered: number;
  /** The 28 days after the data date. */
  expected: number;
  /** expected / the total expected × 100, one decimal. */
  percent: number;
  /** "low" with too little sales history (fewer than `low_confidence_units` in 56 days). */
  confidence: Confidence;
  history_units: number;
}

export interface CategoryOption {
  key: string;
  name: string;
}

export interface CategoryForecast {
  data_date: string;
  /** The units ordered: the 28 days ending on the data date. */
  ordered_period: DateRange;
  /** The expected demand: the 28 days after the data date. */
  period: DateRange;
  method: string;
  method_label: string;
  customer_state: string | null;
  category: string | null;
  /** The sum of the categories' units ordered. */
  units_ordered: number;
  /** The sum of the categories' expected demand. */
  expected: number;
  low_confidence_units: number;
  /** Highest expected demand first. */
  categories: CategoryExpected[];
  customer_states: string[];
  category_options: CategoryOption[];
}

export interface AgentFigure {
  key: string;
  label: string;
  value: number | string;
  display: string;
}

export type ExplanationStatus = "ready" | "no_explanation" | "unavailable" | "too_few_sales";

export interface DemandAgentResult {
  status: ExplanationStatus;
  forecast: CategoryForecast;
  explanation: string | null;
  /** The explanation with every figure filled in by the server. */
  explanation_text: string | null;
  figures: AgentFigure[] | null;
  checks: string[];
}

/** The section's filters; an empty string means "All". */
export interface ExpectedDemandFilters {
  customer_state: string;
  category: string;
}

export const NO_FILTERS: ExpectedDemandFilters = { customer_state: "", category: "" };

/** The UI never shows the server's message (spec §8). */
export class OutlookError extends Error {
  constructor() {
    super("unavailable");
    this.name = "OutlookError";
  }
}

const CATEGORIES_URL = "/api/demand/outlook/categories";
const AGENT_URL = "/api/demand/outlook/agent";

/** The query string for the filters: only the ones set. */
export function filterQuery(filters: ExpectedDemandFilters): string {
  const params = new URLSearchParams();
  if (filters.customer_state !== "") params.set("customer_state", filters.customer_state);
  if (filters.category !== "") params.set("category", filters.category);
  const query = params.toString();
  return query === "" ? "" : `?${query}`;
}

/** The numbers for the filters. Never uses the AI. Rejects with OutlookError; an abort is rethrown. */
export async function fetchCategoryForecast(
  filters: ExpectedDemandFilters,
  signal?: AbortSignal,
): Promise<CategoryForecast> {
  const { response, body } = await request(`${CATEGORIES_URL}${filterQuery(filters)}`, { signal });
  if (response.ok && isForecast(body)) return body;
  throw new OutlookError();
}

/**
 * The demand agent's explanation of the same numbers. An AI failure is not an error: the
 * answer's `status` says so and its `forecast` still holds the numbers. Rejects with
 * OutlookError only when the data cannot be read or the answer is unreadable.
 */
export async function explainExpectedDemand(
  filters: ExpectedDemandFilters,
  signal?: AbortSignal,
): Promise<DemandAgentResult> {
  const { response, body } = await request(`${AGENT_URL}${filterQuery(filters)}`, { method: "POST", signal });
  if (response.ok && isAgentResult(body)) return body;
  throw new OutlookError();
}

async function request(url: string, init: RequestInit): Promise<{ response: Response; body: unknown }> {
  try {
    const response = await fetch(url, init);
    const body: unknown = await response.json();
    return { response, body };
  } catch (error) {
    if (isAbort(error)) throw error;
    throw new OutlookError();
  }
}

function isAbort(error: unknown): boolean {
  // By name, not instanceof: DOMException can come from another realm (e.g. jsdom vs Node).
  return typeof error === "object" && error !== null && (error as { name?: unknown }).name === "AbortError";
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isRange(value: unknown): value is DateRange {
  return isRecord(value) && typeof value.start === "string" && typeof value.end === "string";
}

function isRow(value: unknown): value is CategoryExpected {
  return (
    isRecord(value) &&
    typeof value.key === "string" &&
    typeof value.name === "string" &&
    typeof value.units_ordered === "number" &&
    typeof value.expected === "number" &&
    typeof value.percent === "number" &&
    (value.confidence === "normal" || value.confidence === "low")
  );
}

function isForecast(body: unknown): body is CategoryForecast {
  return (
    isRecord(body) &&
    typeof body.data_date === "string" &&
    isRange(body.period) &&
    isRange(body.ordered_period) &&
    typeof body.units_ordered === "number" &&
    typeof body.expected === "number" &&
    Array.isArray(body.categories) &&
    body.categories.every(isRow) &&
    Array.isArray(body.customer_states) &&
    Array.isArray(body.category_options)
  );
}

const STATUSES: readonly string[] = ["ready", "no_explanation", "unavailable", "too_few_sales"];

function isAgentResult(body: unknown): body is DemandAgentResult {
  if (!isRecord(body) || typeof body.status !== "string" || !STATUSES.includes(body.status)) return false;
  if (!isForecast(body.forecast)) return false;
  return body.status !== "ready" || typeof body.explanation_text === "string";
}

// --- display formats --------------------------------------------------------------------

/** A share with one decimal, as the server rounds it: 10.9 → "10.9%". */
export function formatShare(percent: number): string {
  return `${percent.toFixed(1)}%`;
}
