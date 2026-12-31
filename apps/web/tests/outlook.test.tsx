import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import {
  NO_FILTERS,
  OutlookError,
  explainExpectedDemand,
  fetchCategoryForecast,
  filterQuery,
  formatShare,
  type CategoryExpected,
  type CategoryForecast,
  type DemandAgentResult,
} from "../src/features/outlook/api.ts";
import ExpectedDemand, { MESSAGES } from "../src/features/outlook/ExpectedDemand.tsx";
import OverviewPage from "../src/pages/OverviewPage.tsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// --- fixtures ---------------------------------------------------------------------------

function row(key: string, name: string, units: number, expected: number, percent: number, low = false): CategoryExpected {
  return {
    key,
    name,
    units_ordered: units,
    expected,
    percent,
    confidence: low ? "low" : "normal",
    history_units: low ? 12 : units * 2,
  };
}

/** Three categories, highest expected first: 600 + 300 + 100 = 1,000 expected, 50 + 30 + 20 = 100 %. */
const ROWS = [
  row("beleza_saude", "health_beauty", 580, 600, 60.0),
  row("moveis_decoracao", "furniture_decor", 310, 300, 30.0),
  row("uncategorised", "Uncategorised", 8, 100, 10.0, true),
];

function forecast(overrides: Partial<CategoryForecast> = {}): CategoryForecast {
  const categories = overrides.categories ?? ROWS;
  return {
    data_date: "2026-06-30",
    ordered_period: { start: "2026-06-03", end: "2026-06-30" },
    period: { start: "2026-07-01", end: "2026-07-28" },
    method: "recent_average",
    method_label: "Recent average",
    customer_state: null,
    category: null,
    units_ordered: categories.reduce((sum, r) => sum + r.units_ordered, 0),
    expected: categories.reduce((sum, r) => sum + r.expected, 0),
    low_confidence_units: 20,
    categories,
    customer_states: ["RJ", "SP"],
    category_options: [
      { key: "moveis_decoracao", name: "furniture_decor" },
      { key: "beleza_saude", name: "health_beauty" },
      { key: "uncategorised", name: "Uncategorised" },
    ],
    ...overrides,
  };
}

function agent(overrides: Partial<DemandAgentResult> = {}): DemandAgentResult {
  return {
    status: "ready",
    forecast: forecast(),
    explanation: "Expected demand is {forecast.expected} units.",
    explanation_text: "Expected demand is 1,000 units.",
    figures: [],
    checks: ["Every figure was looked up"],
    ...overrides,
  };
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

const UNAVAILABLE_BODY = {
  detail: { code: "EXPECTED_DEMAND_UNAVAILABLE", message: "Expected demand is not available right now" },
};

const CATEGORIES_URL = "/api/demand/outlook/categories";
const AGENT_URL = "/api/demand/outlook/agent";

interface Handlers {
  numbers?: (url: string) => Response | Promise<Response>;
  explain?: (url: string) => Response | Promise<Response>;
}

/** Routes the two section requests; anything else answers 404. */
function stubSection({ numbers = () => json(forecast()), explain = () => json(agent()) }: Handlers = {}) {
  const mock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
    const url = String(input);
    if (url.startsWith(CATEGORIES_URL)) return Promise.resolve(numbers(url));
    if (url.startsWith(AGENT_URL) && init?.method === "POST") return Promise.resolve(explain(url));
    return Promise.resolve(json({ detail: "Not Found" }, 404));
  });
  vi.stubGlobal("fetch", mock);
  return mock;
}

function urls(mock: ReturnType<typeof vi.fn>): string[] {
  return mock.mock.calls.map((call) => String(call[0]));
}

function region() {
  return screen.getByRole("region", { name: "Expected demand" });
}

function explanation() {
  return screen.getByRole("region", { name: MESSAGES.explanationHeading });
}

