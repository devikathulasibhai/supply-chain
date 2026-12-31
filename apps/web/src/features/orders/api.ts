// Order volumes: the GET /api/orders/volume contract (spec §6.1) and its display formats (spec §6.2).

export interface Period {
  start: string;
  end: string;
}

export interface DailyCount {
  date: string;
  orders: number;
}

export interface OrderVolume {
  period: Period & { days: number };
  previous_period: Period;
  is_default_period: boolean;
  latest_order_date: string;
  total: number;
  previous_total: number;
  change_percent: number | null;
  daily: DailyCount[];
}

/** What the UI needs to know about a failure; it never shows the server's message (spec §6.1). */
export type OrderVolumeErrorKind = "start-after-end" | "unavailable";

export class OrderVolumeError extends Error {
  readonly kind: OrderVolumeErrorKind;

  constructor(kind: OrderVolumeErrorKind) {
    super(kind);
    this.name = "OrderVolumeError";
    this.kind = kind;
  }
}

const URL = "/api/orders/volume";

/**
 * Fetch the order volumes for a period, or for the default period when none is given.
 *
 * Rejects with an OrderVolumeError, except when the request is aborted: the abort error is
 * rethrown unchanged so that callers can ignore it.
 */
export async function fetchOrderVolume(period?: Period, signal?: AbortSignal): Promise<OrderVolume> {
  const url = period ? `${URL}?${new URLSearchParams({ start: period.start, end: period.end })}` : URL;

  let response: Response;
  try {
    response = await fetch(url, { signal });
  } catch (error) {
    if (isAbort(error)) throw error;
    throw new OrderVolumeError("unavailable");
  }

  let body: unknown;
  try {
    body = await response.json();
  } catch (error) {
    if (isAbort(error)) throw error;
    throw new OrderVolumeError("unavailable");
  }

  if (response.ok) return body as OrderVolume;
  if (response.status === 422 && errorCode(body) === "PERIOD_START_AFTER_END") {
    throw new OrderVolumeError("start-after-end");
  }
  // ORDER_DATA_UNAVAILABLE, any other 5xx, and the 422s the UI never causes (spec §8).
  throw new OrderVolumeError("unavailable");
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

/**
 * The overview's default period: the 3 months up to the latest order date in the data (not
 * today: the data has a fixed end). The start is the same day of the month 3 months earlier,
 * or that month's last day when it is shorter (31 May → 28 or 29 February).
 */
export function threeMonthsEndingOn(latestOrderDate: string): Period {
  return monthsEndingOn(latestOrderDate, 3);
}

/** The `months` months up to `endDate`, by the same rule as threeMonthsEndingOn. */
export function monthsEndingOn(endDate: string, months: number): Period {
  const end = new Date(`${endDate}T00:00:00Z`);
  const year = end.getUTCFullYear();
  const month = end.getUTCMonth() - months; // Date.UTC carries a negative month into the year before
  const lastDay = new Date(Date.UTC(year, month + 1, 0)).getUTCDate();
  const start = new Date(Date.UTC(year, month, Math.min(end.getUTCDate(), lastDay)));
  return { start: start.toISOString().slice(0, 10), end: endDate };
}

/** The `days` days up to and including `endDate`. */
export function daysEndingOn(endDate: string, days: number): Period {
  const end = Date.parse(`${endDate}T00:00:00Z`);
  return { start: new Date(end - (days - 1) * DAY_MS).toISOString().slice(0, 10), end: endDate };
}

/** The number of days in a period, both ends included. */
export function daysInPeriod(period: Period): number {
  return Math.round((Date.parse(`${period.end}T00:00:00Z`) - Date.parse(`${period.start}T00:00:00Z`)) / DAY_MS) + 1;
}

const DAY_MS = 86_400_000;

// --- display formats --------------------------------------------------------------------

const counts = new Intl.NumberFormat("en-GB");
const longDates = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});
const MINUS = "\u2212";

/** A count with thousands separators, e.g. "1,176". */
export function formatCount(value: number): string {
  return counts.format(value);
}

/** A percentage as a signed whole number, rounded half away from zero: "+14%", "0%", "−98%". */
export function formatChange(percent: number): string {
  const whole = Math.round(Math.abs(percent));
  if (whole === 0) return "0%";
  return `${percent < 0 ? MINUS : "+"}${formatCount(whole)}%`;
}

/** An ISO date in long form, read as a calendar date (UTC), e.g. "24 November 2017". */
export function formatLongDate(isoDate: string): string {
  return longDates.format(new Date(`${isoDate}T00:00:00Z`));
}

/** The selected-day line, e.g. "24 November 2017: 1,176 orders" (spec §13 row 2). */
export function formatDayLine(day: DailyCount): string {
  return `${formatLongDate(day.date)}: ${formatCount(day.orders)} orders`;
}

// --- fulfilment stages: the GET /api/orders/stages contract (spec OV-02 §6.1) -----------

export type StageKey = "awaiting_approval" | "with_seller" | "with_carrier" | "delivered" | "cancelled";

