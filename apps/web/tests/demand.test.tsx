import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import App from "../src/App.tsx";
import {
  categoryHref,
  DemandError,
  fetchCategoryDemand,
  fetchDemandTrend,
  formatChange,
  formatDayLine,
  formatPeriodLine,
  formatRange,
  type CategoryDemand,
  type CategoryTrend,
  type DailyUnits,
  type DemandTrend as DemandTrendData,
} from "../src/features/demand/api.ts";
import DailyUnitsChart from "../src/features/demand/DailyUnitsChart.tsx";
import DemandTrend from "../src/features/demand/DemandTrend.tsx";
import UnitsTable from "../src/features/demand/UnitsTable.tsx";
import CategoryDemandPage from "../src/pages/CategoryDemandPage.tsx";
import OverviewPage from "../src/pages/OverviewPage.tsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.pushState({}, "", "/");
});

// --- fixtures ---------------------------------------------------------------------------

/** 56 days from 6 May to 30 June 2018: 100 units a day before 3 June, 120 from then on. */
function days(
  start = "2018-05-06",
  count = 56,
  units: (index: number) => number = (index) => (index < 28 ? 100 : 120),
): DailyUnits[] {
  const first = Date.parse(`${start}T00:00:00Z`);
  return Array.from({ length: count }, (_, index) => ({
    date: new Date(first + index * 86_400_000).toISOString().slice(0, 10),
    units: units(index),
  }));
}

function category(key: string, previous: number, units: number, name = key): CategoryTrend {
  return {
    category: { key, name },
    units,
    previous_units: previous,
    change_units: units - previous,
    change_percent: previous === 0 ? null : ((units - previous) / previous) * 100,
    label: units > previous ? "increasing" : "decreasing",
  };
}

function trend(overrides: Partial<DemandTrendData> = {}): DemandTrendData {
  return {
    data_date: "2018-06-30",
    period: { start: "2018-06-03", end: "2018-06-30" },
    previous_period: { start: "2018-05-06", end: "2018-06-02" },
    chart: { start: "2018-05-06", end: "2018-06-30", days: 56 },
    chart_follows_range: false,
    chart_start_limited: false,
    total: 3_360,
    previous_total: 2_800,
    change_percent: 20,
    daily: days(),
    increasing: [category("beleza_saude", 623, 853, "health_beauty"), category("pc_gamer", 0, 25)],
    decreasing: [category("moveis_decoracao", 526, 379, "furniture_decor")],
    label_rule: { min_units: 20, min_change_percent: 15, max_chance: 0.05 },
    ...overrides,
  };
}

