// DR-06 (#58): evidence from past reviews on the at-risk orders list
// (spec tasks/work/OV-04/DR-06/spec.md §6.1, §6.2, §8; plan §9).
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import ReviewEvidence from "../src/features/risks/ReviewEvidence.tsx";
import RiskTable from "../src/features/risks/RiskTable.tsx";
import {
  RULE_NAMES,
  ReviewEvidenceError,
  fetchReviewEvidence,
  reviewEvidenceUrl,
  type AtRiskOrder,
  type ReviewEvidence as Evidence,
  type ReviewSource,
  type RuleCode,
} from "../src/features/risks/api.ts";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// --- fixtures ---------------------------------------------------------------------------

function source(id: string, overrides: Partial<ReviewSource> = {}): ReviewSource {
  return {
    review_id: id,
    answered_on: "2018-05-14",
    score: 2,
    match: "seller",
    region_state: null,
    original_text: `Atrasou muito (${id})`,
    translation: `It was very late (${id})`,
    ...overrides,
  };
}

function evidence(overrides: Partial<Evidence> = {}): Evidence {
  return {
    order_id: "o1",
    data_date: "2018-06-30",
    status: "ready",
    seller_used: true,
    relevant_reviews: 41,
    summary: [
      { text: "Several customers said orders from this seller arrived late.", source_ids: ["r1", "r3"] },
      { text: "Others praised the packaging.", source_ids: ["r2"] },
    ],
    summary_note: null,
    sources: [source("r1"), source("r2"), source("r3", { match: "region", region_state: "BA" })],
    ...overrides,
  };
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

const NOT_AT_RISK = { detail: { code: "ORDER_NOT_AT_RISK", message: "Review evidence is not available for this order." } };
const UNAVAILABLE = { detail: { code: "REVIEW_EVIDENCE_UNAVAILABLE", message: "Review evidence is not available right now" } };

// --- T11: the request ---------------------------------------------------------------------

describe("fetchReviewEvidence", () => {
  test("calls the relative URL with the order ID as one encoded path segment", async () => {
    const fetchMock = vi.fn().mockResolvedValue(json(evidence()));
    vi.stubGlobal("fetch", fetchMock);
    await fetchReviewEvidence("o1");
    expect(fetchMock.mock.calls[0]![0]).toBe("/api/risks/orders/o1/review-evidence");
    expect(reviewEvidenceUrl("a/b?c")).toBe("/api/risks/orders/a%2Fb%3Fc/review-evidence");
  });

  test.each([
    ["ready", evidence()],
    ["sources_only", evidence({ status: "sources_only", summary: null, summary_note: "unchecked" })],
    ["not_enough_reviews", evidence({ status: "not_enough_reviews", summary: null, sources: [], relevant_reviews: 2 })],
  ])("returns a %s body unchanged", async (_status, body) => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(json(body)));
    await expect(fetchReviewEvidence("o1")).resolves.toEqual(body);
  });

  test("a 422 ORDER_NOT_AT_RISK rejects with not_at_risk", async () => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(json(NOT_AT_RISK, 422)));
    await expect(fetchReviewEvidence("o1")).rejects.toMatchObject({ kind: "not_at_risk" });
  });

  test.each([
    ["a 503 REVIEW_EVIDENCE_UNAVAILABLE", () => Promise.resolve(json(UNAVAILABLE, 503))],
    ["a 503 RISK_DATA_UNAVAILABLE", () => Promise.resolve(json({ detail: { code: "RISK_DATA_UNAVAILABLE" } }, 503))],
    ["a 422 with another body", () => Promise.resolve(json({ detail: [{ msg: "x" }] }, 422))],
    ["a network failure", () => Promise.reject(new TypeError("Failed to fetch"))],
    ["unreadable JSON", () => Promise.resolve(new Response("not json", { status: 200 }))],
    ["a wrong-shape body", () => Promise.resolve(json({ status: "ready" }))],
    ["an unknown status", () => Promise.resolve(json(evidence({ status: "maybe" as never })))],
    ["ready without a summary", () => Promise.resolve(json(evidence({ summary: null })))],
    ["a source missing its text", () => Promise.resolve(json(evidence({ sources: [{ review_id: "r1" } as never] })))],
  ])("%s rejects with unavailable (AC-76)", async (_case, respond) => {
    vi.stubGlobal("fetch", vi.fn().mockImplementation(respond));
    const error = await fetchReviewEvidence("o1").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ReviewEvidenceError);
    expect((error as ReviewEvidenceError).kind).toBe("unavailable");
  });

  test("an abort is rethrown unchanged", async () => {
    const abort = new DOMException("aborted", "AbortError");
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(abort));
    await expect(fetchReviewEvidence("o1", new AbortController().signal)).rejects.toBe(abort);
  });
});

// --- T12: the component (spec §6.2) ---------------------------------------------------------

