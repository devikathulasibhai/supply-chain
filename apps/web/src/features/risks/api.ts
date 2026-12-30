// At-risk orders: the GET /api/risks/orders contract (spec tasks/work/OV-04/OV-04/spec.md §6.1)
// and its display formats (spec §6.2).

export type Level = "High" | "Medium" | "Low";
export type RuleCode = "RK1" | "RK2" | "RK3" | "RK4" | "RK5" | "RK6" | "RK7" | "RK8" | "RK9";
export type RuleStatus = "matched" | "not_matched" | "not_available";

export interface RuleResult {
  rule: RuleCode;
  status: RuleStatus;
  /** Set only when status is "not_available" (intent BR30). */
  missing: string | null;
}

export interface AtRiskOrder {
  order_id: string;
  level: Level;
  score: number;
  promised_date: string;
  days_left: number;
  /** The order's main seller (intent BR37); null only for an order with no items. */
  seller: { seller_id: string; state: string | null } | null;
  other_sellers: number;
  customer_state: string | null;
  categories: string[];
  /** All nine rules, RK1 to RK9. */
  rules: RuleResult[];
  /**
   * DR-04: one reason per matched rule, most severe first; the first is the main reason
   * (spec tasks/work/OV-04/DR-04/spec.md §6.1). Optional so that a response without it shows
   * no reasons (spec §13 OQ-07); the server always sends it.
   */
  reasons?: Reason[];
}

/** A plain-language reason for one matched rule, written on the server (DR-04 BR45). */
export interface Reason {
  rule: RuleCode;
  severity: Level;
  text: string;
  facts: Record<string, boolean | number | string>;
}

export interface FilterOption {
  value: string;
  orders: number;
}

export interface RiskOption extends FilterOption {
  name: string;
  severity: Level;
}

export interface FilterOptions {
  levels: FilterOption[];
  risks: RiskOption[];
  categories: FilterOption[];
  sellers: FilterOption[];
  seller_states: FilterOption[];
  customer_states: FilterOption[];
}

export interface AtRiskOrders {
  data_date: string;
  eligible_orders: number;
  at_risk_orders: number;
  matching_orders: number;
  page: number;
  page_size: number;
  pages: number;
  orders: AtRiskOrder[];
  filters: FilterOptions;
}

/** The six filters (spec §6.1); an empty string means "All". */
export interface RiskFilters {
  level: string;
  risk: string;
  category: string;
  seller: string;
  seller_state: string;
  customer_state: string;
}

export const FILTER_KEYS = ["level", "risk", "category", "seller", "seller_state", "customer_state"] as const;

export const NO_FILTERS: RiskFilters = {
  level: "",
  risk: "",
  category: "",
  seller: "",
  seller_state: "",
  customer_state: "",
};

/** Rule names from intent BR25, in RK order. */
export const RULE_NAMES: Readonly<Record<RuleCode, string>> = {
  RK1: "Not enough travel time",
  RK2: "Handover deadline missed",
  RK3: "Stuck in transit",
  RK4: "Promised date near",
  RK5: "Payment approved late",
  RK6: "Seller often ships late",
  RK7: "Long distance",
  RK8: "Slow category or heavy item",
  RK9: "Busy period",
};

/** The only failure the page distinguishes (spec §8). */
export type AtRiskOrdersErrorKind = "unavailable";

export class AtRiskOrdersError extends Error {
  readonly kind: AtRiskOrdersErrorKind;

  constructor(kind: AtRiskOrdersErrorKind) {
    super(kind);
    this.name = "AtRiskOrdersError";
    this.kind = kind;
  }
}

const URL = "/api/risks/orders";

/** The query string for filters and page: only set filters, and page only after the first. */
export function riskQuery(filters: RiskFilters, page: number): string {
  const params = new URLSearchParams();
  for (const key of FILTER_KEYS) {
    if (filters[key] !== "") params.set(key, filters[key]);
  }
  if (page > 1) params.set("page", String(page));
  const query = params.toString();
  return query === "" ? "" : `?${query}`;
}

const LEVELS: readonly string[] = ["High", "Medium", "Low"];

/**
 * Filters and page read from a query string such as "?level=High&page=2" (spec §6.2, URL state).
 * A `level` or `risk` the API does not list is dropped, so a mistyped or stale link opens the
 * list instead of a 422 (spec §8: the UI only sends listed values).
 */
