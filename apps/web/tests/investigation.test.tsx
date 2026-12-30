// DR-07 (#59): investigate and suggest an action, in the expanded row of a High order
// (spec tasks/work/OV-04/DR-07/spec.md §6.1, §6.2, §8; plan §9).
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import InvestigationPanel from "../src/features/risks/InvestigationPanel.tsx";
import RiskTable from "../src/features/risks/RiskTable.tsx";
import {
  DecisionError,
  InvestigationError,
  RULE_NAMES,
  decisionsUrl,
  formatDecidedAt,
  investigationUrl,
  saveDecision,
  startInvestigation,
  type AtRiskOrder,
  type Investigation,
  type InvestigationFigure,
  type Level,
  type RuleCode,
  type Suggestion,
} from "../src/features/risks/api.ts";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// --- fixtures ---------------------------------------------------------------------------

function figure(key: string, label: string, value: unknown, display: string): InvestigationFigure {
  return { key, label, value, display };
}

const IN_TRANSIT = figure("order.days_in_transit", "Days in transit", 19, "19");
const ROUTE = figure("route.average_transit_days", "Usual days in transit on this route", 11.6, "11.6");
const SHARE = figure("seller.late_handover_share", "Seller's late handovers (180 days)", null, "Not available");
const REVIEWS = figure("reviews.past_reviews", "Past reviews of this seller", 0, "No past reviews");

function suggestion(id: string, overrides: Partial<Suggestion> = {}): Suggestion {
  return {
    suggestion_id: id,
    action: "trace_parcel",
    action_label: "Ask the carrier to trace the parcel",
    reason: "The parcel has been in transit much longer than usual on this route.",
    figures: [IN_TRANSIT, ROUTE],
    ...overrides,
  };
}