function categoryDemand(overrides: Partial<CategoryDemand> = {}): CategoryDemand {
  return {
    data_date: "2018-06-30",
    period: { start: "2018-06-03", end: "2018-06-30" },
    previous_period: { start: "2018-05-06", end: "2018-06-02" },
    chart: { start: "2018-05-06", end: "2018-06-30", days: 56 },
    category: { key: "beleza_saude", name: "health_beauty" },
    total: 853,
    previous_total: 623,
    change_percent: 36.92,
    daily: days("2018-05-06", 56, () => 0),
    ...overrides,
  };
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

function stubFetch(handler: (url: string) => Response | Promise<Response>) {
  const mock = vi.fn((input: RequestInfo | URL) => Promise.resolve(handler(String(input))));
  vi.stubGlobal("fetch", mock);
  return mock;
}

const UNAVAILABLE_BODY = {
  detail: { code: "DEMAND_DATA_UNAVAILABLE", message: "Demand trends are not available right now." },
};
const NOT_FOUND_BODY = { detail: { code: "CATEGORY_NOT_FOUND", message: "This category was not found." } };

/** The value of a figure in the section's <dl>, by its label. */
function stat(label: string): string | null {
  const term = screen.getByText(label, { selector: "dt" });
  return term.parentElement!.querySelector("dd")!.textContent;
}

// --- T7: api.ts ---------------------------------------------------------------------------

describe("demand api", () => {
  test("fetchDemandTrend asks for the default trend, or passes the period start as from", async () => {
    const mock = stubFetch(() => json(trend()));
    await fetchDemandTrend();
    await fetchDemandTrend("2018-01-01");
    expect(mock.mock.calls.map((call) => String(call[0]))).toEqual([
      "/api/demand/trend",
      "/api/demand/trend?from=2018-01-01",
    ]);
  });

  test("fetchCategoryDemand encodes the key", async () => {
    const mock = stubFetch(() => json(categoryDemand()));
    await fetchCategoryDemand("a b/c");
    expect(String(mock.mock.calls[0][0])).toBe("/api/demand/categories/a%20b%2Fc");
    expect(categoryHref("a b/c")).toBe("/demand/categories/a%20b%2Fc");
  });

  test.each([
    ["503 DEMAND_DATA_UNAVAILABLE", () => json(UNAVAILABLE_BODY, 503), "unavailable"],
    ["422 CATEGORY_NOT_FOUND", () => json(NOT_FOUND_BODY, 422), "not-found"],
    ["another 422", () => json({ detail: [{ msg: "bad date" }] }, 422), "unavailable"],
    ["a body that is not JSON", () => new Response("oops", { status: 500 }), "unavailable"],
  ])("a failure maps to a typed kind: %s", async (_name, response, kind) => {
    stubFetch(response);
    await expect(fetchCategoryDemand("x")).rejects.toEqual(new DemandError(kind as "unavailable" | "not-found"));
  });

  test("a network failure is unavailable; an abort is rethrown unchanged", async () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(new TypeError("offline"))));
    await expect(fetchDemandTrend()).rejects.toMatchObject({ kind: "unavailable" });
    const abort = new DOMException("aborted", "AbortError");
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(abort)));
    await expect(fetchDemandTrend()).rejects.toBe(abort);
  });

  test("AC-106: the change is a signed whole percentage, rounded half away from zero", () => {
    expect(formatChange(-1.21)).toBe("\u22121%");
    expect(formatChange(36.92)).toBe("+37%");
    expect(formatChange(0.4)).toBe("0%");
    expect(formatChange(-0.5)).toBe("\u22121%");
    expect(formatChange(2.5)).toBe("+3%");
  });

  test("the period line and day line use intent §11's wording", () => {
    expect(formatPeriodLine({ start: "2018-06-03", end: "2018-06-30" }, { start: "2018-05-06", end: "2018-06-02" }))
      .toBe("Last 28 days (3\u201330 June 2018) compared with the 28 days before (6 May\u20132 June 2018)");
    expect(formatRange({ start: "2017-12-20", end: "2018-01-16" })).toBe("20 December 2017\u201316 January 2018");
    expect(formatDayLine({ date: "2018-06-30", units: 1_234 })).toBe("30 June 2018: 1,234 units");
    expect(formatDayLine({ date: "2018-06-30", units: 1 })).toBe("30 June 2018: 1 unit");
  });
});

// --- T8: chart and table ------------------------------------------------------------------

describe("DailyUnitsChart and UnitsTable", () => {
  test("AC-104: one bar per day, and selecting a day shows its date and units", () => {
    render(<DailyUnitsChart daily={days()} label="Units ordered per day" />);
    const chart = screen.getByRole("group", { name: "Units ordered per day" });
    const bars = within(chart).getAllByRole("button");
    expect(bars).toHaveLength(56);
    fireEvent.click(bars[55]);
    expect(screen.getByText("30 June 2018: 120 units")).toBeTruthy();
    fireEvent.keyDown(bars[55], { key: "ArrowLeft" });
    fireEvent.keyDown(bars[54], { key: "Enter" });
    expect(screen.getByText("29 June 2018: 120 units")).toBeTruthy();
  });

  test("days with 0 units still have a selectable bar", () => {
    render(<DailyUnitsChart daily={days("2018-05-06", 3, () => 0)} label="Units" />);
    const bars = screen.getAllByRole("button");
    expect(bars).toHaveLength(3);
    fireEvent.click(bars[0]);
    expect(screen.getByText("6 May 2018: 0 units")).toBeTruthy();
  });

  test("AC-110: the table lists every day and the period totals match", () => {
    const daily = days();
    render(
      <UnitsTable
        daily={daily}
        period={{ start: "2018-06-03", end: "2018-06-30" }}
        previousPeriod={{ start: "2018-05-06", end: "2018-06-02" }}
        total={3_360}
        previousTotal={2_800}
      />,
    );
    expect(screen.getByText("Show values as a table")).toBeTruthy();
    const table = screen.getByRole("table");
    const bodyRows = within(table).getAllByRole("row").filter((row) => row.closest("tbody"));
    expect(bodyRows).toHaveLength(56);
    expect(within(bodyRows[0]).getAllByRole("cell").map((c) => c.textContent)).toEqual(["6 May 2018", "100"]);
    expect(within(bodyRows[55]).getAllByRole("cell").map((c) => c.textContent)).toEqual(["30 June 2018", "120"]);
    // The daily rows inside each period add up to the totals in the footer.
    expect(daily.slice(28).reduce((sum, d) => sum + d.units, 0)).toBe(3_360);
    expect(daily.slice(0, 28).reduce((sum, d) => sum + d.units, 0)).toBe(2_800);
    expect(within(table).getByRole("rowheader", { name: "Last 28 days (3\u201330 June 2018)" })).toBeTruthy();
    expect(within(table).getByText("3,360")).toBeTruthy();
    expect(within(table).getByText("2,800")).toBeTruthy();
  });
});