/** The value of a figure in the section's <dl>, by its label. */
function stat(label: string): string[] {
  const term = within(region()).getByText(label, { selector: "dt" });
  return [...term.parentElement!.querySelectorAll("dd")].map((dd) => dd.textContent ?? "");
}

async function ready() {
  await within(region()).findByRole("table");
}

// --- api.ts ------------------------------------------------------------------------------

describe("outlook api", () => {
  test("filterQuery sends only the filters that are set", () => {
    expect(filterQuery(NO_FILTERS)).toBe("");
    expect(filterQuery({ customer_state: "SP", category: "" })).toBe("?customer_state=SP");
    expect(filterQuery({ customer_state: "", category: "cama_mesa_banho" })).toBe("?category=cama_mesa_banho");
    expect(filterQuery({ customer_state: "RJ", category: "a b&c" })).toBe("?customer_state=RJ&category=a+b%26c");
  });

  test("fetchCategoryForecast calls the GET endpoint with the filters and returns the body", async () => {
    const mock = stubSection();
    const data = await fetchCategoryForecast({ customer_state: "SP", category: "" });
    expect(data.expected).toBe(1_000);
    expect(urls(mock)).toEqual([`${CATEGORIES_URL}?customer_state=SP`]);
    expect(mock.mock.calls[0][1]?.method).toBeUndefined();
  });

  test("explainExpectedDemand POSTs with the same filters", async () => {
    const mock = stubSection();
    const result = await explainExpectedDemand({ customer_state: "", category: "beleza_saude" });
    expect(result.status).toBe("ready");
    expect(urls(mock)).toEqual([`${AGENT_URL}?category=beleza_saude`]);
    expect(mock.mock.calls[0][1]?.method).toBe("POST");
  });

  test("an error status, a network error or an unreadable body rejects with OutlookError", async () => {
    stubSection({ numbers: () => json(UNAVAILABLE_BODY, 503), explain: () => json(UNAVAILABLE_BODY, 503) });
    await expect(fetchCategoryForecast(NO_FILTERS)).rejects.toBeInstanceOf(OutlookError);
    await expect(explainExpectedDemand(NO_FILTERS)).rejects.toBeInstanceOf(OutlookError);

    stubSection({ numbers: () => json({ data_date: "2026-06-30" }), explain: () => json({ status: "ready" }) });
    await expect(fetchCategoryForecast(NO_FILTERS)).rejects.toBeInstanceOf(OutlookError);
    await expect(explainExpectedDemand(NO_FILTERS)).rejects.toBeInstanceOf(OutlookError);

    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(new TypeError("offline"))));
    await expect(fetchCategoryForecast(NO_FILTERS)).rejects.toBeInstanceOf(OutlookError);
  });

  test("a 'ready' answer without its text is unreadable; the other statuses need none", async () => {
    stubSection({ explain: () => json(agent({ explanation_text: null })) });
    await expect(explainExpectedDemand(NO_FILTERS)).rejects.toBeInstanceOf(OutlookError);
    stubSection({ explain: () => json(agent({ status: "unavailable", explanation: null, explanation_text: null })) });
    expect((await explainExpectedDemand(NO_FILTERS)).status).toBe("unavailable");
  });

  test("an abort is rethrown as it is", async () => {
    const abort = new DOMException("aborted", "AbortError");
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(abort)));
    await expect(fetchCategoryForecast(NO_FILTERS)).rejects.toBe(abort);
  });

  test("formatShare keeps one decimal", () => {
    expect(formatShare(10.9)).toBe("10.9%");
    expect(formatShare(100)).toBe("100.0%");
    expect(formatShare(0.04)).toBe("0.0%");
  });
});

// --- the section -------------------------------------------------------------------------