function stubFetch(...responses: Array<Response | Promise<Response>>) {
  const mock = vi.fn<typeof fetch>();
  for (const response of responses) mock.mockImplementationOnce(() => Promise.resolve(response));
  vi.stubGlobal("fetch", mock);
  return mock;
}

function showButton(): HTMLButtonElement {
  return screen.getByRole("button", { name: /review evidence/ }) as HTMLButtonElement;
}

async function show(...responses: Array<Response | Promise<Response>>) {
  const mock = stubFetch(...responses);
  render(<ReviewEvidence orderId="o1" />);
  fireEvent.click(showButton());
  return mock;
}

function statuses(): string[] {
  return screen.queryAllByRole("status").map((node) => node.textContent ?? "");
}

describe("ReviewEvidence", () => {
  test("closed, it shows only the button and asks for nothing (BR59)", () => {
    const mock = stubFetch();
    render(<ReviewEvidence orderId="o1" />);
    expect(showButton().textContent).toBe("Show review evidence");
    expect(showButton().getAttribute("aria-expanded")).toBe("false");
    expect(showButton().getAttribute("aria-controls")).toBe("review-evidence-o1");
    expect(mock).not.toHaveBeenCalled();
  });

  test("loading shows the status message and the button reads Hide", async () => {
    let resolve: (response: Response) => void = () => {};
    await show(new Promise<Response>((r) => (resolve = r)));
    expect(showButton().textContent).toBe("Hide review evidence");
    expect(showButton().getAttribute("aria-expanded")).toBe("true");
    expect(document.getElementById("review-evidence-o1")).not.toBeNull();
    expect(statuses()).toEqual(["Looking for past reviews…"]);
    await act(async () => resolve(json(evidence())));
  });

  test("AC-70, AC-71: ready shows the labelled summary with its review IDs, the sources and the limit note", async () => {
    await show(json(evidence()));
    const heading = await screen.findByRole("heading", { name: /What past customers said/ });
    expect(within(heading).getByText("AI-generated")).toBeTruthy();
    expect(screen.getByText(/arrived late\./).textContent).toBe(
      "Several customers said orders from this seller arrived late. (Review r1, Review r3)",
    );
    const sources = within(screen.getByRole("list", { name: "Past reviews" })).getAllByRole("listitem");
    expect(sources).toHaveLength(3);
    expect(within(sources[0]!).getByText("Review r1 · 14 May 2018 · 2 of 5 · Same seller")).toBeTruthy();
    expect(within(sources[2]!).getByText("Review r3 · 14 May 2018 · 2 of 5 · Same region (BA)")).toBeTruthy();
    expect(within(sources[0]!).getByText("Review (translated from Portuguese)")).toBeTruthy();
    expect(within(sources[0]!).getByText("Atrasou muito (r1)").getAttribute("lang")).toBe("en");
    // Here the AI's wording differs from the stored text, so it is shown too.
    expect(within(sources[0]!).getByText("AI rewording (AI-generated)")).toBeTruthy();
    expect(within(sources[0]!).getByText("It was very late (r1)")).toBeTruthy();
    expect(screen.getByText("Past reviews describe other orders. They cannot show why this order may be late.")).toBeTruthy();
    expect(screen.queryByText(/could not be checked/)).toBeNull();
  });

  test("with no AI wording, or one the same as the stored text, only the stored English text is shown", async () => {
    await show(json(evidence({ sources: [
      source("r1", { translation: null }),
      source("r2", { original_text: "It was late", translation: " It was late " }),
      source("r3"),
    ] })));
    const sources = within(await screen.findByRole("list", { name: "Past reviews" })).getAllByRole("listitem");
    expect(within(sources[0]!).queryByText("AI rewording (AI-generated)")).toBeNull();
    expect(within(sources[1]!).queryByText("AI rewording (AI-generated)")).toBeNull();
    expect(within(sources[1]!).getAllByText(/It was late/)).toHaveLength(1);
    expect(within(sources[2]!).getByText("AI rewording (AI-generated)")).toBeTruthy();
    expect(screen.queryByText("Translation not available")).toBeNull();
  });

  test("AC-72: sources_only shows the note and the sources, and no summary", async () => {
    await show(json(evidence({ status: "sources_only", summary: null, summary_note: "unchecked" })));
    expect(await screen.findByText(
      "The summary could not be checked against the reviews, so only the reviews are shown.",
    )).toBeTruthy();
    expect(screen.queryByRole("heading", { name: /What past customers said/ })).toBeNull();
    expect(within(screen.getByRole("list", { name: "Past reviews" })).getAllByRole("listitem")).toHaveLength(3);
    expect(screen.getByText(/They cannot show why this order may be late\./)).toBeTruthy();
  });

  test("AC-73: not_enough_reviews shows the message with the data date and no sources", async () => {
    await show(json(evidence({ status: "not_enough_reviews", summary: null, sources: [], relevant_reviews: 2 })));
    await screen.findByText("Not enough reviews");
    expect(statuses()).toEqual([
      "Not enough reviews Fewer than 3 past reviews of this seller or region were answered by 30 June 2018.",
    ]);
    expect(screen.queryByRole("list", { name: "Past reviews" })).toBeNull();
  });

  test("AC-77: an order with no seller says only region reviews are used", async () => {
    await show(json(evidence({ seller_used: false, sources: [source("r1", { match: "region", region_state: "BA" })] })));
    expect(await screen.findByText("This order has no seller, so only reviews from the same region are used.")).toBeTruthy();
  });

  test.each([
    ["a 503", () => json(UNAVAILABLE, 503)],
    ["a wrong-shape body", () => json({ status: "ready" })],
    ["a network failure", () => Promise.reject(new TypeError("Failed to fetch"))],
  ])("AC-76: %s shows Review evidence is not available right now", async (_case, respond) => {
    await show(respond() as Promise<Response>);
    expect(await screen.findByText("Review evidence is not available right now")).toBeTruthy();
    expect(screen.getByText("Review evidence is not available right now").getAttribute("role")).toBe("status");
  });

  test("a 422 ORDER_NOT_AT_RISK shows the not-for-this-order message", async () => {
    await show(json(NOT_AT_RISK, 422));
    expect(await screen.findByText("Review evidence is not available for this order.")).toBeTruthy();
  });

  test("no message uses role=alert", async () => {
    await show(json(UNAVAILABLE, 503));
    await screen.findByText("Review evidence is not available right now");
    expect(screen.queryAllByRole("alert")).toEqual([]);
  });

  test("AC-80: hiding aborts a pending request and showing again asks again", async () => {
    const signals: AbortSignal[] = [];
    const mock = vi.fn<typeof fetch>((_url, init) => {
      signals.push(init!.signal!);
      return new Promise<Response>(() => {});
    });
    vi.stubGlobal("fetch", mock);
    render(<ReviewEvidence orderId="o1" />);
    fireEvent.click(showButton());
    fireEvent.click(showButton());
    expect(signals[0]!.aborted).toBe(true);
    expect(document.getElementById("review-evidence-o1")).toBeNull();
    fireEvent.click(showButton());
    expect(mock).toHaveBeenCalledTimes(2);
    expect(signals[1]!.aborted).toBe(false);
  });
});