// --- T9: the overview section -------------------------------------------------------------

describe("DemandTrend", () => {
  test("AC-104, AC-106: states D, the periods, the total, the change and 56 bars", async () => {
    stubFetch(() => json(trend({ change_percent: -1.21, total: 6_709, previous_total: 6_791 })));
    render(<DemandTrend />);
    expect(await screen.findByRole("heading", { name: "Units ordered, as of 30 June 2018" })).toBeTruthy();
    expect(
      screen.getByText("Last 28 days (3\u201330 June 2018) compared with the 28 days before (6 May\u20132 June 2018)"),
    ).toBeTruthy();
    expect(stat("Units ordered, last 28 days")).toBe("6,709");
    expect(stat("Change from the 28 days before")).toBe("\u22121%");
    expect(within(screen.getByRole("group", { name: "Units ordered per day" })).getAllByRole("button")).toHaveLength(56);
  });

  test("AC-106: with nothing earlier the change reads 'No earlier units to compare'", async () => {
    stubFetch(() => json(trend({ previous_total: 0, change_percent: null })));
    render(<DemandTrend />);
    expect(await screen.findByText("No earlier units to compare")).toBeTruthy();
  });

  test("AC-107: lists show both periods' units, the change and the label in words, linking to the category page", async () => {
    stubFetch(() => json(trend()));
    render(<DemandTrend />);
    const increases = await screen.findByRole("region", { name: "Clearest increases" });
    const items = within(increases).getAllByRole("listitem");
    expect(items.map((item) => item.textContent)).toEqual([
      "health_beautyIncreasing623 → 853 units, +37%",
      "pc_gamerIncreasing0 → 25 units, New in this period",
    ]);
    expect(within(items[0]).getByRole("link", { name: "health_beauty" }).getAttribute("href")).toBe(
      "/demand/categories/beleza_saude",
    );
    const decreases = screen.getByRole("region", { name: "Clearest decreases" });
    expect(within(decreases).getByText("Decreasing")).toBeTruthy();
    expect(within(decreases).getByText("526 → 379 units, \u221228%")).toBeTruthy();
    expect(
      screen.getByText("Increasing or decreasing: a change of at least 15% on at least 20 units, too large to be chance."),
    ).toBeTruthy();
  });

  test("AC-108: empty lists say so in words", async () => {
    stubFetch(() => json(trend({ increasing: [], decreasing: [] })));
    render(<DemandTrend />);
    expect(await screen.findByText("No category shows a clear increase.")).toBeTruthy();
    expect(screen.getByText("No category shows a clear decrease.")).toBeTruthy();
    expect(screen.queryAllByRole("listitem")).toHaveLength(0);
  });

  test("AC-111: the date range note is shown and `from` is passed on", async () => {
    const mock = stubFetch(() =>
      json(trend({ chart: { start: "2018-01-01", end: "2018-06-30", days: 181 }, daily: days("2018-01-01", 181), chart_follows_range: true })),
    );
    render(<DemandTrend from="2018-01-01" />);
    expect(await screen.findByText("The date range changes only how far back the chart goes.")).toBeTruthy();
    expect(String(mock.mock.calls[0][0])).toBe("/api/demand/trend?from=2018-01-01");
    expect(within(screen.getByRole("group", { name: "Units ordered per day" })).getAllByRole("button")).toHaveLength(181);
  });

  test("AC-111: the 'chart starts on' message shows only when the start was limited", async () => {
    stubFetch(() =>
      json(
        trend({
          chart: { start: "2016-09-04", end: "2018-06-30", days: 665 },
          daily: days("2016-09-04", 665),
          chart_follows_range: true,
          chart_start_limited: true,
        }),
      ),
    );
    render(<DemandTrend from="0001-01-01" />);
    expect(
      await screen.findByText("The chart starts on 4 September 2016, the first day with recorded orders."),
    ).toBeTruthy();
    expect(screen.getByText("The date range changes only how far back the chart goes.")).toBeTruthy();
    expect(within(screen.getByRole("group", { name: "Units ordered per day" })).getAllByRole("button")).toHaveLength(665);
  });

  test("AC-111: no 'chart starts on' message when the start was not limited", async () => {
    stubFetch(() =>
      json(trend({ chart: { start: "2018-01-01", end: "2018-06-30", days: 181 }, daily: days("2018-01-01", 181), chart_follows_range: true })),
    );
    render(<DemandTrend from="2018-01-01" />);
    expect(await screen.findByText("The date range changes only how far back the chart goes.")).toBeTruthy();
    expect(screen.queryByText(/the first day with recorded orders/)).toBeNull();
  });

  test("a longer chart makes its last day the bar that Tab reaches", async () => {
    stubFetch((url) =>
      url.includes("from=")
        ? json(trend({ chart: { start: "2018-01-01", end: "2018-06-30", days: 181 }, daily: days("2018-01-01", 181), chart_follows_range: true }))
        : json(trend()),
    );
    const { rerender } = render(<DemandTrend />);
    await screen.findAllByRole("button");
    rerender(<DemandTrend from="2018-01-01" />);
    await waitFor(() =>
      expect(within(screen.getByRole("group", { name: "Units ordered per day" })).getAllByRole("button")).toHaveLength(181),
    );
    const bars = within(screen.getByRole("group", { name: "Units ordered per day" })).getAllByRole("button");
    const reachable = bars.filter((bar) => bar.getAttribute("tabindex") === "0");
    expect(reachable).toHaveLength(1);
    expect(reachable[0]).toBe(bars[bars.length - 1]);
  });

  test("AC-112: unavailable data shows the message and no figures", async () => {
    stubFetch(() => json(UNAVAILABLE_BODY, 503));
    render(<DemandTrend />);
    expect((await screen.findByRole("status")).textContent).toBe("Demand trends are not available right now.");
    expect(screen.queryByRole("group")).toBeNull();
    expect(screen.queryByText("0")).toBeNull();
    expect(screen.queryByRole("table")).toBeNull();
  });

  test("a newer from cancels the older request, so the older answer never replaces it", async () => {
    let resolveOld: (response: Response) => void = () => {};
    const signals: AbortSignal[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn((input: RequestInfo | URL, init?: RequestInit) => {
        signals.push(init!.signal!);
        if (String(input).includes("from=2018-01-01")) return Promise.resolve(json(trend({ total: 999 })));
        return new Promise<Response>((resolve) => {
          resolveOld = resolve;
        });
      }),
    );
    const { rerender } = render(<DemandTrend />);
    rerender(<DemandTrend from="2018-01-01" />);
    await waitFor(() => expect(stat("Units ordered, last 28 days")).toBe("999"));
    expect(signals[0].aborted).toBe(true);
    await act(async () => resolveOld(json(trend({ total: 111 }))));
    expect(stat("Units ordered, last 28 days")).toBe("999");
  });
});

