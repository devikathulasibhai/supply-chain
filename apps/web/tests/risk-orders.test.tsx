// OV-04 (#55): at-risk orders (spec tasks/work/OV-04/OV-04/spec.md §6, plan §9).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import App from "../src/App.tsx";
import {
  AtRiskOrdersError,
  NO_FILTERS,
  RULE_NAMES,
  estimateLabel,
  fetchAtRiskOrders,
  formatDaysLeft,
  formatLongDate,
  formatOtherSellers,
  parseRiskQuery,
  riskQuery,
  shortSellerId,
  type AtRiskOrder,
  type AtRiskOrders,
  type RuleCode,
  type RuleResult,
} from "../src/features/risks/api.ts";
import AtRiskOrdersPage from "../src/pages/AtRiskOrdersPage.tsx";

const SELLER_A = "3442f8959a84dea7ee197c632cb2df15";
const SELLER_B = "d1b65fc7debc3361ea86b5f14c68d2e2";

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

function rules(matched: RuleCode[], unavailable: Partial<Record<RuleCode, string>> = {}): RuleResult[] {
  return RULE_CODES.map((rule) => {
    if (matched.includes(rule)) return { rule, status: "matched", missing: null };
    if (rule in unavailable) return { rule, status: "not_available", missing: unavailable[rule] ?? "" };
    return { rule, status: "not_matched", missing: null };
  });
}

function order(overrides: Partial<AtRiskOrder> = {}): AtRiskOrder {
  return {
    order_id: "order-1",
    level: "High",
    score: 5,
    promised_date: "2018-07-02",
    days_left: 2,
    seller: { seller_id: SELLER_A, state: "SP" },
    other_sellers: 0,
    customer_state: "BA",
    categories: ["housewares"],
    rules: rules(["RK2", "RK4"]),
    ...overrides,
  };
}

function page(overrides: Partial<AtRiskOrders> = {}): AtRiskOrders {
  const orders = overrides.orders ?? [order()];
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
      levels: [
        { value: "High", orders: 75 },
        { value: "Medium", orders: 543 },
        { value: "Low", orders: 54 },
      ],
      risks: RULE_CODES.map((rule) => ({ value: rule, name: RULE_NAMES[rule], severity: "High", orders: 1 })),
      categories: [{ value: "housewares", orders: 40 }],
      sellers: [{ value: SELLER_A, orders: 12 }],
      seller_states: [{ value: "SP", orders: 400 }],
      customer_states: [
        { value: "BA", orders: 30 },
        { value: "RJ", orders: 80 },
      ],
    },
    ...overrides,
  };
}

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

/** Each Response resolves one call; anything else (an Error or a DOMException) rejects it. */
function stubFetch(...responses: Array<Response | Error | DOMException>) {
  const mock = vi.fn<typeof fetch>();
  for (const response of responses) {
    if (response instanceof Response) mock.mockResolvedValueOnce(response);
    else mock.mockRejectedValueOnce(response);
  }
  vi.stubGlobal("fetch", mock);
  return mock;
}

async function errorKind(promise: Promise<unknown>): Promise<string> {
  try {
    await promise;
  } catch (error) {
    if (error instanceof AtRiskOrdersError) return error.kind;
    throw error;
  }
  throw new Error("expected the request to fail");
}

function requestedUrl(mock: ReturnType<typeof stubFetch>, call = 0): string {
  return String(mock.mock.calls[call]?.[0]);
}

// --- T8: api.ts -------------------------------------------------------------------------