export function parseRiskQuery(search: string): { filters: RiskFilters; page: number } {
  const params = new URLSearchParams(search);
  const filters = { ...NO_FILTERS };
  for (const key of FILTER_KEYS) filters[key] = params.get(key) ?? "";
  if (!LEVELS.includes(filters.level)) filters.level = "";
  if (!Object.prototype.hasOwnProperty.call(RULE_NAMES, filters.risk)) filters.risk = "";
  const page = Number.parseInt(params.get("page") ?? "1", 10);
  return { filters, page: Number.isInteger(page) && page >= 1 ? page : 1 };
}

/**
 * Fetch one page of at-risk orders. Every failure rejects with AtRiskOrdersError("unavailable"),
 * except an abort, which is rethrown unchanged so that callers can ignore it.
 */
export async function fetchAtRiskOrders(
  filters: RiskFilters = NO_FILTERS,
  page = 1,
  signal?: AbortSignal,
): Promise<AtRiskOrders> {
  try {
    const response = await fetch(`${URL}${riskQuery(filters, page)}`, { signal });
    // A failed response is never shown, so its body is not read.
    if (!response.ok) throw new AtRiskOrdersError("unavailable");
    const body: unknown = await response.json();
    if (!isAtRiskOrders(body)) throw new AtRiskOrdersError("unavailable");
    return body;
  } catch (error) {
    if (isAbort(error)) throw error;
    // AtRiskOrdersError, network failures, unreadable JSON, a wrong-shape body, no response.
    throw new AtRiskOrdersError("unavailable");
  }
}

function isAtRiskOrders(body: unknown): body is AtRiskOrders {
  if (typeof body !== "object" || body === null) return false;
  const value = body as Partial<AtRiskOrders>;
  return (
    typeof value.data_date === "string" &&
    typeof value.eligible_orders === "number" &&
    typeof value.matching_orders === "number" &&
    typeof value.pages === "number" &&
    Array.isArray(value.orders) &&
    typeof value.filters === "object" &&
    value.filters !== null
  );
}

function isAbort(error: unknown): boolean {
  // By name, not instanceof: DOMException can come from another realm (e.g. jsdom vs Node).
  return typeof error === "object" && error !== null && (error as { name?: unknown }).name === "AbortError";
}

// --- display formats (spec §6.2) ------------------------------------------------------------

const longDates = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});
const counts = new Intl.NumberFormat("en-GB");

/** An ISO date in long form, read as a calendar date (UTC), e.g. "30 June 2018". */
export function formatLongDate(isoDate: string): string {
  return longDates.format(new Date(`${isoDate}T00:00:00Z`));
}

export function formatCount(value: number): string {
  return counts.format(value);
}

/** "0 days", "1 day", "2 days" (DR-04 AC4 asks the same of its reasons). */
export function formatDaysLeft(days: number): string {
  return `${formatCount(days)} ${days === 1 ? "day" : "days"}`;
}

/** "" with no other sellers, else "+1 more seller" or "+2 more sellers" (intent BR37). */
export function formatOtherSellers(others: number): string {
  if (others <= 0) return "";
  return `+${formatCount(others)} more ${others === 1 ? "seller" : "sellers"}`;
}

/** The first 8 characters of a seller ID (spec §6.2, §13 OQ-09). */
export function shortSellerId(sellerId: string): string {
  return sellerId.slice(0, 8);
}

/** "Estimate · as of 30 June 2018" (intent §11). */
export function estimateLabel(dataDate: string): string {
  return `Estimate · as of ${formatLongDate(dataDate)}`;
}

/** The known-limit note (intent BR33, §11). */
export function cancellationNote(dataDate: string): string {
  return `Olist does not record when an order was cancelled, so orders cancelled after ${formatLongDate(dataDate)} are also left out.`;
}

// --- OV-13: the risk breakdown, GET /api/risks/summary (spec tasks/work/OV-04/OV-13/spec.md §6) -----

export interface LevelCount {
  level: Level;
  orders: number;
}

export interface RiskCount {
  rule: RuleCode;
  name: string;
  severity: Level;
  orders: number;
}

/** Counts only: no order, seller or customer (OV-13 spec §6.1). */
export interface RiskSummary {
  data_date: string;
  at_risk_orders: number;
  /** Always High, Medium, Low. */
  levels: LevelCount[];
  /** Always nine, by orders descending, then rule number. */
  risks: RiskCount[];
  overdue_orders: number;
  no_outcome_orders: number;
}

