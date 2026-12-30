// Expected demand: the GET /api/demand/outlook and POST /api/demand/outlook/agent contracts
// (spec OV-08 §6.1, §8) and their display formats (spec §6.2). The date and count formats
// are OV-07's, imported unchanged, so a date or a count reads the same in both sections.

import { formatCount, formatLongDate, formatRange, type DailyUnits, type DateRange } from "../demand/api.ts";

export { formatCount, formatLongDate, formatRange };
export type { DailyUnits, DateRange };

export interface Accuracy {
  /** One decimal; shown as a whole percent. */
  average_error_percent: number;
  ranges_held: number;
  tests: number;
}

export interface Estimate {
  method: string;
  method_label: string;
  total: number;
  low: number;
  high: number;
  /** Null with fewer than 4 test dates: low = high = total then (spec §7.3). */
  accuracy: Accuracy | null;
  uncertain: boolean;
}

export interface Outlook {
  data_date: string;
  /** D+1 … D+28. */
  period: DateRange;
  enough_sales: boolean;
  last_28_total: number;
  /** The 56 days ending on D. */
  recorded: DailyUnits[];
  /** D+1 … D+28, summing to estimate.total; empty with too few sales. */
  expected: DailyUnits[];
  estimate: Estimate | null;
}

export interface AgentFigure {
  key: string;
  label: string;
  value: number | string;
  display: string;
}

export type AgentStatus = "ready" | "no_better_estimate" | "no_estimate";

export interface DemandAgentResult {
  status: AgentStatus;
  standard: { method: string; choosing_error_percent: number | null } | null;
  estimate: Estimate | null;
  explanation: string | null;
  explanation_text: string | null;
  figures: AgentFigure[] | null;
  /** In words, built by the server from the lookups made (intent BR125). */
  checks: string[];
}

/** What the UI needs to know about a failure; it never shows the server's message (spec §8). */
export type OutlookErrorKind = "unavailable" | "too_few";

export class OutlookError extends Error {
  readonly kind: OutlookErrorKind;

  constructor(kind: OutlookErrorKind) {
    super(kind);
    this.name = "OutlookError";
    this.kind = kind;
  }
}

const OUTLOOK_URL = "/api/demand/outlook";
const AGENT_URL = "/api/demand/outlook/agent";

/**
 * Fetch the standard estimate. Never uses the AI.
 *
 * Rejects with OutlookError("unavailable") for any failure, and rethrows an abort unchanged.
 */
export async function fetchOutlook(signal?: AbortSignal): Promise<Outlook> {
  const { response, body } = await request(OUTLOOK_URL, { signal });
  if (response.ok && isOutlook(body)) return body;
  throw new OutlookError("unavailable");
}

/**
 * Run the demand agent once. Called only from "Run demand agent" (intent BR119).
 *
 * Rejects with OutlookError("too_few") for 422 TOO_FEW_SALES, OutlookError("unavailable") for
 * anything else (a wrong-shape body included), and rethrows an abort unchanged.
 */
export async function runDemandAgent(signal?: AbortSignal): Promise<DemandAgentResult> {
  const { response, body } = await request(AGENT_URL, { method: "POST", signal });
  if (response.ok && isAgentResult(body)) return body;
  if (response.status === 422 && errorCode(body) === "TOO_FEW_SALES") {
    throw new OutlookError("too_few");
  }
  throw new OutlookError("unavailable");
}

async function request(url: string, init: RequestInit): Promise<{ response: Response; body: unknown }> {
  try {
    const response = await fetch(url, init);
    const body: unknown = await response.json();
    return { response, body };
  } catch (error) {
    if (isAbort(error)) throw error;
    throw new OutlookError("unavailable");
  }
}

function isAbort(error: unknown): boolean {
  // By name, not instanceof: DOMException can come from another realm (e.g. jsdom vs Node).
  return typeof error === "object" && error !== null && (error as { name?: unknown }).name === "AbortError";
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function errorCode(body: unknown): string | undefined {
  if (!isRecord(body) || !isRecord(body.detail)) return undefined;
  return typeof body.detail.code === "string" ? body.detail.code : undefined;
}

function isOutlook(body: unknown): body is Outlook {
  return (
    isRecord(body) &&
    typeof body.enough_sales === "boolean" &&
    typeof body.last_28_total === "number" &&
    Array.isArray(body.recorded) &&
    Array.isArray(body.expected) &&
    (body.estimate === null || isRecord(body.estimate))
  );
}

const STATUSES: readonly string[] = ["ready", "no_better_estimate", "no_estimate"];

function isAgentResult(body: unknown): body is DemandAgentResult {
  if (!isRecord(body) || typeof body.status !== "string" || !STATUSES.includes(body.status)) return false;
  if (!Array.isArray(body.checks) || !body.checks.every((check) => typeof check === "string")) return false;
  if (body.status === "ready") {
    return isRecord(body.estimate) && typeof body.explanation_text === "string";
  }
  return true;
}

// --- display formats --------------------------------------------------------------------

/** A percentage as a whole number, rounded half up: 16.0 → "16%", 15.5 → "16%". */
export function formatPercent(value: number): string {
  return `${Math.round(value)}%`;
}

/** Intent §11: "Expected units, 1–28 July 2018: 6,750 (likely between 5,392 and 10,369)". */
export function formatEstimateLine(period: DateRange, estimate: Estimate): string {
  return `Expected units, ${formatRange(period)}: ${formatCount(estimate.total)} (likely between ${formatCount(
    estimate.low,
  )} and ${formatCount(estimate.high)})`;
}

/** Intent §11: "Units in the 28 days to 30 June 2018: 6,709". */
export function formatRecentLine(dataDate: string, total: number): string {
  return `Units in the 28 days to ${formatLongDate(dataDate)}: ${formatCount(total)}`;
}

/** Intent §11: the accuracy sentence. */
export function formatAccuracyLine(accuracy: Accuracy): string {
  return (
    `In past tests, this method missed the 28-day total by ${formatPercent(accuracy.average_error_percent)} on average. ` +
    `Its range held the actual total in ${formatCount(accuracy.ranges_held)} of ${formatCount(accuracy.tests)} tests.`
  );
}

/** Intent §11: "Agent's estimate: … Method: … Average error in past tests: n%." */
export function formatAgentLine(estimate: Estimate): string {
  const error =
    estimate.accuracy === null
      ? ""
      : ` Average error in past tests: ${formatPercent(estimate.accuracy.average_error_percent)}.`;
  return (
    `Agent's estimate: ${formatCount(estimate.total)} (likely between ${formatCount(estimate.low)} and ${formatCount(estimate.high)}).` +
    ` Method: ${estimate.method_label}.${error}`
  );
}

/** A chart day's readout, e.g. "1 July 2018: 198 units, estimate". */
export function formatOutlookDay(day: DailyUnits, kind: "recorded" | "estimate"): string {
  return `${formatLongDate(day.date)}: ${formatCount(day.units)} ${day.units === 1 ? "unit" : "units"}, ${kind}`;
}
