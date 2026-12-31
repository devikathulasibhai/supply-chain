// Feature 3.3: the Inventory page, its cards, filters, list and a product's details.
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import App from "../src/App.tsx";
import {
  NO_QUERY,
  fetchInventory,
  formatDaysLeft,
  inventoryQuery,
  parseInventoryQuery,
  type Explanation,
  type InventoryList,
  type PositionDetail,
  type PositionRow,
  type StatusCount,
} from "../src/features/inventory/api.ts";
import InventoryPage from "../src/pages/InventoryPage.tsx";

const SA = "a".repeat(32);
const P1 = "1".repeat(32);
const P2 = "2".repeat(32);

beforeEach(() => {
  window.history.replaceState(null, "", "/inventory");
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.useRealTimers();
  window.history.replaceState(null, "", "/");
});

// --- fixtures ---------------------------------------------------------------------------

function row(over: Partial<PositionRow> = {}): PositionRow {
  return {
    store_id: SA,
    product_id: P1,
    category: { key: "toys", name: "toys" },
    location: "SP",
    available: 12,
    expected_28: 84,
    daily_demand: 3,
    days_left: 4,
    status: "low_stock",
    status_label: "Low stock",
    action: "order_now",
    action_label: "Order now",
    quantity: 105,
    order_by: "2026-06-30",
    missing: [],
    summary: "12 units left, about 4 days of stock. Supplier takes 9 days. Order 105 units now.",
    ...over,
  };
}

const OVER = row({
  product_id: P2,
  available: 5,
  expected_28: 0,
  daily_demand: 0,
  days_left: null,
  status: "overstocked",
  status_label: "Overstocked",
  action: "reduce_or_pause",
  action_label: "Reduce or pause ordering",
  quantity: 0,
  order_by: null,
  summary: "5 units in stock and no expected demand. Reduce or pause ordering.",
});

const LABELS: Array<[StatusCount["status"], string]> = [
  ["out_of_stock", "Out of stock"],
  ["low_stock", "Low stock"],
  ["future_risk", "Future risk"],
  ["not_enough_data", "Not enough data"],
  ["overstocked", "Overstocked"],
  ["healthy", "Healthy"],
];

function list(positions: PositionRow[] = [row(), OVER], over: Partial<InventoryList> = {}): InventoryList {
  const counts = LABELS.map(([status, label]) => ({
    status,
    label,
    count: positions.filter((p) => p.status === status).length,
  }));
  return {
    data_date: "2026-06-30",
    stock_date: "2026-06-30",
    simulated_note: "Simulated data.",
    coverage: { products: 2, locations: 1, positions: 2 },
    counts,
    matching: positions.length,
    page: 1,
    page_size: 25,
    pages: 1,
    filters: { statuses: counts, categories: [{ key: "toys", name: "toys" }], locations: ["SP"] },
    limits: { cover_days: 30, lookahead_days: 30, overstock_days: 90, safety_factor: 1.65, order_soon_days: 7 },
    positions,
    ...over,
  };
}

function detail(): PositionDetail {
  return {
    ...row(),
    stock_date: "2026-06-30",
    simulated_note: "Simulated data.",
    on_hand: 12,
    reserved: null,
    units_sold_28: 84,
    lead_time: 9,
    lead_demand: 27,
    cover_demand: 117,
    safety_stock: 0,
    reorder_point: 27,
    incoming: [],
    incoming_units: 0,
    runs_out_on: "2026-07-04",
    inputs: [
      { name: "Stock on hand", value: "12 units", source: "Simulated" },
      { name: "Reserved stock", value: "Not recorded", source: "Recorded" },
      { name: "Units sold, last 28 days", value: "84 units", source: "Recorded" },
    ],
    quantity_parts: [
      { label: "Expected demand for 39 days (9 days lead time + 30 days)", units: 117 },
      { label: "Safety stock", units: 0 },
      { label: "Available stock", units: -12 },
      { label: "Stock on the way", units: 0 },
    ],
    quantity_before_rounding: 105,
    why_no_order: null,
    limits: list().limits,
  };
}

function explanation(over: Partial<Explanation> = {}): Explanation {
  return {
    status: "ready",
    explanation: "12 units left, about 4.0 days of stock. Supplier takes 9 days. Order now: 105 units.",
    ai_generated: true,
    action: "order_now",
    action_label: "Order now",
    quantity: 105,
    order_by: "2026-06-30",
    simulated_note: "Simulated data.",
    suggestion_only: "Suggestion only. Nothing is ordered and no stock is changed.",
    ...over,
  };
}

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