export type RiskSummaryErrorKind = "unavailable";

export class RiskSummaryError extends Error {
  readonly kind: RiskSummaryErrorKind;

  constructor(kind: RiskSummaryErrorKind) {
    super(kind);
    this.name = "RiskSummaryError";
    this.kind = kind;
  }
}

const SUMMARY_URL = "/api/risks/summary";

/**
 * Fetch the risk breakdown. Every failure rejects with RiskSummaryError("unavailable"),
 * except an abort, which is rethrown unchanged so that callers can ignore it (OV-13 spec §8).
 */
export async function fetchRiskSummary(signal?: AbortSignal): Promise<RiskSummary> {
  try {
    const response = await fetch(SUMMARY_URL, { signal });
    if (!response.ok) throw new RiskSummaryError("unavailable");
    const body: unknown = await response.json();
    if (!isRiskSummary(body)) throw new RiskSummaryError("unavailable");
    return body;
  } catch (error) {
    if (isAbort(error)) throw error;
    throw new RiskSummaryError("unavailable");
  }
}

function isRiskSummary(body: unknown): body is RiskSummary {
  if (typeof body !== "object" || body === null) return false;
  const value = body as Partial<RiskSummary>;
  return (
    typeof value.data_date === "string" &&
    typeof value.at_risk_orders === "number" &&
    Array.isArray(value.levels) &&
    Array.isArray(value.risks) &&
    typeof value.overdue_orders === "number" &&
    typeof value.no_outcome_orders === "number"
  );
}

/** "1 order", "466 orders" (OV-13 intent §11). */
export function formatOrders(orders: number): string {
  return `${formatCount(orders)} ${orders === 1 ? "order" : "orders"}`;
}

// --- DR-06: evidence from past reviews, GET /api/risks/orders/{id}/review-evidence ------------
// (spec tasks/work/OV-04/DR-06/spec.md §6.1, §6.2, §8)

export type ReviewEvidenceStatus = "ready" | "sources_only" | "not_enough_reviews";

export interface ReviewSource {
  review_id: string;
  answered_on: string;
  score: number;
  match: "seller" | "region";
  /** The destination state for a region match, else null. */
  region_state: string | null;
  /** The comment as stored, with contact details replaced (spec §7 step 1). */
  original_text: string;
  /** AI-generated; null when the translation is missing. */
  translation: string | null;
}

export interface SummarySentence {
  text: string;
  /** Review IDs, all of them in `sources`. */
  source_ids: string[];
}

export interface ReviewEvidence {
  order_id: string;
  data_date: string;
  status: ReviewEvidenceStatus;
  seller_used: boolean;
  relevant_reviews: number;
  /** AI-generated and checked; null unless status is "ready". */
  summary: SummarySentence[] | null;
  summary_note: "unchecked" | null;
  sources: ReviewSource[];
}

/** The two failures the evidence block tells apart (spec §8). */
export type ReviewEvidenceErrorKind = "not_at_risk" | "unavailable";

export class ReviewEvidenceError extends Error {
  readonly kind: ReviewEvidenceErrorKind;

  constructor(kind: ReviewEvidenceErrorKind) {
    super(kind);
    this.name = "ReviewEvidenceError";
    this.kind = kind;
  }
}

/** The relative URL for one order's evidence; the order ID is encoded as one path segment. */
export function reviewEvidenceUrl(orderId: string): string {
  return `/api/risks/orders/${encodeURIComponent(orderId)}/review-evidence`;
}

/**
 * Fetch one order's review evidence. A 422 ORDER_NOT_AT_RISK rejects with "not_at_risk"; every
 * other failure (503, network, unreadable JSON, a wrong-shape body) with "unavailable". An abort
 * is rethrown unchanged so that callers can ignore it.
 */
export async function fetchReviewEvidence(orderId: string, signal?: AbortSignal): Promise<ReviewEvidence> {
  try {
    const response = await fetch(reviewEvidenceUrl(orderId), { signal });
    if (response.status === 422 && (await errorCode(response)) === "ORDER_NOT_AT_RISK") {
      throw new ReviewEvidenceError("not_at_risk");
    }
    if (!response.ok) throw new ReviewEvidenceError("unavailable");
    const body: unknown = await response.json();
    if (!isReviewEvidence(body)) throw new ReviewEvidenceError("unavailable");
    return body;
  } catch (error) {
    if (isAbort(error)) throw error;
    if (error instanceof ReviewEvidenceError) throw error;
    throw new ReviewEvidenceError("unavailable");
  }
}