describe("api", () => {
  test("riskQuery sends only the set filters, and page only after the first", () => {
    expect(riskQuery(NO_FILTERS, 1)).toBe("");
    expect(riskQuery({ ...NO_FILTERS, level: "High", customer_state: "BA" }, 1)).toBe(
      "?level=High&customer_state=BA",
    );
    expect(riskQuery({ ...NO_FILTERS, category: "bed bath & table" }, 3)).toBe(
      "?category=bed+bath+%26+table&page=3",
    );
  });

  test("parseRiskQuery reads the filters and page, and ignores anything else", () => {
    expect(parseRiskQuery("?risk=RK2&seller_state=SP&page=2&other=x")).toEqual({
      filters: { ...NO_FILTERS, risk: "RK2", seller_state: "SP" },
      page: 2,
    });
    expect(parseRiskQuery("").page).toBe(1);
    expect(parseRiskQuery("?page=0").page).toBe(1);
    expect(parseRiskQuery("?page=abc").page).toBe(1);
  });

  test("parseRiskQuery drops a level or risk the API does not list (review finding, spec §8)", () => {
    expect(parseRiskQuery("?level=high&risk=RK10&customer_state=BA").filters).toEqual({
      ...NO_FILTERS,
      customer_state: "BA",
    });
    expect(parseRiskQuery("?risk=toString&level=constructor").filters).toEqual(NO_FILTERS);
    expect(parseRiskQuery("?level=Low&risk=RK9").filters).toEqual({ ...NO_FILTERS, level: "Low", risk: "RK9" });
  });

  test("fetchAtRiskOrders calls the relative URL with the query and returns the body", async () => {
    const body = page();
    const mock = stubFetch(jsonResponse(200, body));
    await expect(fetchAtRiskOrders({ ...NO_FILTERS, risk: "RK2" }, 2)).resolves.toEqual(body);
    expect(requestedUrl(mock)).toBe("/api/risks/orders?risk=RK2&page=2");
  });

  test("fetchAtRiskOrders passes the abort signal and rethrows an abort", async () => {
    const abort = new DOMException("aborted", "AbortError");
    const mock = stubFetch(abort);
    const controller = new AbortController();
    await expect(fetchAtRiskOrders(NO_FILTERS, 1, controller.signal)).rejects.toBe(abort);
    expect(mock.mock.calls[0]?.[1]?.signal).toBe(controller.signal);
  });

  test("every failure is 'unavailable': 503, 422, 500, network failure, bad JSON, wrong shape", async () => {
    const failures: Array<Response | Error> = [
      jsonResponse(503, { detail: { code: "RISK_DATA_UNAVAILABLE", message: "x" } }),
      jsonResponse(422, { detail: [] }),
      jsonResponse(500, {}),
      new TypeError("Failed to fetch"),
      new Response("not json", { status: 200 }),
      jsonResponse(200, { orders: "nope" }),
      jsonResponse(200, null),
    ];
    for (const failure of failures) {
      stubFetch(failure);
      expect(await errorKind(fetchAtRiskOrders())).toBe("unavailable");
    }
  });

  test("display formats", () => {
    expect(formatLongDate("2018-07-02")).toBe("2 July 2018");
    expect(formatDaysLeft(0)).toBe("0 days");
    expect(formatDaysLeft(1)).toBe("1 day");
    expect(formatDaysLeft(2)).toBe("2 days");
    expect(formatOtherSellers(0)).toBe("");
    expect(formatOtherSellers(1)).toBe("+1 more seller");
    expect(formatOtherSellers(2)).toBe("+2 more sellers");
    expect(shortSellerId(SELLER_A)).toBe("3442f895");
    expect(estimateLabel("2018-06-30")).toBe("Estimate · as of 30 June 2018");
  });
});

// --- T9: page ---------------------------------------------------------------------------

function rows(): HTMLElement[] {
  const [, ...body] = within(screen.getByRole("table")).getAllByRole("row");
  return body;
}