type Handler = (url: string, init?: RequestInit) => Response | Promise<Response>;

/** Answers by address: the list, the details and the explanation. */
function stub(handlers: { list?: Handler; detail?: Handler; explain?: Handler }) {
  const mock = vi.fn<typeof fetch>((input, init) => {
    const url = String(input);
    if (url.endsWith("/explanation")) return Promise.resolve((handlers.explain ?? (() => json(200, explanation())))(url, init));
    if (/positions\/[0-9a-f]{32}\/[0-9a-f]{32}$/.test(url))
      return Promise.resolve((handlers.detail ?? (() => json(200, detail())))(url, init));
    return Promise.resolve((handlers.list ?? (() => json(200, list())))(url, init));
  });
  vi.stubGlobal("fetch", mock);
  return mock;
}

function calls(mock: ReturnType<typeof stub>): string[] {
  return mock.mock.calls.map(([input]) => String(input));
}

// --- the API module ---------------------------------------------------------------------

describe("api", () => {
  test("the query string holds only what is set", () => {
    expect(inventoryQuery(NO_QUERY)).toBe("");
    expect(inventoryQuery({ status: "low_stock", category: "toys", location: "SP", q: " ab ", page: 2 })).toBe(
      "?status=low_stock&category=toys&location=SP&q=ab&page=2",
    );
    expect(parseInventoryQuery("?status=nonsense&page=-3")).toEqual(NO_QUERY);
  });

  test("an unknown filter value is its own error kind", async () => {
    stub({ list: () => json(422, { detail: { code: "INVALID_FILTER", message: "x" } }) });
    await expect(fetchInventory(NO_QUERY)).rejects.toMatchObject({ kind: "invalid-filter" });
  });

  test("days left read N/A with no demand", () => {
    expect(formatDaysLeft({ days_left: null, daily_demand: 0 })).toBe("N/A");
    expect(formatDaysLeft({ days_left: 4, daily_demand: 3 })).toBe("4.0 days");
    expect(formatDaysLeft({ days_left: null, daily_demand: null })).toBe("—");
  });
});

// --- the page ---------------------------------------------------------------------------

describe("Inventory page", () => {
  test("shows the simulated note, one card per status and the list, without asking the AI", async () => {
    const mock = stub({});
    render(<InventoryPage />);
    const table = await screen.findByRole("table");
    expect(screen.getByRole("note").textContent).toContain("Simulated data.");
    expect(screen.getByRole("note").textContent).toContain("30 June 2026");
    const cards = within(screen.getByRole("list", { name: "Positions by status" })).getAllByRole("button");
    expect(cards.map((c) => c.textContent)).toEqual([
      "0Out of stock",
      "1Low stock",
      "0Future risk",
      "0Not enough data",
      "1Overstocked",
      "0Healthy",
    ]);
    const rows = within(table).getAllByRole("row").slice(1);
    expect(within(rows[0]).getByText("Low stock").className).toContain("stock-status--low_stock");
    expect(rows[0].textContent).toContain("Order now");
    expect(rows[0].textContent).toContain("105");
    expect(rows[1].textContent).toContain("N/A");
    expect(rows[1].textContent).toContain("Reduce or pause ordering");
    expect(calls(mock).some((url) => url.endsWith("/explanation"))).toBe(false);
  });

  test("selecting a card filters the list by its status, and selecting it again shows all", async () => {
    const mock = stub({});
    render(<InventoryPage />);
    await screen.findByRole("table");
    const low = screen.getByRole("button", { name: /Low stock/ });
    fireEvent.click(low);
    await waitFor(() => expect(calls(mock).at(-1)).toBe("/api/inventory/positions?status=low_stock"));
    expect(window.location.search).toBe("?status=low_stock");
    await waitFor(() => expect(screen.getByRole("button", { name: /Low stock/ }).getAttribute("aria-pressed")).toBe("true"));
    fireEvent.click(screen.getByRole("button", { name: /Low stock/ }));
    await waitFor(() => expect(calls(mock).at(-1)).toBe("/api/inventory/positions"));
  });

  test("category, location and search filters, and pages", async () => {
    const mock = stub({ list: () => json(200, list([row(), OVER], { pages: 2 })) });
    render(<InventoryPage />);
    await screen.findByRole("table");
    fireEvent.change(screen.getByLabelText("Category"), { target: { value: "toys" } });
    await waitFor(() => expect(calls(mock).at(-1)).toBe("/api/inventory/positions?category=toys"));
    fireEvent.change(screen.getByLabelText("Location (seller's state)"), { target: { value: "SP" } });
    await waitFor(() => expect(calls(mock).at(-1)).toBe("/api/inventory/positions?category=toys&location=SP"));
    fireEvent.change(screen.getByLabelText("Search"), { target: { value: "1111" } });
    await waitFor(() => expect(calls(mock).at(-1)).toBe("/api/inventory/positions?category=toys&location=SP&q=1111"));
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    await waitFor(() => expect(calls(mock).at(-1)).toContain("page=2"));
  });

  test("no match", async () => {
    stub({ list: () => json(200, list([])) });
    render(<InventoryPage />);
    expect(await screen.findByText("No products match.")).toBeTruthy();
  });

  test("unreadable data shows the message and no figure", async () => {
    stub({ list: () => json(503, { detail: { code: "INVENTORY_UNAVAILABLE", message: "x" } }) });
    render(<InventoryPage />);
    expect((await screen.findByRole("alert")).textContent).toBe("Inventory is not available right now.");
    expect(screen.queryByRole("table")).toBeNull();
  });

  test("an unknown filter value in the address", async () => {
    window.history.replaceState(null, "", "/inventory?category=garden");
    stub({ list: () => json(422, { detail: { code: "INVALID_FILTER", message: "x" } }) });
    render(<InventoryPage />);
    expect((await screen.findByRole("alert")).textContent).toBe("That filter value is not recognised.");
  });
});

