// DR-04 (#56): plain-language reasons on the at-risk orders list
// (spec tasks/work/OV-04/DR-04/spec.md §6.2, plan §9).
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import {
  RULE_NAMES,
  type AtRiskOrder,
  type AtRiskOrders,
  type Reason,
  type RuleCode,
  type RuleResult,
} from "../src/features/risks/api.ts";
import AtRiskOrdersPage from "../src/pages/AtRiskOrdersPage.tsx";

beforeEach(() => {
  window.history.replaceState(null, "", "/risks/orders");
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

// --- fixtures ---------------------------------------------------------------------------

const RULE_CODES = Object.keys(RULE_NAMES) as RuleCode[];

const HANDOVER: Reason = {
  rule: "RK2",
  severity: "High",
  text: "Seller is 4 days past the handover deadline.",
  facts: { days_past_deadline: 4 },
};
const STUCK: Reason = {
  rule: "RK3",
  severity: "High",
  text: "In transit for 18 days. This route usually takes 10.",
  facts: { days_in_transit: 18, usual_transit_days: 10 },
};
const DISTANCE: Reason = {
  rule: "RK7",
  severity: "Medium",
  text: "Orders from SP to BA are often late.",
  facts: { seller_state: "SP", customer_state: "BA" },
};
const NEAR: Reason = { rule: "RK4", severity: "Medium", text: "Promised in 1 day.", facts: { days_left: 1 } };

function rules(matched: RuleCode[], unavailable: Partial<Record<RuleCode, string>> = {}): RuleResult[] {
  return RULE_CODES.map((rule) => {
    if (matched.includes(rule)) return { rule, status: "matched", missing: null };
    if (rule in unavailable) return { rule, status: "not_available", missing: unavailable[rule] ?? "" };
    return { rule, status: "not_matched", missing: null };
  });
}

function order(id: string, reasons: Reason[] | undefined, unavailable: Partial<Record<RuleCode, string>> = {}): AtRiskOrder {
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
    rules: rules((reasons ?? []).map((reason) => reason.rule), unavailable),
    ...(reasons === undefined ? {} : { reasons }),
  };
}

function page(orders: AtRiskOrder[], overrides: Partial<AtRiskOrders> = {}): AtRiskOrders {
  return {
    data_date: "2018-06-30",
    eligible_orders: 1_717,
    at_risk_orders: 672,
    matching_orders: orders.length,
    page: 1,
    page_size: 50,
    pages: 1,
    orders,
    filters: {
      levels: [{ value: "High", orders: 75 }],
      risks: RULE_CODES.map((rule) => ({ value: rule, name: RULE_NAMES[rule], severity: "High", orders: 1 })),
      categories: [],
      sellers: [],
      seller_states: [],
      customer_states: [],
    },
    ...overrides,
  };
}

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

function stubFetch(...responses: Response[]) {
  const mock = vi.fn<typeof fetch>();
  for (const response of responses) mock.mockResolvedValueOnce(response);
  vi.stubGlobal("fetch", mock);
  return mock;
}

async function showPage(...responses: Response[]) {
  stubFetch(...responses);
  render(<AtRiskOrdersPage />);
  await screen.findByRole("table");
}

/** The order rows only (not the header, not the expanded rows). */
function orderRows(): HTMLElement[] {
  const [, ...body] = within(screen.getByRole("table")).getAllByRole("row");
  return body.filter((row) => !row.classList.contains("risk-table__reasons"));
}

function risksCell(row: HTMLElement): HTMLElement {
  return within(row).getAllByRole("cell")[7]!;
}

function toggle(row: HTMLElement): HTMLButtonElement {
  return within(row).getByRole("button") as HTMLButtonElement;
}

function allReasons(): string[] {
  const list = screen.getByRole("list", { name: "All reasons" });
  return within(list).getAllByRole("listitem").map((item) => item.textContent ?? "");
}

// --- tests --------------------------------------------------------------------------------

describe("reasons", () => {
  test("AC-46, AC-52: the row shows reasons[0].text as its main reason, in the Risks cell", async () => {
    await showPage(jsonResponse(200, page([order("a", [HANDOVER, DISTANCE])])));
    const cell = risksCell(orderRows()[0]!);
    expect(within(cell).getByText("Seller is 4 days past the handover deadline.")).toBeTruthy();
    expect(within(cell).queryByText(DISTANCE.text)).toBeNull();
    // The rule-name list is unchanged (OV-04 AC-31).
    expect(within(cell).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
      RULE_NAMES.RK2,
      RULE_NAMES.RK7,
    ]);
  });

  test("AC-47: the expanded row lists every reason in the order received", async () => {
    await showPage(jsonResponse(200, page([order("a", [HANDOVER, STUCK, DISTANCE])])));
    fireEvent.click(toggle(orderRows()[0]!));
    expect(allReasons()).toEqual([HANDOVER.text, STUCK.text, DISTANCE.text]);
  });

  test("AC-50: the expanded row shows 'Not available: <missing>' and no sentence for that rule", async () => {
    const missing = "fewer than 30 past deliveries on this route";
    await showPage(jsonResponse(200, page([order("d", [STUCK], { RK1: missing })])));
    fireEvent.click(toggle(orderRows()[0]!));
    expect(allReasons()).toEqual([STUCK.text]);
    const expanded = screen.getByRole("list", { name: "All reasons" }).parentElement!;
    const notAvailable = within(expanded).getAllByRole("list")[1]!;
    const items = within(notAvailable).getAllByRole("listitem");
    expect(items).toHaveLength(1);
    expect(items[0]!.textContent).toBe(`${RULE_NAMES.RK1}: Not available: ${missing}`);
  });

  test("AC-52: with several reasons the row shows only the first as its main reason", async () => {
    await showPage(jsonResponse(200, page([order("a", [STUCK, NEAR]), order("c", [NEAR])])));
    const [first, second] = orderRows();
    expect(within(risksCell(first!)).getByText(STUCK.text)).toBeTruthy();
    expect(within(risksCell(first!)).queryByText(NEAR.text)).toBeNull();
    expect(within(risksCell(second!)).getByText("Promised in 1 day.")).toBeTruthy();
  });

  test("AC-54: the toggle is a focusable native button whose aria-expanded and label switch", async () => {
    await showPage(jsonResponse(200, page([order("a", [HANDOVER, DISTANCE])])));
    const button = toggle(orderRows()[0]!);
    expect(button.tagName).toBe("BUTTON");
    expect(button.type).toBe("button");
    button.focus();
    expect(document.activeElement).toBe(button);
    expect(button.getAttribute("aria-expanded")).toBe("false");
    expect(button.textContent).toBe("Show all reasons");

    // Enter and Space on a focused native button fire a click.
    fireEvent.click(button);
    expect(button.getAttribute("aria-expanded")).toBe("true");
    expect(button.textContent).toBe("Hide reasons");
    const controlled = document.getElementById(button.getAttribute("aria-controls") ?? "");
    expect(controlled).not.toBeNull();
    expect(within(controlled!).getByRole("list", { name: "All reasons" })).toBeTruthy();

    fireEvent.click(button);
    expect(button.getAttribute("aria-expanded")).toBe("false");
    expect(button.textContent).toBe("Show all reasons");
    expect(screen.queryByRole("list", { name: "All reasons" })).toBeNull();
  });

  test("AC-55: the main reason and the first expanded reason are the same text", async () => {
    await showPage(jsonResponse(200, page([order("a", [HANDOVER, DISTANCE])])));
    const row = orderRows()[0]!;
    const main = within(risksCell(row)).getByText(HANDOVER.text).textContent;
    fireEvent.click(toggle(row));
    expect(allReasons()[0]).toBe(main);
  });

  test("several rows can be open at once; each opens below its own order", async () => {
    await showPage(jsonResponse(200, page([order("a", [HANDOVER]), order("b", [NEAR])])));
    const [first, second] = orderRows();
    fireEvent.click(toggle(first!));
    fireEvent.click(toggle(second!));
    const [, ...body] = within(screen.getByRole("table")).getAllByRole("row");
    expect(body.map((row) => row.classList.contains("risk-table__reasons"))).toEqual([false, true, false, true]);
    expect(screen.getAllByRole("list", { name: "All reasons" })).toHaveLength(2);
  });

  test("expanded rows collapse when a new page of results arrives", async () => {
    await showPage(
      jsonResponse(200, page([order("a", [HANDOVER])], { pages: 2 })),
      jsonResponse(200, page([order("a", [HANDOVER])], { page: 2, pages: 2 })),
    );
    fireEvent.click(toggle(orderRows()[0]!));
    expect(screen.getByRole("list", { name: "All reasons" })).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    await screen.findByText("Page 2 of 2");
    expect(screen.queryByRole("list", { name: "All reasons" })).toBeNull();
    expect(toggle(orderRows()[0]!).getAttribute("aria-expanded")).toBe("false");
  });

  test("AC-56: an order without reasons shows no main reason and no toggle; the 9 columns stay", async () => {
    await showPage(jsonResponse(200, page([order("old", undefined)])));
    const row = orderRows()[0]!;
    expect(within(row).queryByRole("button")).toBeNull();
    const headers = within(screen.getByRole("table"))
      .getAllByRole("columnheader")
      .map((cell) => cell.textContent);
    expect(headers).toEqual(["Level", "Order", "Score", "Promised", "Days left", "Seller", "Destination", "Risks", "Not available"]);
  });

  test("error: on 503 the page shows only the unavailable message, with no reasons", async () => {
    stubFetch(jsonResponse(503, { detail: { code: "RISK_DATA_UNAVAILABLE", message: "x" } }));
    render(<AtRiskOrdersPage />);
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toBe("At-risk orders are not available right now.");
    expect(screen.queryByText("Show all reasons")).toBeNull();
  });
});