describe("ExpectedDemand", () => {
  test("loading: a status message in the region", () => {
    stubSection({ numbers: () => new Promise(() => {}), explain: () => new Promise(() => {}) });
    render(<ExpectedDemand />);
    expect(region().getAttribute("aria-busy")).toBe("true");
    expect(within(region()).getByRole("status").textContent).toBe(MESSAGES.loading);
  });

  test("both requests are made at once, with no filters", async () => {
    const mock = stubSection();
    render(<ExpectedDemand />);
    await ready();
    expect(urls(mock).sort()).toEqual([AGENT_URL, CATEGORIES_URL]);
  });

  test("the totals at the top, each with its period", async () => {
    stubSection();
    render(<ExpectedDemand />);
    await ready();
    expect(stat("Units ordered")).toEqual(["898", "3–30 June 2026"]);
    expect(stat("Expected demand")).toEqual(["1,000", "1–28 July 2026"]);
  });

  test("the table: highest expected first, names, shares, confidence, and a total row", async () => {
    stubSection();
    render(<ExpectedDemand />);
    await ready();
    const table = within(region()).getByRole("table");
    const [head, ...body] = within(table).getAllByRole("row");
    expect(within(head).getAllByRole("columnheader").map((cell) => cell.textContent)).toEqual([
      "Category",
      "Units ordered",
      "Expected demand",
      "Share",
      "Confidence",
    ]);
    const cells = body.map((r) => within(r).getAllByRole("cell").map((cell) => cell.textContent));
    const names = body.map((r) => within(r).getByRole("rowheader").textContent);
    expect(names).toEqual(["health_beauty", "furniture_decor", "Uncategorised", "Total (3 categories)"]);
    expect(cells).toEqual([
      ["580", "600", "60.0%", "Normal"],
      ["310", "300", "30.0%", "Normal"],
      ["8", "100", "10.0%", "Low confidence"],
      ["898", "1,000", "100.0%"],
    ]);
    // The category names link to their own page.
    expect(within(table).getByRole("link", { name: "health_beauty" }).getAttribute("href")).toBe(
      "/demand/categories/beleza_saude",
    );
  });

  test("the rows add up to the totals and the shares to about 100%", async () => {
    stubSection();
    render(<ExpectedDemand />);
    await ready();
    const data = forecast();
    expect(data.categories.reduce((s, r) => s + r.expected, 0)).toBe(data.expected);
    expect(data.categories.reduce((s, r) => s + r.units_ordered, 0)).toBe(data.units_ordered);
    expect(Math.abs(data.categories.reduce((s, r) => s + r.percent, 0) - 100)).toBeLessThan(0.5);
  });

  test("the low-confidence rule, the method and the limit are stated", async () => {
    stubSection();
    render(<ExpectedDemand />);
    await ready();
    const text = region().textContent ?? "";
    expect(text).toContain("Low confidence: fewer than 20 units in the 56 days to 30 June 2026");
    expect(text).toContain("standard method (recent average");
    expect(text).toContain(MESSAGES.limit);
  });

  test("the numbers show before the explanation, which shows a loading message meanwhile", async () => {
    let finish: (response: Response) => void = () => {};
    stubSection({ explain: () => new Promise<Response>((resolve) => (finish = resolve)) });
    render(<ExpectedDemand />);
    await ready();
    expect(explanation().getAttribute("aria-busy")).toBe("true");
    expect(within(explanation()).getByRole("status").textContent).toBe(MESSAGES.explaining);
    finish(json(agent()));
    expect(await within(explanation()).findByText("Expected demand is 1,000 units.")).toBeTruthy();
    expect(explanation().getAttribute("aria-busy")).toBe("false");
  });

  test("the explanation is labelled AI-generated and shown as the server filled it in", async () => {
    stubSection();
    render(<ExpectedDemand />);
    expect(await within(region()).findByText("Expected demand is 1,000 units.")).toBeTruthy();
    expect(within(explanation()).getByText(MESSAGES.ai)).toBeTruthy();
    expect(region().textContent).not.toContain("{forecast.expected}");
  });

  test.each([
    ["unavailable", MESSAGES.explanationUnavailable],
    ["no_explanation", MESSAGES.no_explanation],
    ["too_few_sales", MESSAGES.too_few_sales],
  ] as const)("explanation %s: a clear message, and the numbers are still shown", async (status, message) => {
    stubSection({ explain: () => json(agent({ status, explanation: null, explanation_text: null })) });
    render(<ExpectedDemand />);
    await waitFor(() => expect(within(explanation()).getByRole("status").textContent).toBe(message));
    expect(stat("Expected demand")[0]).toBe("1,000");
    expect(within(region()).getByRole("table")).toBeTruthy();
  });

  test("a failed explanation request reads as unavailable; the numbers stay", async () => {
    stubSection({ explain: () => json({ detail: "boom" }, 500) });
    render(<ExpectedDemand />);
    await waitFor(() =>
      expect(within(explanation()).getByRole("status").textContent).toBe(MESSAGES.explanationUnavailable),
    );
    expect(stat("Units ordered")[0]).toBe("898");
  });

  test("the agent's numbers stand in when the GET fails", async () => {
    stubSection({ numbers: () => json(UNAVAILABLE_BODY, 503) });
    render(<ExpectedDemand />);
    await ready();
    expect(stat("Expected demand")[0]).toBe("1,000");
    expect(within(explanation()).getByText("Expected demand is 1,000 units.")).toBeTruthy();
  });

  test("error: both requests fail; a message and a retry that loads again", async () => {
    let up = false;
    const mock = stubSection({
      numbers: () => (up ? json(forecast()) : json(UNAVAILABLE_BODY, 503)),
      explain: () => (up ? json(agent()) : json(UNAVAILABLE_BODY, 503)),
    });
    render(<ExpectedDemand />);
    await waitFor(() => expect(within(region()).getByRole("status").textContent).toBe(MESSAGES.unavailable));
    expect(within(region()).queryByRole("table")).toBeNull();
    expect(region().textContent).not.toMatch(/\d/);
    up = true;
    fireEvent.click(within(region()).getByRole("button", { name: MESSAGES.retry }));
    await ready();
    expect(urls(mock)).toHaveLength(4);
  });

  test("empty: no units for these filters, with a way to clear them", async () => {
    const empty = forecast({ categories: [], units_ordered: 0, expected: 0 });
    stubSection({
      numbers: (url) => json(url.includes("customer_state=RJ") ? { ...empty, customer_state: "RJ" } : forecast()),
      explain: (url) =>
        json(
          url.includes("customer_state=RJ")
            ? agent({ status: "too_few_sales", forecast: empty, explanation: null, explanation_text: null })
            : agent(),
        ),
    });
    render(<ExpectedDemand />);
    await ready();
    fireEvent.change(within(region()).getByLabelText("Customer state"), { target: { value: "RJ" } });
    await waitFor(() => expect(within(region()).queryByRole("table")).toBeNull());
    expect(region().textContent).toContain("No units were ordered in the 56 days to 30 June 2026 for these filters.");
    expect(stat("Expected demand")[0]).toBe("0");
    const clears = within(region()).getAllByRole("button", { name: MESSAGES.clear });
    fireEvent.click(clears[clears.length - 1]);
    await ready();
    expect((within(region()).getByLabelText("Customer state") as HTMLSelectElement).value).toBe("");
  });

  test("the filters list the states and categories, and a change reloads both requests", async () => {
    const mock = stubSection();
    render(<ExpectedDemand />);
    await ready();
    const filters = within(region()).getByRole("group", { name: "Expected demand filters" });
    const state = within(filters).getByLabelText("Customer state") as HTMLSelectElement;
    const category = within(filters).getByLabelText("Category") as HTMLSelectElement;
    expect([...state.options].map((o) => o.textContent)).toEqual(["All", "RJ", "SP"]);
    expect([...category.options].map((o) => o.textContent)).toEqual([
      "All",
      "furniture_decor",
      "health_beauty",
      "Uncategorised",
    ]);
    expect(within(filters).queryByRole("button", { name: MESSAGES.clear })).toBeNull();

    fireEvent.change(state, { target: { value: "SP" } });
    await waitFor(() => expect(urls(mock)).toContain(`${CATEGORIES_URL}?customer_state=SP`));
    expect(urls(mock)).toContain(`${AGENT_URL}?customer_state=SP`);

    fireEvent.change(category, { target: { value: "beleza_saude" } });
    await waitFor(() =>
      expect(urls(mock)).toContain(`${CATEGORIES_URL}?customer_state=SP&category=beleza_saude`),
    );
    expect(urls(mock)).toContain(`${AGENT_URL}?customer_state=SP&category=beleza_saude`);

    fireEvent.click(within(filters).getByRole("button", { name: MESSAGES.clear }));
    await waitFor(() => expect(urls(mock).filter((u) => u === CATEGORIES_URL)).toHaveLength(2));
    expect(state.value).toBe("");
    expect(category.value).toBe("");
  });

  test("a filter change shows the new numbers, and an older answer never replaces them", async () => {
    let slow: (response: Response) => void = () => {};
    const filtered = forecast({ customer_state: "SP", categories: [row("beleza_saude", "health_beauty", 40, 50, 100)] });
    stubSection({
      numbers: (url) => (url === CATEGORIES_URL ? json(forecast()) : json(filtered)),
      explain: (url) =>
        url === AGENT_URL
          ? new Promise<Response>((resolve) => (slow = resolve))
          : json(agent({ forecast: filtered, explanation_text: "Expected demand is 50 units." })),
    });
    render(<ExpectedDemand />);
    await ready();
    fireEvent.change(within(region()).getByLabelText("Customer state"), { target: { value: "SP" } });
    await within(region()).findByText("Expected demand is 50 units.");
    expect(stat("Expected demand")[0]).toBe("50");
    slow(json(agent()));
    await new Promise((resolve) => setTimeout(resolve, 0));
    expect(within(region()).queryByText("Expected demand is 1,000 units.")).toBeNull();
    expect(stat("Expected demand")[0]).toBe("50");
  });

  test("leaving the page aborts both requests", async () => {
    const signals: AbortSignal[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn((_: RequestInfo | URL, init?: RequestInit) => {
        if (init?.signal) signals.push(init.signal);
        return new Promise(() => {});
      }),
    );
    const { unmount } = render(<ExpectedDemand />);
    expect(signals).toHaveLength(2);
    unmount();
    expect(signals.every((signal) => signal.aborted)).toBe(true);
  });
});