// --- T10: the category page and its route -------------------------------------------------

describe("CategoryDemandPage", () => {
  test("AC-109: shows the category's D, period, total, change, chart, table and a way back", async () => {
    const mock = stubFetch(() => json(categoryDemand()));
    render(<CategoryDemandPage categoryKey="beleza_saude" />);
    expect(
      await screen.findByRole("heading", { name: "health_beauty: units ordered, as of 30 June 2018" }),
    ).toBeTruthy();
    expect(String(mock.mock.calls[0][0])).toBe("/api/demand/categories/beleza_saude");
    expect(stat("Units ordered, last 28 days")).toBe("853");
    expect(stat("Change from the 28 days before")).toBe("+37%");
    expect(within(screen.getByRole("group", { name: "Units of health_beauty ordered per day" })).getAllByRole("button")).toHaveLength(56);
    expect(screen.getByRole("table")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Back to overview" }).getAttribute("href")).toBe("/");
  });

  test("AC-111: an unknown category shows 'This category was not found.' with a way back", async () => {
    stubFetch(() => json(NOT_FOUND_BODY, 422));
    render(<CategoryDemandPage categoryKey="nope" />);
    expect((await screen.findByRole("status")).textContent).toBe("This category was not found.");
    expect(screen.getByRole("link", { name: "Back to overview" })).toBeTruthy();
    expect(screen.queryByRole("group")).toBeNull();
  });

  test("AC-112: unavailable data shows the page's own message and no figures", async () => {
    stubFetch(() => json(UNAVAILABLE_BODY, 503));
    render(<CategoryDemandPage categoryKey="beleza_saude" />);
    expect((await screen.findByRole("status")).textContent).toBe(
      "Demand for this category is not available right now.",
    );
    expect(screen.queryByRole("table")).toBeNull();
  });

  test("AC-109: the address /demand/categories/<key> opens the page for that key", async () => {
    const mock = stubFetch(() => json(categoryDemand({ category: { key: "a b", name: "a b" } })));
    window.history.pushState({}, "", "/demand/categories/a%20b");
    render(<App />);
    expect(await screen.findByRole("heading", { name: "a b: units ordered, as of 30 June 2018" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Category demand" })).toBeTruthy();
    expect(String(mock.mock.calls[0][0])).toBe("/api/demand/categories/a%20b");
  });

  test("a malformed escape in the address is passed on and answered as not found", async () => {
    const mock = stubFetch(() => json(NOT_FOUND_BODY, 422));
    window.history.pushState({}, "", "/demand/categories/%E0%A4%A");
    render(<App />);
    await waitFor(() => expect(screen.getByRole("status").textContent).toBe("This category was not found."));
    expect(String(mock.mock.calls[0][0])).toBe("/api/demand/categories/%25E0%25A4%25A");
  });
});

// --- T10: the overview wiring -------------------------------------------------------------

const OVERVIEW_PERIOD = { start: "2018-09-20", end: "2018-10-17", days: 28 };

/** Order volume answers for the default period; every other overview request answers 503. */
function routedOverview(demand: (url: string) => Response, volumeOk = true) {
  return stubFetch((url) => {
    if (url.startsWith("/api/demand/")) return demand(url);
    if (url.startsWith("/api/orders/volume") && volumeOk) {
      const query = new URLSearchParams(url.split("?")[1] ?? "");
      const start = query.get("start") ?? OVERVIEW_PERIOD.start;
      const end = query.get("end") ?? OVERVIEW_PERIOD.end;
      return json({
        period: { start, end, days: 28 },
        previous_period: { start: "2018-08-23", end: "2018-09-19" },
        is_default_period: true,
        latest_order_date: "2018-10-17",
        total: 8,
        previous_total: 527,
        change_percent: -98.5,
        daily: [],
      });
    }
    return json({ detail: { code: "UNAVAILABLE", message: "x" } }, 503);
  });
}

describe("OverviewPage with the demand section", () => {
  test("AC-104: the demand section comes after Delivery performance and the at-risk card, last on the page", async () => {
    routedOverview(() => json(trend()));
    const { container } = render(<OverviewPage />);
    await screen.findByRole("heading", { name: "Units ordered, as of 30 June 2018" });
    const regions = [...container.children];
    const demand = screen.getByRole("region", { name: "Demand trends" });
    const atRisk = screen.getByRole("region", { name: "Orders at risk" });
    expect(regions.indexOf(demand)).toBe(regions.length - 1);
    expect(regions.indexOf(atRisk)).toBeLessThan(regions.indexOf(demand));
    expect(container.querySelectorAll("section")).toHaveLength(3); // the existing three stay as they are
  });

  test("AC-111: the overview period's start is passed as from, so only the chart follows it", async () => {
    const mock = routedOverview(() => json(trend()));
    render(<OverviewPage />);
    await waitFor(() =>
      // The overview opens on the 3 months up to the latest order date (2018-10-17).
      expect(mock.mock.calls.map((call) => String(call[0]))).toContain("/api/demand/trend?from=2018-07-17"),
    );
    fireEvent.change(await screen.findByLabelText("Start date"), { target: { value: "2018-01-01" } });
    await waitFor(() =>
      expect(mock.mock.calls.map((call) => String(call[0]))).toContain("/api/demand/trend?from=2018-01-01"),
    );
  });

  test("AC-112: unavailable demand leaves the other overview sections working", async () => {
    routedOverview(() => json(UNAVAILABLE_BODY, 503));
    render(<OverviewPage />);
    const demand = await screen.findByRole("region", { name: "Demand trends" });
    await waitFor(() =>
      expect(within(demand).getByRole("status").textContent).toBe("Demand trends are not available right now."),
    );
    expect(await screen.findByText("Orders placed")).toBeTruthy();
    expect(screen.getByRole("region", { name: "Orders at risk" })).toBeTruthy();
  });

  test("the demand section still loads when the order-volume section fails", async () => {
    const mock = routedOverview(() => json(trend()), false);
    render(<OverviewPage />);
    expect(await screen.findByRole("heading", { name: "Units ordered, as of 30 June 2018" })).toBeTruthy();
    expect(mock.mock.calls.map((call) => String(call[0]))).toContain("/api/demand/trend");
  });
});
