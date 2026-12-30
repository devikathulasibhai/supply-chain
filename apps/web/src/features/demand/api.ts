// Demand trends: the GET /api/demand/trend and GET /api/demand/categories/{key} contracts
// (spec OV-07 §6.1) and their display formats (spec §6.2). The formatters follow OV-01's
// (features/orders/api.ts) but live here, so OV-01's files stay untouched (spec §13 OQ-07).

export interface DateRange {
  start: string;
  end: string;
}

export interface ChartRange extends DateRange {
  days: number;
}

export interface DailyUnits {
  date: string;
  units: number;
}

export interface CategoryRef {
  /** The stored category name, or "uncategorised". */
  key: string;
  /** The English name as stored, else the stored name, else "Uncategorised". */
  name: string;
}

export interface CategoryTrend {
  category: CategoryRef;
  units: number;
  previous_units: number;
  change_units: number;
  /** Unrounded; null when previous_units is 0 ("New in this period"). */
  change_percent: number | null;
  label: "increasing" | "decreasing";
}

export interface LabelRule {
  min_units: number;
  min_change_percent: number;
  max_chance: number;
}

export interface DemandTrend {
  data_date: string;
  period: DateRange;
  previous_period: DateRange;
  chart: ChartRange;
  chart_follows_range: boolean;
  /** True when the range started before the first recorded order day, so the chart starts there. */
  chart_start_limited: boolean;
  total: number;
  previous_total: number;
  /** Unrounded; null when previous_total is 0. */
  change_percent: number | null;
  daily: DailyUnits[];
  increasing: CategoryTrend[];
  decreasing: CategoryTrend[];
  label_rule: LabelRule;
}

export interface CategoryDemand {
  data_date: string;
  period: DateRange;
  previous_period: DateRange;
  chart: ChartRange;
  category: CategoryRef;
  total: number;
  previous_total: number;
  change_percent: number | null;
  daily: DailyUnits[];
}

/** What the UI needs to know about a failure; it never shows the server's message (spec §6.2). */
export type DemandErrorKind = "unavailable" | "not-found";

export class DemandError extends Error {
  readonly kind: DemandErrorKind;

  constructor(kind: DemandErrorKind) {
    super(kind);
    this.name = "DemandError";
    this.kind = kind;
  }
}

const TREND_URL = "/api/demand/trend";
const CATEGORY_URL = "/api/demand/categories/";

/**
 * Fetch the overview's demand trend. ``from`` is the overview period's start; it only moves
 * the chart's start (intent BR104).
 *
 * Rejects with DemandError("unavailable"), except an abort, which is rethrown unchanged.
 */
export async function fetchDemandTrend(from?: string, signal?: AbortSignal): Promise<DemandTrend> {
  const url = from ? `${TREND_URL}?${new URLSearchParams({ from })}` : TREND_URL;
  return (await request(url, signal)) as DemandTrend;
}

/**
 * Fetch one category's demand page.
 *
 * Rejects with DemandError("not-found") for CATEGORY_NOT_FOUND, DemandError("unavailable") for
 * anything else, and rethrows an abort unchanged.
 */
export async function fetchCategoryDemand(key: string, signal?: AbortSignal): Promise<CategoryDemand> {
  return (await request(`${CATEGORY_URL}${encodeURIComponent(key)}`, signal)) as CategoryDemand;
}

async function request(url: string, signal?: AbortSignal): Promise<unknown> {
  let response: Response;
  let body: unknown;
  try {
    response = await fetch(url, { signal });
    body = await response.json();
  } catch (error) {
    if (isAbort(error)) throw error;
    throw new DemandError("unavailable");
  }
  if (response.ok) return body;
  if (response.status === 422 && errorCode(body) === "CATEGORY_NOT_FOUND") {
    throw new DemandError("not-found");
  }
  // DEMAND_DATA_UNAVAILABLE, any other error, and the 422s the UI never causes (spec §8).
  throw new DemandError("unavailable");
}

function isAbort(error: unknown): boolean {
  // By name, not instanceof: DOMException can come from another realm (e.g. jsdom vs Node).
  return typeof error === "object" && error !== null && (error as { name?: unknown }).name === "AbortError";
}

function errorCode(body: unknown): string | undefined {
  if (typeof body !== "object" || body === null) return undefined;
  const detail = (body as { detail?: unknown }).detail;
  if (typeof detail !== "object" || detail === null) return undefined;
  const code = (detail as { code?: unknown }).code;
  return typeof code === "string" ? code : undefined;
}

/** The demand page's address for a category (spec §6.3). */
export function categoryHref(key: string): string {
  return `/demand/categories/${encodeURIComponent(key)}`;
}

// --- display formats --------------------------------------------------------------------

const counts = new Intl.NumberFormat("en-GB");
const MINUS = "\u2212";
const EN_DASH = "\u2013";
const MONTHS = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];

/** A count with thousands separators, e.g. "6,709". */
export function formatCount(value: number): string {
  return counts.format(value);
}

/** A percentage as a signed whole number, rounded half away from zero: "+37%", "0%", "−1%". */
export function formatChange(percent: number): string {
  const whole = Math.round(Math.abs(percent));
  if (whole === 0) return "0%";
  return `${percent < 0 ? MINUS : "+"}${formatCount(whole)}%`;
}

interface CalendarDay {
  day: number;
  month: string;
  year: number;
}

function parts(isoDate: string): CalendarDay {
  const [year, month, day] = isoDate.split("-").map(Number);
  return { day, month: MONTHS[month - 1], year };
}

/** An ISO date in long form, e.g. "30 June 2018". */
export function formatLongDate(isoDate: string): string {
  const { day, month, year } = parts(isoDate);
  return `${day} ${month} ${year}`;
}

/** A run of days, shortened where the ends share a month or year: "3–30 June 2018". */
export function formatRange(range: DateRange): string {
  const start = parts(range.start);
  const end = parts(range.end);
  const last = formatLongDate(range.end);
  if (start.year !== end.year) return `${formatLongDate(range.start)}${EN_DASH}${last}`;
  if (start.month !== end.month) return `${start.day} ${start.month}${EN_DASH}${last}`;
  return `${start.day}${EN_DASH}${last}`;
}

/** Intent §11: "Last 28 days (3–30 June 2018) compared with the 28 days before (6 May–2 June 2018)". */
export function formatPeriodLine(period: DateRange, previous: DateRange): string {
  return `Last 28 days (${formatRange(period)}) compared with the 28 days before (${formatRange(previous)})`;
}

/** The selected-day line, e.g. "30 June 2018: 212 units". */
export function formatDayLine(day: DailyUnits): string {
  return `${formatLongDate(day.date)}: ${formatCount(day.units)} ${day.units === 1 ? "unit" : "units"}`;
}