export interface StageCount {
  stage: StageKey;
  orders: number;
}

export interface FulfilmentStages {
  period: Period & { days: number };
  is_default_period: boolean;
  latest_order_date: string;
  /** Always the sum of stages[].orders, and the order-volume total for the same period. */
  total: number;
  /** Exactly five entries, in STAGE_LABELS order. */
  stages: StageCount[];
}

/** The stage names shown to users, in display order (intent OV-02 BR6). */
export const STAGE_LABELS: Readonly<Record<StageKey, string>> = {
  awaiting_approval: "Awaiting approval",
  with_seller: "With seller",
  with_carrier: "With carrier",
  delivered: "Delivered",
  cancelled: "Cancelled",
};

/** The only failure the fulfilment section distinguishes (spec OV-02 §8). */
export type FulfilmentStagesErrorKind = "unavailable";

export class FulfilmentStagesError extends Error {
  readonly kind: FulfilmentStagesErrorKind;

  constructor(kind: FulfilmentStagesErrorKind) {
    super(kind);
    this.name = "FulfilmentStagesError";
    this.kind = kind;
  }
}

const STAGES_URL = "/api/orders/stages";

/**
 * Fetch the fulfilment-stage counts for a period, or for the default period when none is given.
 *
 * Every failure rejects with FulfilmentStagesError("unavailable"), except an abort, which is
 * rethrown unchanged so that callers can ignore it.
 */
export async function fetchFulfilmentStages(period?: Period, signal?: AbortSignal): Promise<FulfilmentStages> {
  const url = period ? `${STAGES_URL}?${new URLSearchParams({ start: period.start, end: period.end })}` : STAGES_URL;

  try {
    const response = await fetch(url, { signal });
    // A failed response is never shown, so its body is not read.
    if (!response.ok) throw new FulfilmentStagesError("unavailable");
    return (await response.json()) as FulfilmentStages;
  } catch (error) {
    if (isAbort(error)) throw error;
    // FulfilmentStagesError, network failures, unreadable JSON, and a missing response.
    throw new FulfilmentStagesError("unavailable");
  }
}

// --- delivery performance: the GET /api/orders/delivery contract (spec OV-03 §6.1) ------

export interface DeliveredFigures {
  on_time: number;
  late: number;
  /** on_time ÷ (on_time + late) × 100, unrounded; null when nothing was delivered (AC-26). */
  on_time_rate: number | null;
}

export interface OpenFigures {
  /** The day "past the promise" is measured on: always latest_order_date (BR15). */
  reference_date: string;
  /** Open orders 1 to no_outcome_after_days days past their promised day, whatever the period. */
  overdue: number;
  /** Open orders more than no_outcome_after_days days past their promised day (BR17). */
  no_outcome: number;
  no_outcome_after_days: number;
}

export interface DeliveryPerformance {
  period: Period & { days: number };
  is_default_period: boolean;
  latest_order_date: string;
  /** Orders placed in the period and delivered (BR19). */
  delivered: DeliveredFigures;
  /** The same for every period on the same data (AC-25). */
  open: OpenFigures;
}

/** The only failure the delivery section distinguishes (spec OV-03 §8). */
export type DeliveryPerformanceErrorKind = "unavailable";

export class DeliveryPerformanceError extends Error {
  readonly kind: DeliveryPerformanceErrorKind;

  constructor(kind: DeliveryPerformanceErrorKind) {
    super(kind);
    this.name = "DeliveryPerformanceError";
    this.kind = kind;
  }
}

const DELIVERY_URL = "/api/orders/delivery";

/**
 * Fetch the delivery performance for a period, or for the default period when none is given.
 *
 * Every failure rejects with DeliveryPerformanceError("unavailable"), a 200 body without the
 * delivered and open objects included (plan OV-03 A6), except an abort, which is rethrown
 * unchanged so that callers can ignore it.
 */
export async function fetchDeliveryPerformance(period?: Period, signal?: AbortSignal): Promise<DeliveryPerformance> {
  const url = period ? `${DELIVERY_URL}?${new URLSearchParams({ start: period.start, end: period.end })}` : DELIVERY_URL;

  try {
    const response = await fetch(url, { signal });
    // A failed response is never shown, so its body is not read.
    if (!response.ok) throw new DeliveryPerformanceError("unavailable");
    const body: unknown = await response.json();
    if (!hasObject(body, "delivered") || !hasObject(body, "open")) throw new DeliveryPerformanceError("unavailable");
    return body as DeliveryPerformance;
  } catch (error) {
    if (isAbort(error)) throw error;
    // DeliveryPerformanceError, network failures, unreadable JSON, and a missing response.
    throw new DeliveryPerformanceError("unavailable");
  }
}

function hasObject(body: unknown, key: string): boolean {
  if (typeof body !== "object" || body === null || Array.isArray(body)) return false;
  const value = (body as Record<string, unknown>)[key];
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** A rate (0–100) as a whole percentage, rounded half away from zero: "94%" (intent BR16). */
export function formatRate(rate: number): string {
  return `${formatCount(Math.round(rate))}%`;
}