function investigation(overrides: Partial<Investigation> = {}): Investigation {
  return {
    order_id: "o1",
    data_date: "2018-06-30",
    investigation_id: "inv_1",
    status: "ready",
    checked: [IN_TRANSIT, ROUTE, SHARE, REVIEWS],
    suggestions: [
      suggestion("sug_1"),
      suggestion("sug_2", { action: "warn_customer", action_label: "Warn the customer", reason: "The promised date may be missed.", figures: [IN_TRANSIT] }),
    ],
    ...overrides,
  };
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

const NOT_HIGH = { detail: { code: "ORDER_NOT_HIGH", message: "Investigate is available only for High orders." } };
const UNAVAILABLE = { detail: { code: "AI_SUGGESTIONS_UNAVAILABLE", message: "AI suggestions are not available right now" } };
const SAVED = { suggestion_id: "sug_1", decision: "approved", decided_at: "2026-12-29T09:15:02Z", final_text: "The parcel has been in transit much longer than usual on this route." };

function stubFetch(...responses: (Response | Error | DOMException)[]) {
  const mock = vi.fn();
  for (const response of responses) {
    if (!(response instanceof Response)) mock.mockRejectedValueOnce(response);
    else mock.mockResolvedValueOnce(response);
  }
  vi.stubGlobal("fetch", mock);
  return mock;
}

// --- T9: the requests (spec §6.1, §8) ------------------------------------------------------

describe("startInvestigation", () => {
  test("POSTs to the relative URL with the order ID as one encoded path segment", async () => {
    const mock = stubFetch(json(investigation()));
    await expect(startInvestigation("o1")).resolves.toEqual(investigation());
    expect(mock.mock.calls[0]![0]).toBe("/api/risks/orders/o1/investigation");
    expect(mock.mock.calls[0]![1]).toMatchObject({ method: "POST" });
    expect(investigationUrl("a/b?c")).toBe("/api/risks/orders/a%2Fb%3Fc/investigation");
    expect(decisionsUrl("a/b?c")).toBe("/api/risks/orders/a%2Fb%3Fc/decisions");
  });

  test("returns a no_suggestion body unchanged", async () => {
    const body = investigation({ status: "no_suggestion", suggestions: [] });
    stubFetch(json(body));
    await expect(startInvestigation("o1")).resolves.toEqual(body);
  });

  test("422 ORDER_NOT_HIGH rejects with not_high", async () => {
    stubFetch(json(NOT_HIGH, 422));
    await expect(startInvestigation("o1")).rejects.toMatchObject({ kind: "not_high" });
  });

  test.each([
    ["503 AI unavailable", () => json(UNAVAILABLE, 503)],
    ["503 risk data", () => json({ detail: { code: "RISK_DATA_UNAVAILABLE", message: "x" } }, 503)],
    ["another 422", () => json({ detail: [{ msg: "bad" }] }, 422)],
    ["network error", () => new TypeError("Failed to fetch")],
    ["unreadable JSON", () => new Response("not json", { status: 200 })],
    ["wrong shape", () => json({ status: "ready" })],
    ["ready without suggestions", () => json(investigation({ suggestions: [] }))],
    ["four suggestions", () => json(investigation({ suggestions: ["a", "b", "c", "d"].map((id) => suggestion(id)) }))],
    ["an unknown action", () => json(investigation({ suggestions: [suggestion("s", { action: "send_email" as never })] }))],
  ])("%s rejects with unavailable", async (_name, make) => {
    stubFetch(make());
    const error = await startInvestigation("o1").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(InvestigationError);
    expect((error as InvestigationError).kind).toBe("unavailable");
  });

  test("an abort is rethrown unchanged", async () => {
    const abort = new DOMException("Aborted", "AbortError");
    stubFetch(abort);
    await expect(startInvestigation("o1")).rejects.toBe(abort);
  });
});

describe("saveDecision", () => {
  test("POSTs the decision as JSON; final_text only for an edit", async () => {
    const mock = stubFetch(json(SAVED), json({ ...SAVED, decision: "edited", final_text: "Call." }));
    await expect(saveDecision("o1", "sug_1", "approved")).resolves.toEqual(SAVED);
    const [url, init] = mock.mock.calls[0]!;
    expect(url).toBe("/api/risks/orders/o1/decisions");
    expect(init).toMatchObject({ method: "POST", headers: { "Content-Type": "application/json" } });
    expect(JSON.parse(init.body)).toEqual({ suggestion_id: "sug_1", decision: "approved", final_text: null });
    await saveDecision("o1", "sug_1", "edited", "Call.");
    expect(JSON.parse(mock.mock.calls[1]![1].body)).toEqual({ suggestion_id: "sug_1", decision: "edited", final_text: "Call." });
  });

  test.each([
    ["422 INVALID_DECISION", () => json({ detail: { code: "INVALID_DECISION", message: "x" } }, 422)],
    ["422 SUGGESTION_NOT_FOUND", () => json({ detail: { code: "SUGGESTION_NOT_FOUND", message: "x" } }, 422)],
    ["422 DECISION_ALREADY_MADE", () => json({ detail: { code: "DECISION_ALREADY_MADE", message: "x" } }, 422)],
    ["503 DECISIONS_UNAVAILABLE", () => json({ detail: { code: "DECISIONS_UNAVAILABLE", message: "x" } }, 503)],
    ["network error", () => new TypeError("Failed to fetch")],
    ["wrong shape", () => json({ decision: "approved" })],
  ])("%s rejects with save_failed", async (_name, make) => {
    stubFetch(make());
    const error = await saveDecision("o1", "sug_1", "approved").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(DecisionError);
    expect((error as DecisionError).kind).toBe("save_failed");
  });

  test("an abort is rethrown unchanged", async () => {
    const abort = new DOMException("Aborted", "AbortError");
    stubFetch(abort);
    await expect(saveDecision("o1", "sug_1", "rejected")).rejects.toBe(abort);
  });
});

test("formatDecidedAt gives an en-GB long date and a 24-hour time", () => {
  const text = formatDecidedAt("2026-12-29T09:15:02Z");
  expect(text).toMatch(/^\d{1,2} (December|January) (2026|2027), \d{2}:\d{2}$/);
  const local = new Date("2026-12-29T09:15:02Z");
  expect(text).toContain(`${String(local.getHours()).padStart(2, "0")}:${String(local.getMinutes()).padStart(2, "0")}`);
});

// --- T10: the panel (spec §6.2) ------------------------------------------------------------------

async function investigate(mock = stubFetch(json(investigation()))) {
  render(<InvestigationPanel orderId="o1" />);
  fireEvent.click(screen.getByRole("button", { name: "Investigate" }));
  await screen.findByRole("heading", { name: /Suggested next steps/ });
  return mock;
}

function item(index: number) {
  return within(screen.getAllByRole("listitem").filter((li) => li.classList.contains("investigation__suggestion"))[index]!);
}

describe("InvestigationPanel", () => {
  test("BR76: nothing is asked until Investigate is selected; running shows Investigating… and disables it", async () => {
    let resolve!: (r: Response) => void;
    const mock = vi.fn().mockReturnValue(new Promise<Response>((r) => (resolve = r)));
    vi.stubGlobal("fetch", mock);
    render(<InvestigationPanel orderId="o1" />);
    expect(mock).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Investigate" }));
    expect((screen.getByRole("status")).textContent).toContain("Investigating…");
    expect((screen.getByRole("button", { name: "Investigate" }) as HTMLButtonElement).disabled).toBe(true);
    await act(async () => resolve(json(investigation())));
    expect((screen.getByRole("button", { name: "Investigate" }) as HTMLButtonElement).disabled).toBe(false);
  });

  test("AC-82, AC-84: the suggestions in order, labelled AI-generated, with their figures and the note", async () => {
    await investigate();
    const heading = screen.getByRole("heading", { name: /Suggested next steps/ });
    expect(within(heading).getByText("AI-generated")).toBeTruthy();
    expect(screen.getByText("Suggestions only. Nothing is sent and no order is changed.")).toBeTruthy();
    expect(item(0).getByText("Ask the carrier to trace the parcel")).toBeTruthy();
    expect(item(0).getByText("The parcel has been in transit much longer than usual on this route.")).toBeTruthy();
    expect(item(0).getByText("Based on:")).toBeTruthy();
    expect(within(item(0).getByRole("list", { name: "Based on:" })).getAllByRole("listitem").map((li) => li.textContent)).toEqual([
      "Days in transit: 19",
      "Usual days in transit on this route: 11.6",
    ]);
    expect(item(1).getByText("Warn the customer")).toBeTruthy();
  });

  test("AC-93, AC-94: What was checked lists every figure, with Not available and No past reviews", async () => {
    await investigate();
    expect(within(screen.getByRole("list", { name: "What was checked" })).getAllByRole("listitem").map((li) => li.textContent)).toEqual([
      "Days in transit: 19",
      "Usual days in transit on this route: 11.6",
      "Seller's late handovers (180 days): Not available",
      "Past reviews of this seller: No past reviews",
    ]);
  });

  test("AC-88: an undecided suggestion reads Waiting for approval and makes no request", async () => {
    const mock = await investigate();
    expect(item(0).getByText("Waiting for approval")).toBeTruthy();
    expect(item(1).getByText("Waiting for approval")).toBeTruthy();
    expect(mock).toHaveBeenCalledTimes(1);
    for (const name of ["Approve", "Edit", "Reject"]) expect((item(0).getByRole("button", { name }) as HTMLButtonElement).disabled).toBe(false);
  });

  test("AC-89: approve saves and shows Approved on {date and time} with the text; the buttons go", async () => {
    const mock = await investigate(stubFetch(json(investigation()), json(SAVED)));
    fireEvent.click(item(0).getByRole("button", { name: "Approve" }));
    const saved = await screen.findByText(`Approved on ${formatDecidedAt(SAVED.decided_at)}`);
    expect(document.activeElement).toBe(saved);
    expect(mock.mock.calls[1]![0]).toBe("/api/risks/orders/o1/decisions");
    expect(JSON.parse(mock.mock.calls[1]![1].body)).toEqual({ suggestion_id: "sug_1", decision: "approved", final_text: null });
    expect(item(0).queryByRole("button", { name: "Approve" })).toBeNull();
    expect(item(0).queryByText("Waiting for approval")).toBeNull();
    expect(item(1).getByText("Waiting for approval")).toBeTruthy();
  });

  test("AC-89: reject shows Rejected on {date and time}", async () => {
    await investigate(stubFetch(json(investigation()), json({ ...SAVED, decision: "rejected" })));
    fireEvent.click(item(0).getByRole("button", { name: "Reject" }));
    expect(await screen.findByText(`Rejected on ${formatDecidedAt(SAVED.decided_at)}`)).toBeTruthy();
  });

  test("AC-89: edit opens a labelled box with the reason; Save sends the text and shows Edited and approved on", async () => {
    const mock = await investigate(stubFetch(json(investigation()), json({ ...SAVED, decision: "edited", final_text: "Ask the carrier today." })));
    fireEvent.click(item(0).getByRole("button", { name: "Edit" }));
    const box = item(0).getByLabelText("Text of the suggestion");
    expect((box as HTMLTextAreaElement).maxLength).toBe(500); // the server's limit (spec §6.1)
    expect((box as HTMLTextAreaElement).value).toBe("The parcel has been in transit much longer than usual on this route.");
    fireEvent.change(box, { target: { value: "Ask the carrier today." } });
    fireEvent.click(item(0).getByRole("button", { name: "Save" }));
    expect(await screen.findByText(`Edited and approved on ${formatDecidedAt(SAVED.decided_at)}`)).toBeTruthy();
    expect(item(0).getByText("Ask the carrier today.")).toBeTruthy();
    expect(JSON.parse(mock.mock.calls[1]![1].body)).toEqual({ suggestion_id: "sug_1", decision: "edited", final_text: "Ask the carrier today." });
  });

  test("an empty edit shows Enter the text of the suggestion. and sends nothing; Cancel goes back", async () => {
    const mock = await investigate();
    fireEvent.click(item(0).getByRole("button", { name: "Edit" }));
    fireEvent.change(item(0).getByLabelText("Text of the suggestion"), { target: { value: "   " } });
    fireEvent.click(item(0).getByRole("button", { name: "Save" }));
    expect(item(0).getByText("Enter the text of the suggestion.")).toBeTruthy();
    expect(mock).toHaveBeenCalledTimes(1);
    fireEvent.click(item(0).getByRole("button", { name: "Cancel" }));
    expect(item(0).getByRole("button", { name: "Approve" })).toBeTruthy();
    expect(item(0).getByText("Waiting for approval")).toBeTruthy();
  });

  test("while saving the buttons are disabled and it still reads Waiting for approval", async () => {
    let resolve!: (r: Response) => void;
    const mock = stubFetch(json(investigation()));
    await investigate(mock);
    mock.mockReturnValueOnce(new Promise<Response>((r) => (resolve = r)));
    fireEvent.click(item(0).getByRole("button", { name: "Approve" }));
    expect(item(0).getByText("Waiting for approval")).toBeTruthy();
    for (const name of ["Approve", "Edit", "Reject"]) expect((item(0).getByRole("button", { name }) as HTMLButtonElement).disabled).toBe(true);
    await act(async () => resolve(json(SAVED)));
  });

  test.each([
    ["503", () => json({ detail: { code: "DECISIONS_UNAVAILABLE", message: "x" } }, 503)],
    ["422 not found", () => json({ detail: { code: "SUGGESTION_NOT_FOUND", message: "x" } }, 422)],
    ["network", () => new TypeError("Failed to fetch")],
  ])("AC-90: a failed save (%s) shows the save error and keeps Waiting for approval with its buttons", async (_name, make) => {
    await investigate(stubFetch(json(investigation()), make()));
    fireEvent.click(item(0).getByRole("button", { name: "Approve" }));
    expect(await item(0).findByText("Your decision could not be saved. Try again.")).toBeTruthy();
    expect(item(0).getByText("Waiting for approval")).toBeTruthy();
    expect((item(0).getByRole("button", { name: "Approve" }) as HTMLButtonElement).disabled).toBe(false);
  });

  test("AC-90: a failed edit keeps the edited text to try again", async () => {
    await investigate(stubFetch(json(investigation()), json({ detail: { code: "DECISIONS_UNAVAILABLE", message: "x" } }, 503)));
    fireEvent.click(item(0).getByRole("button", { name: "Edit" }));
    fireEvent.change(item(0).getByLabelText("Text of the suggestion"), { target: { value: "Mine." } });
    fireEvent.click(item(0).getByRole("button", { name: "Save" }));
    expect(await item(0).findByText("Your decision could not be saved. Try again.")).toBeTruthy();
    expect((item(0).getByLabelText("Text of the suggestion") as HTMLTextAreaElement).value).toBe("Mine.");
  });

  test("AC-95: no_suggestion reads No suggestion could be made, then What was checked", async () => {
    stubFetch(json(investigation({ status: "no_suggestion", suggestions: [] })));
    render(<InvestigationPanel orderId="o1" />);
    fireEvent.click(screen.getByRole("button", { name: "Investigate" }));
    expect(await screen.findByText("No suggestion could be made")).toBeTruthy();
    expect(screen.getByRole("list", { name: "What was checked" })).toBeTruthy();
    expect(screen.queryByRole("heading", { name: /Suggested next steps/ })).toBeNull();
  });

  test.each([
    ["AI unavailable", () => json(UNAVAILABLE, 503), "AI suggestions are not available right now"],
    ["no key / network", () => new TypeError("Failed to fetch"), "AI suggestions are not available right now"],
    ["not High", () => json(NOT_HIGH, 422), "Investigate is available only for High orders."],
  ])("AC-91: %s shows its message with role=status", async (_name, make, message) => {
    stubFetch(make());
    render(<InvestigationPanel orderId="o1" />);
    fireEvent.click(screen.getByRole("button", { name: "Investigate" }));
    expect((await screen.findByText(message)).getAttribute("role")).toBe("status");
    expect(screen.queryByRole("alert")).toBeNull();
    expect((screen.getByRole("button", { name: "Investigate" }) as HTMLButtonElement).disabled).toBe(false);
  });

  test("Investigate again replaces the suggestions with a new investigation", async () => {
    const second = investigation({ investigation_id: "inv_2", suggestions: [suggestion("sug_9", { action: "no_action", action_label: "No action needed", reason: "Wait." })] });
    const mock = await investigate(stubFetch(json(investigation()), json(second)));
    fireEvent.click(screen.getByRole("button", { name: "Investigate" }));
    expect(await screen.findByText("No action needed")).toBeTruthy();
    expect(screen.queryByText("Ask the carrier to trace the parcel")).toBeNull();
    expect(mock).toHaveBeenCalledTimes(2);
  });

  test("leaving (collapsing the row) aborts a pending request", () => {
    const mock = vi.fn().mockReturnValue(new Promise<Response>(() => {}));
    vi.stubGlobal("fetch", mock);
    const { unmount } = render(<InvestigationPanel orderId="o1" />);
    fireEvent.click(screen.getByRole("button", { name: "Investigate" }));
    const signal = mock.mock.calls[0]![1].signal as AbortSignal;
    expect(signal.aborted).toBe(false);
    unmount();
    expect(signal.aborted).toBe(true);
  });

  test("text from the server is shown as text, never as HTML", async () => {
    const html = "<img src=x onerror=alert(1)>The parcel is late.";
    await investigate(stubFetch(json(investigation({ suggestions: [suggestion("sug_1", { reason: html })] }))));
    expect(item(0).getByText(html)).toBeTruthy();
    expect(document.querySelector("img")).toBeNull();
  });
});

// --- T10: in the expanded row of the table (spec §6.2 RiskTable; AC-83) -------------------------------

const RULE_CODES = Object.keys(RULE_NAMES) as RuleCode[];

function atRiskOrder(id: string, level: Level): AtRiskOrder {
  return {
    order_id: id,
    level,
    score: level === "High" ? 5 : 2,
    promised_date: "2018-07-02",
    days_left: 2,
    seller: { seller_id: "3442f8959a84dea7ee197c632cb2df15", state: "SP" },
    other_sellers: 0,
    customer_state: "BA",
    categories: ["housewares"],
    rules: RULE_CODES.map((rule) => ({ rule, status: rule === "RK4" ? "matched" : "not_matched", missing: null })),
    reasons: [{ rule: "RK4", severity: "Medium", text: "Promised in 2 days.", facts: {} }],
  };
}

describe("RiskTable with the investigation panel", () => {
  test("AC-83, BR76: Investigate appears only in the expanded row of a High order, below review evidence, and asks nothing", () => {
    const mock = stubFetch();
    render(<RiskTable orders={[atRiskOrder("h", "High"), atRiskOrder("m", "Medium"), atRiskOrder("l", "Low")]} />);
    expect(screen.queryByRole("button", { name: "Investigate" })).toBeNull();
    const toggles = screen.getAllByRole("button", { name: "Show all reasons" });
    fireEvent.click(toggles[1]!);
    fireEvent.click(toggles[2]!);
    expect(screen.queryByRole("button", { name: "Investigate" })).toBeNull();
    fireEvent.click(toggles[0]!);
    const buttons = screen.getAllByRole("button", { name: "Investigate" });
    expect(buttons).toHaveLength(1);
    const evidence = screen.getAllByRole("button", { name: "Show review evidence" })[0]!;
    expect(evidence.compareDocumentPosition(buttons[0]!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(mock).not.toHaveBeenCalled();
  });

  test("AC-92: an investigation leaves the rows, levels and reasons unchanged", async () => {
    const mock = stubFetch(json(investigation({ order_id: "h" })));
    render(<RiskTable orders={[atRiskOrder("h", "High"), atRiskOrder("m", "Medium")]} />);
    const before = screen.getByRole("table").querySelector("tbody")!.children[0]!.textContent;
    fireEvent.click(screen.getAllByRole("button", { name: "Show all reasons" })[0]!);
    fireEvent.click(screen.getByRole("button", { name: "Investigate" }));
    await screen.findByRole("heading", { name: /Suggested next steps/ });
    expect(mock.mock.calls[0]![0]).toBe("/api/risks/orders/h/investigation");
    const rows = screen.getByRole("table").querySelector("tbody")!.children;
    expect(rows[0]!.textContent!.replace("Hide reasons", "Show all reasons")).toBe(before);
  });
});