// --- a product's details ----------------------------------------------------------------

describe("product details", () => {
  async function open() {
    render(<InventoryPage />);
    await screen.findByRole("table");
    fireEvent.click(screen.getByRole("button", { name: `Open product ${P1} at seller ${SA}` }));
    return screen.findByRole("dialog");
  }

  test("show the inputs, the quantity as a sum and the AI-generated explanation", async () => {
    const mock = stub({});
    const dialog = await open();
    expect(await within(dialog).findByText("AI-generated")).toBeTruthy();
    expect(dialog.textContent).toContain("Order now: 105 units.");
    expect(dialog.textContent).toContain("Suggestion only. Nothing is ordered and no stock is changed.");
    expect(dialog.textContent).toContain("Simulated data.");
    const sum = await within(dialog).findByRole("table");
    expect(within(sum).getAllByRole("row").map((r) => r.textContent)).toEqual([
      "Expected demand for 39 days (9 days lead time + 30 days)117.0",
      "Safety stock+ 0.0",
      "Available stock− 12.0",
      "Stock on the way+ 0.0",
      "Total105.0",
      "Suggested quantity (rounded up, at least 0)105 units",
    ]);
    expect(within(dialog).getAllByText("Simulated").length).toBeGreaterThan(0);
    expect(within(dialog).getAllByText("Recorded").length).toBeGreaterThan(0);
    expect(dialog.textContent).toContain("Reserved stock");
    expect(calls(mock).filter((url) => url.endsWith("/explanation"))).toHaveLength(1);
  });

  test("an unavailable explanation keeps every number with a clear message", async () => {
    stub({ explain: () => json(200, explanation({ status: "unavailable", explanation: null, ai_generated: false })) });
    const dialog = await open();
    expect(await within(dialog).findByText("The inventory explanation is not available right now.")).toBeTruthy();
    expect(within(dialog).queryByText("AI-generated")).toBeNull();
    expect(dialog.textContent).toContain("Order now");
    expect(dialog.textContent).toContain("105 units");
    expect(await within(dialog).findByRole("table")).toBeTruthy();
  });

  test("a failed explanation request keeps the numbers too", async () => {
    stub({ explain: () => json(500, {}) });
    const dialog = await open();
    expect(await within(dialog).findByText("The inventory explanation is not available right now.")).toBeTruthy();
    expect(await within(dialog).findByRole("table")).toBeTruthy();
  });

  test("Escape and Close close the details", async () => {
    stub({});
    await open();
    act(() => {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape" }));
    });
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: `Open product ${P1} at seller ${SA}` }));
    fireEvent.click(within(await screen.findByRole("dialog")).getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

describe("app", () => {
  test("/inventory renders the page and the menu links to it", async () => {
    stub({});
    render(<App />);
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Inventory");
    const menu = within(screen.getByRole("navigation", { name: "Main" }));
    expect(menu.getByRole("link", { name: "Inventory" }).getAttribute("aria-current")).toBe("page");
    await screen.findByRole("table");
  });
});