describe("page", () => {
  test("shows the loading message, then the list", async () => {
    stubFetch(jsonResponse(200, page()));
    render(<AtRiskOrdersPage />);
    expect(screen.getByText("Loading at-risk orders…")).toBeTruthy();
    await screen.findByRole("table");
    expect(screen.queryByText("Loading at-risk orders…")).toBeNull();
  });

  test("AC-31: a row shows level, score, promised date, days left, seller and destination", async () => {
    stubFetch(jsonResponse(200, page()));
    render(<AtRiskOrdersPage />);
    await screen.findByRole("table");
    const headers = within(screen.getByRole("table"))
      .getAllByRole("columnheader")
      .map((cell) => cell.textContent);
    expect(headers).toEqual([
      "Level",
      "Order",
      "Score",
      "Promised",
      "Days left",
      "Seller",
      "Destination",
      "Risks",
      "Not available",
    ]);
    const cells = within(rows()[0]!).getAllByRole("cell");
    expect(cells[0]!.textContent).toBe("High");
    // The order: its short ID, the full ID on hover and for screen readers, and its categories.
    const orderId = page().orders[0]!.order_id;
    expect(cells[1]!.querySelector("[title]")?.getAttribute("title")).toBe(orderId);
    expect(cells[1]!.textContent).toContain(orderId);
    expect(cells[2]!.textContent).toBe("5");
    expect(cells[3]!.textContent).toBe("2 July 2018");
    expect(cells[4]!.textContent).toBe("2 days");
    const short = within(cells[5]!).getByText("3442f895");
    expect(short.getAttribute("title")).toBe(SELLER_A);
    expect(cells[5]!.textContent).toContain(SELLER_A); // the accessible name carries the full ID
    expect(cells[5]!.textContent).toContain("(SP)");
    expect(cells[6]!.textContent).toBe("BA");
    expect(within(cells[7]!).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
      RULE_NAMES.RK2,
      RULE_NAMES.RK4,
    ]);
  });

  test("AC-33: rows render in the order received", async () => {
    const orders = [
      order({ order_id: "a", level: "High", score: 3 }),
      order({ order_id: "b", level: "Medium", score: 4 }),
      order({ order_id: "c", level: "Low", score: 1 }),
    ];
    stubFetch(jsonResponse(200, page({ orders })));
    render(<AtRiskOrdersPage />);
    await screen.findByRole("table");
    expect(rows().map((row) => within(row).getAllByRole("cell")[0]!.textContent)).toEqual(["High", "Medium", "Low"]);
  });

  test("AC-36: a not_available rule reads 'Not available: <missing>'", async () => {
    const orders = [order({ rules: rules(["RK2"], { RK6: "fewer than 10 past orders for this seller" }) })];
    stubFetch(jsonResponse(200, page({ orders })));
    render(<AtRiskOrdersPage />);
    await screen.findByRole("table");
    const cell = within(rows()[0]!).getAllByRole("cell")[8]!;
    const items = within(cell).getAllByRole("listitem");
    expect(items).toHaveLength(1);
    expect(items[0]!.textContent).toContain("Not available: fewer than 10 past orders for this seller");
    expect(items[0]!.textContent).toContain(RULE_NAMES.RK6);
  });

  test("AC-37: eligible_orders 0 shows 'No open orders are still within their promised date.' and no table", async () => {
    stubFetch(jsonResponse(200, page({ eligible_orders: 0, at_risk_orders: 0, orders: [], pages: 0 })));
    render(<AtRiskOrdersPage />);
    expect(await screen.findByText("No open orders are still within their promised date.")).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.queryByRole("group", { name: "Filters" })).toBeNull();
  });

  test("AC-38: filters update the URL and request; no match shows the message and Clear filters restores the list", async () => {
    const mock = stubFetch(
      jsonResponse(200, page()),
      jsonResponse(200, page({ orders: [order({ order_id: "rj" })] })),
      jsonResponse(200, page({ orders: [], matching_orders: 0, pages: 0 })),
      jsonResponse(200, page()),
    );
    render(<AtRiskOrdersPage />);
    await screen.findByRole("table");

    const labels = within(screen.getByRole("group", { name: "Filters" }))
      .getAllByRole("combobox")
      .map((select) => select.getAttribute("id"))
      .map((id) => document.querySelector(`label[for="${id}"]`)?.textContent);
    expect(labels).toEqual(["Level", "Risk", "Category", "Seller", "Seller state", "Customer state"]);

    const level = screen.getByLabelText("Level") as HTMLSelectElement;
    expect(level.value).toBe("");
    expect(within(level).getAllByRole("option").map((option) => option.textContent)).toEqual([
      "All",
      "High (75)",
      "Medium (543)",
      "Low (54)",
    ]);

    fireEvent.change(screen.getByLabelText("Customer state"), { target: { value: "RJ" } });
    await waitFor(() => expect(mock).toHaveBeenCalledTimes(2));
    expect(requestedUrl(mock, 1)).toBe("/api/risks/orders?customer_state=RJ");
    expect(window.location.search).toBe("?customer_state=RJ");

    fireEvent.change(screen.getByLabelText("Level"), { target: { value: "Low" } });
    await waitFor(() => expect(mock).toHaveBeenCalledTimes(3));
    expect(requestedUrl(mock, 2)).toBe("/api/risks/orders?level=Low&customer_state=RJ");
    expect(await screen.findByText("No at-risk orders match these filters.")).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();

    fireEvent.click(screen.getByRole("button", { name: "Clear filters" }));
    await waitFor(() => expect(mock).toHaveBeenCalledTimes(4));
    expect(requestedUrl(mock, 3)).toBe("/api/risks/orders");
    await screen.findByRole("table");
    expect(window.location.search).toBe("");
    expect((screen.getByLabelText("Level") as HTMLSelectElement).value).toBe("");
  });

  test("the URL is read on load, so a link such as ?risk=RK2 opens the filtered list", async () => {
    window.history.replaceState(null, "", "/risks/orders?risk=RK2&page=2");
    const mock = stubFetch(jsonResponse(200, page({ page: 2, pages: 3 })));
    render(<AtRiskOrdersPage />);
    await screen.findByRole("table");
    expect(requestedUrl(mock)).toBe("/api/risks/orders?risk=RK2&page=2");
    expect((screen.getByLabelText("Risk") as HTMLSelectElement).value).toBe("RK2");
  });

  test("paging: 'Page n of m' with Previous and Next", async () => {
    const mock = stubFetch(jsonResponse(200, page({ pages: 2 })), jsonResponse(200, page({ page: 2, pages: 2 })));
    render(<AtRiskOrdersPage />);
    await screen.findByText("Page 1 of 2");
    expect((screen.getByRole("button", { name: "Previous" }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    await screen.findByText("Page 2 of 2");
    expect(requestedUrl(mock, 1)).toBe("/api/risks/orders?page=2");
    expect(window.location.search).toBe("?page=2");
    expect((screen.getByRole("button", { name: "Next" }) as HTMLButtonElement).disabled).toBe(true);
  });

  test("a link with an unlisted level opens the list instead of an error (review finding)", async () => {
    window.history.replaceState(null, "", "/risks/orders?level=high");
    const mock = stubFetch(jsonResponse(200, page()));
    render(<AtRiskOrdersPage />);
    await screen.findByRole("table");
    expect(requestedUrl(mock)).toBe("/api/risks/orders");
    expect(window.location.search).toBe("");
  });

  test("a page past the last shows the last page (review finding)", async () => {
    window.history.replaceState(null, "", "/risks/orders?page=5");
    const mock = stubFetch(
      jsonResponse(200, page({ page: 5, pages: 2, orders: [], matching_orders: 60 })),
      jsonResponse(200, page({ page: 2, pages: 2 })),
    );
    render(<AtRiskOrdersPage />);
    await screen.findByText("Page 2 of 2");
    expect(requestedUrl(mock, 1)).toBe("/api/risks/orders?page=2");
    expect(window.location.search).toBe("?page=2");
    expect(rows()).toHaveLength(1);
  });

  test("AC-40: 503, other errors, network failure and a bad body show only the unavailable message", async () => {
    const failures: Array<Response | Error> = [
      jsonResponse(503, { detail: { code: "RISK_DATA_UNAVAILABLE", message: "x" } }),
      jsonResponse(500, {}),
      new TypeError("Failed to fetch"),
      jsonResponse(200, { unexpected: true }),
    ];
    for (const failure of failures) {
      stubFetch(failure);
      render(<AtRiskOrdersPage />);
      const alert = await screen.findByRole("alert");
      expect(alert.textContent).toBe("At-risk orders are not available right now.");
      expect(screen.queryByRole("table")).toBeNull();
      expect(screen.queryByText(/Estimate/)).toBeNull();
      cleanup();
    }
  });

  test("AC-42: the page shows neither the Estimate label nor the cancellation note", async () => {
    stubFetch(jsonResponse(200, page()));
    render(<AtRiskOrdersPage />);
    await screen.findByRole("table");
    expect(screen.queryByText(/^Estimate · as of/)).toBeNull();
    expect(screen.queryByText(/does not record when an order was cancelled/)).toBeNull();
  });

  test("AC-44: seller shows '+1 more seller'", async () => {
    const orders = [
      order({ order_id: "one", other_sellers: 1 }),
      order({ order_id: "two", other_sellers: 2, seller: { seller_id: SELLER_B, state: null } }),
    ];
    stubFetch(jsonResponse(200, page({ orders })));
    render(<AtRiskOrdersPage />);
    await screen.findByRole("table");
    const sellers = rows().map((row) => within(row).getAllByRole("cell")[5]!.textContent);
    expect(sellers[0]).toContain("+1 more seller");
    expect(sellers[0]).not.toContain("sellers");
    expect(sellers[1]).toContain("+2 more sellers");
  });

  test("stale: a newer filter aborts the older request and a late answer is ignored", async () => {
    const pending: Array<{ resolve: (response: Response) => void; signal: AbortSignal | undefined }> = [];
    const mock = vi.fn<typeof fetch>((_input, init) => {
      if (mock.mock.calls.length === 1) return Promise.resolve(jsonResponse(200, page()));
      return new Promise<Response>((resolve) => pending.push({ resolve, signal: init?.signal ?? undefined }));
    });
    vi.stubGlobal("fetch", mock);
    render(<AtRiskOrdersPage />);
    await screen.findByRole("table");

    fireEvent.change(screen.getByLabelText("Customer state"), { target: { value: "BA" } });
    await waitFor(() => expect(pending).toHaveLength(1));
    fireEvent.change(screen.getByLabelText("Customer state"), { target: { value: "RJ" } });
    await waitFor(() => expect(pending).toHaveLength(2));
    expect(pending[0]!.signal?.aborted).toBe(true);

    await act(async () => {
      pending[1]!.resolve(jsonResponse(200, page({ orders: [order({ customer_state: "RJ" })] })));
    });
    await waitFor(() => expect(within(rows()[0]!).getAllByRole("cell")[6]!.textContent).toBe("RJ"));

    await act(async () => {
      pending[0]!.resolve(jsonResponse(200, page({ orders: [order({ customer_state: "BA" })] })));
    });
    expect(within(rows()[0]!).getAllByRole("cell")[6]!.textContent).toBe("RJ");
  });
});

// --- T9: app shell (AC-43) --------------------------------------------------------------

describe("app", () => {
  test("AC-43: '/' still renders the overview; the menu adds 'At-risk orders' and keeps the others", () => {
    window.history.replaceState(null, "", "/");
    vi.stubGlobal("fetch", vi.fn<typeof fetch>(() => new Promise<Response>(() => {})));
    render(<App />);
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Dashboard");
    const menu = within(screen.getByRole("navigation", { name: "Main" }));
    expect(menu.getAllByRole("listitem").map((item) => item.textContent)).toEqual([
      "Dashboard",
      "At-risk orders",
      "Orders",
      "Products",
      "Sellers",
      "Inventory",
    ]);
    expect(menu.getByRole("link", { name: "At-risk orders" }).getAttribute("href")).toBe("/risks/orders");
    expect(menu.getByRole("link", { name: "Dashboard" }).getAttribute("aria-current")).toBe("page");
  });

  test("/risks/orders renders the at-risk page and marks its menu item current", async () => {
    stubFetch(jsonResponse(200, page()));
    render(<App />);
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("At-risk orders");
    const menu = within(screen.getByRole("navigation", { name: "Main" }));
    expect(menu.getByRole("link", { name: "At-risk orders" }).getAttribute("aria-current")).toBe("page");
    expect(menu.getByRole("link", { name: "Dashboard" }).getAttribute("aria-current")).toBeNull();
    await screen.findByRole("table");
  });
});