// --- the overview ------------------------------------------------------------------------

describe("OverviewPage with expected demand", () => {
  test("one demand section, after the at-risk card and last on the page; no 'Demand trends'", async () => {
    const mock = stubSection();
    const { container } = render(<OverviewPage />);
    await ready();
    const children = Array.from(container.children);
    const own = children.indexOf(region());
    const atRisk = children.indexOf(screen.getByRole("region", { name: "Orders at risk" }));
    expect(own).toBe(atRisk + 1);
    expect(own).toBe(children.length - 1);
    expect(screen.queryByRole("region", { name: "Demand trends" })).toBeNull();
    expect(screen.queryByText(/Units ordered, as of/)).toBeNull();
    expect(urls(mock).some((u) => u.startsWith("/api/demand/trend"))).toBe(false);
    expect(urls(mock).some((u) => u === "/api/demand/outlook")).toBe(false);
  });

  test("an unavailable section leaves the other overview sections in place", async () => {
    stubSection({ numbers: () => json(UNAVAILABLE_BODY, 503), explain: () => json(UNAVAILABLE_BODY, 503) });
    render(<OverviewPage />);
    await waitFor(() => expect(within(region()).getByRole("status").textContent).toBe(MESSAGES.unavailable));
    expect(screen.getByRole("region", { name: "Orders at risk" })).toBeTruthy();
  });
});