// --- T12: in the expanded row of the table (spec §6.2 RiskTable) ------------------------------

const RULE_CODES = Object.keys(RULE_NAMES) as RuleCode[];

function atRiskOrder(id: string): AtRiskOrder {
  return {
    order_id: id,
    level: "High",
    score: 5,
    promised_date: "2018-07-02",
    days_left: 2,
    seller: { seller_id: "3442f8959a84dea7ee197c632cb2df15", state: "SP" },
    other_sellers: 0,
    customer_state: "BA",
    categories: ["housewares"],
    rules: RULE_CODES.map((rule) => ({ rule, status: rule === "RK2" ? "matched" : "not_matched", missing: null })),
    reasons: [{ rule: "RK2", severity: "High", text: "Seller is 4 days past the handover deadline.", facts: {} }],
  };
}

describe("RiskTable with review evidence", () => {
  test("AC-80: the list asks for no evidence; the control appears only in the expanded row, below the reasons", () => {
    const mock = stubFetch();
    render(<RiskTable orders={[atRiskOrder("a"), atRiskOrder("b")]} />);
    expect(screen.queryByRole("button", { name: /review evidence/ })).toBeNull();
    fireEvent.click(screen.getAllByRole("button", { name: "Show all reasons" })[0]!);
    const buttons = screen.getAllByRole("button", { name: "Show review evidence" });
    expect(buttons).toHaveLength(1);
    const reasons = screen.getByRole("list", { name: "All reasons" });
    expect(reasons.compareDocumentPosition(buttons[0]!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(mock).not.toHaveBeenCalled();
  });

  test("AC-80: showing evidence leaves the rows, levels and reasons unchanged", async () => {
    const mock = stubFetch(json(evidence({ order_id: "a" })));
    render(<RiskTable orders={[atRiskOrder("a"), atRiskOrder("b")]} />);
    const before = screen.getByRole("table").querySelector("tbody")!.children[0]!.textContent;
    fireEvent.click(screen.getAllByRole("button", { name: "Show all reasons" })[0]!);
    fireEvent.click(screen.getByRole("button", { name: "Show review evidence" }));
    await screen.findByRole("heading", { name: /What past customers said/ });
    expect(mock).toHaveBeenCalledTimes(1);
    expect(mock.mock.calls[0]![0]).toBe("/api/risks/orders/a/review-evidence");
    const rows = screen.getByRole("table").querySelector("tbody")!.children;
    expect(rows[0]!.textContent!.replace("Hide reasons", "Show all reasons")).toBe(before);
    expect(within(screen.getByRole("list", { name: "All reasons" })).getAllByRole("listitem").map((li) => li.textContent)).toEqual([
      "Seller is 4 days past the handover deadline.",
    ]);
  });
});