async function errorCode(response: Response): Promise<unknown> {
  try {
    const body = (await response.json()) as { detail?: { code?: unknown } } | null;
    return body?.detail?.code;
  } catch {
    return undefined;
  }
}

const EVIDENCE_STATUSES: readonly string[] = ["ready", "sources_only", "not_enough_reviews"];

function isReviewSource(value: unknown): value is ReviewSource {
  if (typeof value !== "object" || value === null) return false;
  const source = value as Partial<ReviewSource>;
  return (
    typeof source.review_id === "string" &&
    typeof source.answered_on === "string" &&
    typeof source.score === "number" &&
    (source.match === "seller" || source.match === "region") &&
    (source.region_state === null || typeof source.region_state === "string") &&
    typeof source.original_text === "string" &&
    (source.translation === null || typeof source.translation === "string")
  );
}

function isSummarySentence(value: unknown): value is SummarySentence {
  if (typeof value !== "object" || value === null) return false;
  const sentence = value as Partial<SummarySentence>;
  return (
    typeof sentence.text === "string" &&
    Array.isArray(sentence.source_ids) &&
    sentence.source_ids.every((id) => typeof id === "string")
  );
}

function isReviewEvidence(body: unknown): body is ReviewEvidence {
  if (typeof body !== "object" || body === null) return false;
  const value = body as Partial<ReviewEvidence>;
  if (
    typeof value.order_id !== "string" ||
    typeof value.data_date !== "string" ||
    typeof value.status !== "string" ||
    !EVIDENCE_STATUSES.includes(value.status) ||
    typeof value.seller_used !== "boolean" ||
    typeof value.relevant_reviews !== "number" ||
    !Array.isArray(value.sources) ||
    !value.sources.every(isReviewSource)
  ) {
    return false;
  }
  if (value.status === "ready") {
    return Array.isArray(value.summary) && value.summary.length > 0 && value.summary.every(isSummarySentence);
  }
  return value.summary === null;
}

// --- DR-07: investigate and suggest an action ---------------------------------------------------
// POST /api/risks/orders/{id}/investigation and …/decisions
// (spec tasks/work/OV-04/DR-07/spec.md §6.1, §6.2, §8)

export type SuggestedAction = "check_payment" | "contact_seller" | "trace_parcel" | "warn_customer" | "no_action";

export interface InvestigationFigure {
  key: string;
  label: string;
  /** From the database, never from the AI. */
  value: unknown;
  /** As the server formats it: "19", "23%", "11.6", "Not available", "No past reviews". */
  display: string;
}

export interface Suggestion {
  suggestion_id: string;
  action: SuggestedAction;
  action_label: string;
  /** AI-generated, checked on the server. */
  reason: string;
  figures: InvestigationFigure[];
}

export interface Investigation {
  order_id: string;
  data_date: string;
  investigation_id: string;
  status: "ready" | "no_suggestion";
  checked: InvestigationFigure[];
  suggestions: Suggestion[];
}

export type DecisionKind = "approved" | "edited" | "rejected";

export interface SavedDecision {
  suggestion_id: string;
  decision: DecisionKind;
  /** UTC, e.g. "2026-12-29T09:15:02Z". */
  decided_at: string;
  final_text: string;
}

/** The two failures the panel tells apart (spec §8). */
export type InvestigationErrorKind = "not_high" | "unavailable";

export class InvestigationError extends Error {
  readonly kind: InvestigationErrorKind;

  constructor(kind: InvestigationErrorKind) {
    super(kind);
    this.name = "InvestigationError";
    this.kind = kind;
  }
}

/** Every decision failure reads the same to the user (spec §8, BR89). */
export class DecisionError extends Error {
  readonly kind = "save_failed" as const;

  constructor() {
    super("save_failed");
    this.name = "DecisionError";
  }
}

/** The relative URLs for one order; the order ID is encoded as one path segment. */
export function investigationUrl(orderId: string): string {
  return `/api/risks/orders/${encodeURIComponent(orderId)}/investigation`;
}

export function decisionsUrl(orderId: string): string {
  return `/api/risks/orders/${encodeURIComponent(orderId)}/decisions`;
}

/**
 * Start an investigation of one order. A 422 ORDER_NOT_HIGH rejects with "not_high"; every other
 * failure (503, network, unreadable JSON, a wrong-shape body) with "unavailable". An abort is
 * rethrown unchanged so that callers can ignore it.
 */
export async function startInvestigation(orderId: string, signal?: AbortSignal): Promise<Investigation> {
  try {
    const response = await fetch(investigationUrl(orderId), { method: "POST", signal });
    if (response.status === 422 && (await errorCode(response)) === "ORDER_NOT_HIGH") {
      throw new InvestigationError("not_high");
    }
    if (!response.ok) throw new InvestigationError("unavailable");
    const body: unknown = await response.json();
    if (!isInvestigation(body)) throw new InvestigationError("unavailable");
    return body;
  } catch (error) {
    if (isAbort(error)) throw error;
    if (error instanceof InvestigationError) throw error;
    throw new InvestigationError("unavailable");
  }
}

/**
 * Save a person's decision on one suggestion. `finalText` is sent for "edited" only. Every
 * failure rejects with DecisionError; an abort is rethrown unchanged.
 */
export async function saveDecision(
  orderId: string,
  suggestionId: string,
  decision: DecisionKind,
  finalText?: string,
  signal?: AbortSignal,
): Promise<SavedDecision> {
  try {
    const response = await fetch(decisionsUrl(orderId), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        suggestion_id: suggestionId,
        decision,
        final_text: decision === "edited" ? (finalText ?? "") : null,
      }),
      signal,
    });
    if (!response.ok) throw new DecisionError();
    const body: unknown = await response.json();
    if (!isSavedDecision(body)) throw new DecisionError();
    return body;
  } catch (error) {
    if (isAbort(error)) throw error;
    throw new DecisionError();
  }
}

const ACTIONS: readonly string[] = ["check_payment", "contact_seller", "trace_parcel", "warn_customer", "no_action"];
const DECISION_KINDS: readonly string[] = ["approved", "edited", "rejected"];

function isFigure(value: unknown): value is InvestigationFigure {
  if (typeof value !== "object" || value === null) return false;
  const figure = value as Partial<InvestigationFigure>;
  return typeof figure.key === "string" && typeof figure.label === "string" && typeof figure.display === "string";
}

function isSuggestion(value: unknown): value is Suggestion {
  if (typeof value !== "object" || value === null) return false;
  const suggestion = value as Partial<Suggestion>;
  return (
    typeof suggestion.suggestion_id === "string" &&
    typeof suggestion.action === "string" &&
    ACTIONS.includes(suggestion.action) &&
    typeof suggestion.action_label === "string" &&
    typeof suggestion.reason === "string" &&
    Array.isArray(suggestion.figures) &&
    suggestion.figures.every(isFigure)
  );
}

function isInvestigation(body: unknown): body is Investigation {
  if (typeof body !== "object" || body === null) return false;
  const value = body as Partial<Investigation>;
  if (
    typeof value.order_id !== "string" ||
    typeof value.data_date !== "string" ||
    typeof value.investigation_id !== "string" ||
    !Array.isArray(value.checked) ||
    !value.checked.every(isFigure) ||
    !Array.isArray(value.suggestions) ||
    !value.suggestions.every(isSuggestion)
  ) {
    return false;
  }
  if (value.status === "ready") return value.suggestions.length >= 1 && value.suggestions.length <= 3;
  return value.status === "no_suggestion" && value.suggestions.length === 0;
}

function isSavedDecision(body: unknown): body is SavedDecision {
  if (typeof body !== "object" || body === null) return false;
  const value = body as Partial<SavedDecision>;
  return (
    typeof value.suggestion_id === "string" &&
    typeof value.decision === "string" &&
    DECISION_KINDS.includes(value.decision) &&
    typeof value.decided_at === "string" &&
    typeof value.final_text === "string"
  );
}

/** "29 December 2026, 14:15": en-GB long date and 24-hour time, in the browser's time zone. */
export function formatDecidedAt(decidedAt: string): string {
  const when = new Date(decidedAt);
  const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "long", year: "numeric" }).format(when);
  const time = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(when);
  return `${day}, ${time}`;
}
