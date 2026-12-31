// OV-13 (#57): the risk breakdown (spec tasks/work/OV-04/OV-13/spec.md §6, plan §9).
import { afterEach, describe, expect, test, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import App from "../src/App.tsx";
import AtRiskOrdersCard from "../src/features/risks/AtRiskOrdersCard.tsx";
import OverviewPage from "../src/pages/OverviewPage.tsx";
import RisksPage from "../src/pages/RisksPage.tsx";
import {
  RiskSummaryError,
  fetchRiskSummary,
  formatOrders,
  type RiskSummary,
} from "../src/features/risks/api.ts";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.history.replaceState(null, "", "/");
});

// --- fixtures ---------------------------------------------------------------------------

const SUMMARY: RiskSummary = {
  data_date: "2018-06-30",
  at_risk_orders: 672,
  levels: [
    { level: "High", orders: 75 },
    { level: "Medium", orders: 543 },
    { level: "Low", orders: 54 },
  ],
  risks: [
    { rule: "RK7", name: "Long distance", severity: "Medium", orders: 466 },
    { rule: "RK6", name: "Seller often ships late", severity: "Medium", orders: 132 },
    { rule: "RK8", name: "Slow category or heavy item", severity: "Low", orders: 92 },
    { rule: "RK3", name: "Stuck in transit", severity: "High", orders: 42 },
    { rule: "RK2", name: "Handover deadline missed", severity: "High", orders: 32 },
    { rule: "RK4", name: "Promised date near", severity: "Medium", orders: 14 },
    { rule: "RK5", name: "Payment approved late", severity: "Medium", orders: 11 },
    { rule: "RK1", name: "Not enough travel time", severity: "High", orders: 1 },
    { rule: "RK9", name: "Busy period", severity: "Low", orders: 0 },
  ],
  overdue_orders: 155,
  no_outcome_orders: 1422,
};

const EMPTY: RiskSummary = {
  ...SUMMARY,
  at_risk_orders: 0,
  levels: SUMMARY.levels.map((entry) => ({ ...entry, orders: 0 })),
  risks: SUMMARY.risks.map((entry) => ({ ...entry, orders: 0 })),
};

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

function unavailable(): Response {
  return json({ detail: { code: "RISK_DATA_UNAVAILABLE", message: "At-risk orders are not available right now." } }, 503);
}

// --- T5: the API module -----------------------------------------------------------------

describe("fetchRiskSummary", () => {
  test("calls the relative /api/risks/summary and returns the summary", async () => {
    const mock = vi.fn().mockResolvedValue(json(SUMMARY));
    vi.stubGlobal("fetch", mock);

    await expect(fetchRiskSummary()).resolves.toEqual(SUMMARY);
    expect(mock.mock.calls[0][0]).toBe("/api/risks/summary");
  });

  test.each([
    ["a 503", () => Promise.resolve(unavailable())],
    ["a 500", () => Promise.resolve(new Response("oops", { status: 500 }))],
    ["a network failure", () => Promise.reject(new TypeError("Failed to fetch"))],
    ["unreadable JSON", () => Promise.resolve(new Response("not json", { status: 200 }))],
    ["a wrong-shape body", () => Promise.resolve(json({ at_risk_orders: "672" }))],
  ])("AC-67: %s rejects with RiskSummaryError unavailable", async (_name, respond) => {
    vi.stubGlobal("fetch", vi.fn(respond));

    const error = await fetchRiskSummary().catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(RiskSummaryError);
    expect((error as RiskSummaryError).kind).toBe("unavailable");
  });

  test("an abort is rethrown unchanged", async () => {
    const abort = new DOMException("aborted", "AbortError");
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(abort));

    await expect(fetchRiskSummary(new AbortController().signal)).rejects.toBe(abort);
  });
});

describe("formatOrders", () => {
  test("1 order, 0 orders and grouped counts", () => {
    expect(formatOrders(1)).toBe("1 order");
    expect(formatOrders(0)).toBe("0 orders");
    expect(formatOrders(1422)).toBe("1,422 orders");
  });
});


// --- T6: the overview card ----------------------------------------------------------------

function stubSummary(...responses: Array<Response | Error>) {
  const mock = vi.fn<typeof fetch>();
  for (const response of responses) {
    if (response instanceof Response) mock.mockResolvedValueOnce(response);
    else mock.mockRejectedValueOnce(response);
  }
  vi.stubGlobal("fetch", mock);
  return mock;
}

const card = () => screen.getByRole("region", { name: "Orders at risk" });

describe("AtRiskOrdersCard", () => {
  test("AC-57: the overview card shows the total as a link, with no estimate label", async () => {
    const mock = stubSummary(json(SUMMARY));
    render(<AtRiskOrdersCard />);

    expect(within(card()).getByRole("status").textContent).toBe("Loading orders at risk…");
    const link = await screen.findByRole("link", { name: "672 orders at risk: see the risks behind them" });
    expect(link.textContent).toBe("672");
    expect(within(card()).queryByText(/^Estimate · as of/)).toBeNull();
    expect(within(card()).queryByRole("status")).toBeNull();
    expect(mock).toHaveBeenCalledTimes(1);
    expect(String(mock.mock.calls[0][0])).toBe("/api/risks/summary");
  });

  test("AC-58: the total is a link to /risks, and Space navigates without scrolling", async () => {
    stubSummary(json(SUMMARY));
    const navigate = vi.fn();
    render(<AtRiskOrdersCard navigate={navigate} />);

    const link = await screen.findByRole("link", { name: /orders at risk/ });
    expect(link.getAttribute("href")).toBe("/risks");
    expect(link.className).toContain("button");
    expect(link.className).toContain("risk-total");

    const other = fireEvent.keyDown(link, { key: "a" });
    expect(other).toBe(true);
    expect(navigate).not.toHaveBeenCalled();

    const notCancelled = fireEvent.keyDown(link, { key: " " });
    expect(notCancelled).toBe(false); // preventDefault: the page does not scroll
    expect(navigate).toHaveBeenCalledWith("/risks");
  });

  test("the card shows the orders by level, as a bar and in words, and the orders already overdue", async () => {
    stubSummary(json(SUMMARY));
    const { container } = render(<AtRiskOrdersCard />);
    await screen.findByRole("link", { name: /orders at risk/ });

    const legend = within(card()).getByRole("list", { name: "Orders by risk level" });
    expect(within(legend).getAllByRole("listitem").map((item) => item.textContent)).toEqual([
      "High 75",
      "Medium 543",
      "Low 54",
    ]);
    // The bar is in proportion to the counts, and only repeats the words, so it is hidden from screen readers.
    const segments = [...container.querySelectorAll<HTMLElement>(".risk-card__segment")];
    expect(segments.map((segment) => segment.style.flexGrow)).toEqual(["75", "543", "54"]);
    expect(segments[0].parentElement?.getAttribute("aria-hidden")).toBe("true");

    const overdue = within(card()).getByText("Already overdue");
    expect(overdue.nextElementSibling?.textContent).toBe(String(SUMMARY.overdue_orders));
    // The total stays the only link.
    expect(within(card()).getAllByRole("link")).toHaveLength(1);
  });

  test("a level with no orders has no bar segment but still reads 0", async () => {
    stubSummary(json({ ...SUMMARY, at_risk_orders: 597, levels: [
      { level: "High", orders: 0 },
      { level: "Medium", orders: 543 },
      { level: "Low", orders: 54 },
    ] }));
    const { container } = render(<AtRiskOrdersCard />);
    await screen.findByRole("link", { name: /orders at risk/ });
    expect(container.querySelectorAll(".risk-card__segment")).toHaveLength(2);
    expect(within(card()).getByText("High").textContent).toBe("High 0");
  });

  test("AC-65: no orders at risk: the card reads No orders at risk with no link", async () => {
    stubSummary(json(EMPTY));
    render(<AtRiskOrdersCard />);

    expect(await within(card()).findByText("No orders at risk")).toBeTruthy();
    expect(within(card()).queryByRole("link")).toBeNull();
    expect(within(card()).queryByText("Already overdue")).toBeNull();
    expect(within(card()).queryByRole("list")).toBeNull();
    expect(within(card()).queryByText(/^Estimate · as of/)).toBeNull();
  });

  test.each([
    ["a 503", () => unavailable()],
    ["a network failure", () => new TypeError("Failed to fetch")],
    ["a wrong-shape body", () => json({ total: 672 })],
  ])("AC-67: on %s the card reads Not available with no number", async (_name, response) => {
    stubSummary(response());
    render(<AtRiskOrdersCard />);

    await waitFor(() =>
      expect(within(card()).getByRole("status").textContent).toBe(
        "Not available: the order data cannot be read right now.",
      ),
    );
    expect(within(card()).queryByRole("link")).toBeNull();
    expect(card().textContent).not.toMatch(/\d/);
    expect(screen.queryByRole("alert")).toBeNull();
  });

  test("an answer after unmount is ignored and the request is aborted", async () => {
    let signal: AbortSignal | undefined;
    vi.stubGlobal(
      "fetch",
      vi.fn((_input: RequestInfo | URL, init?: RequestInit) => {
        signal = init?.signal ?? undefined;
        return new Promise<Response>(() => {});
      }),
    );
    const { unmount } = render(<AtRiskOrdersCard />);

    unmount();

    expect(signal?.aborted).toBe(true);
  });
});

// --- T6: the overview ---------------------------------------------------------------------

const PERIOD = { start: "2018-09-20", end: "2018-10-17", days: 28 };

/** fetch routed by path for the overview's sections; the summary answers `summary`. */
function routedOverview(summary: () => Response) {
  const mock = vi.fn<typeof fetch>(async (input) => {
    const url = new URL(String(input), "http://localhost");
    switch (url.pathname) {
      case "/api/orders/volume":
        return json({
          period: PERIOD,
          previous_period: { start: "2018-08-23", end: "2018-09-19" },
          is_default_period: true,
          latest_order_date: "2018-10-17",
          total: 8,
          previous_total: 8,
          change_percent: 0,
          daily: [{ date: PERIOD.start, orders: 8 }],
        });
      case "/api/orders/stages":
        return json({
          period: PERIOD,
          is_default_period: true,
          latest_order_date: "2018-10-17",
          total: 8,
          stages: ["awaiting_approval", "with_seller", "with_carrier", "delivered", "cancelled"].map((stage, i) => ({
            stage,
            orders: i === 4 ? 8 : 0,
          })),
        });
      case "/api/orders/delivery":
        return json({
          period: PERIOD,
          is_default_period: true,
          latest_order_date: "2018-10-17",
          delivered: { on_time: 0, late: 0, on_time_rate: null },
          open: { reference_date: "2018-10-17", overdue: 4, no_outcome: 1_733, no_outcome_after_days: 45 },
        });
      case "/api/risks/summary":
        return summary();
      default:
        return json({ detail: "Not Found" }, 404);
    }
  });
  vi.stubGlobal("fetch", mock);
  return mock;
}

describe("OverviewPage with the at-risk card", () => {
  test("AC-57: the card comes directly after Delivery performance, and the three sections stay as they are", async () => {
    routedOverview(() => json(SUMMARY));
    const { container } = render(<OverviewPage />);

    await screen.findByRole("link", { name: /orders at risk/ });
    expect(container.querySelectorAll("section")).toHaveLength(3);
    const headings = screen.getAllByRole("heading").map((heading) => heading.textContent);
    expect(headings.indexOf("Orders at risk")).toBeGreaterThan(headings.indexOf("Delivery performance"));
    const children = [...container.children];
    expect(children.indexOf(card())).toBe(children.indexOf(container.querySelectorAll("section")[2]) + 1);
  });

  test("AC-67: an unavailable summary leaves the other overview sections working", async () => {
    routedOverview(() => unavailable());
    render(<OverviewPage />);

    await waitFor(() =>
      expect(within(card()).getByRole("status").textContent).toBe(
        "Not available: the order data cannot be read right now.",
      ),
    );
    expect(await screen.findByRole("heading", { name: "Fulfilment status" })).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Delivery performance" })).toBeTruthy();
    expect(screen.getByText("Orders placed")).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
  });
});

// --- T7: the risk breakdown page --------------------------------------------------------

const rows = () =>
  within(screen.getByRole("table", { name: "Orders by risk" }))
    .getAllByRole("row")
    .slice(1)
    .map((row) => [...row.querySelectorAll("th, td")].map((cell) => cell.textContent));

describe("RisksPage", () => {
  test.each(["/risks", "/risks/"])("AC-59: App renders the risk breakdown at %s", async (path) => {
    window.history.replaceState(null, "", path);
    const mock = stubSummary(json(SUMMARY));

    render(<App />);

    expect(screen.getByRole("heading", { name: "Risk breakdown" })).toBeTruthy();
    expect(await screen.findByText("672 orders at risk")).toBeTruthy();
    expect(String(mock.mock.calls[0][0])).toBe("/api/risks/summary");
  });

  test("the list at /risks/orders and the overview at / are unchanged", () => {
    stubSummary(new TypeError("offline"), new TypeError("offline"), new TypeError("offline"), new TypeError("offline"));
    window.history.replaceState(null, "", "/risks/orders");
    render(<App />);
    expect(screen.getByRole("heading", { name: "At-risk orders" })).toBeTruthy();
    cleanup();

    window.history.replaceState(null, "", "/risk");
    render(<App />);
    expect(screen.getByRole("heading", { name: "Dashboard" })).toBeTruthy();
  });

  test("AC-61: the page lists the nine risks in the order received, with severity and count", async () => {
    stubSummary(json(SUMMARY));
    render(<RisksPage />);

    expect(within(screen.getByRole("status")).getByText("Loading the risk breakdown…")).toBeTruthy();
    await screen.findByRole("table", { name: "Orders by risk" });
    expect(screen.getAllByRole("columnheader").map((cell) => cell.textContent)).toEqual(["Risk", "Severity", "Orders"]);
    expect(rows()).toEqual(SUMMARY.risks.map((r) => [r.name, r.severity, formatOrders(r.orders)]));
    expect(rows()[7]).toEqual(["Not enough travel time", "High", "1 order"]);
    expect(screen.getByText("Estimate · as of 30 June 2018")).toBeTruthy();
    expect(screen.getByText("High 75 · Medium 543 · Low 54")).toBeTruthy();
    expect(screen.queryByRole("status")).toBeNull();
  });

  test("AC-62: the page shows the counting note", async () => {
    stubSummary(json(SUMMARY));
    render(<RisksPage />);

    expect(
      await screen.findByText(
        "One order can have more than one risk, so these counts can add up to more than the total.",
      ),
    ).toBeTruthy();
  });

  test("AC-64: a risk with orders links to /risks/orders?risk=<rule>; a risk with 0 is not a link", async () => {
    stubSummary(json(SUMMARY));
    render(<RisksPage />);

    await screen.findByRole("table", { name: "Orders by risk" });
    const links = within(screen.getByRole("table")).getAllByRole("link");
    expect(links.map((link) => [link.textContent, link.getAttribute("href")])).toEqual(
      SUMMARY.risks.filter((r) => r.orders > 0).map((r) => [r.name, `/risks/orders?risk=${r.rule}`]),
    );
    expect(within(screen.getByRole("table")).queryByRole("link", { name: "Busy period" })).toBeNull();
    expect(within(screen.getByRole("table")).getByText("Busy period")).toBeTruthy();
  });

  test("AC-65: the page says No orders at risk and lists nine risks with 0 and no links", async () => {
    stubSummary(json(EMPTY));
    render(<RisksPage />);

    expect(await screen.findByText("No orders at risk")).toBeTruthy();
    expect(screen.queryByText(/^\d[\d,]* orders at risk$/)).toBeNull();
    expect(rows()).toHaveLength(9);
    expect(rows().every((row) => row[2] === "0 orders")).toBe(true);
    expect(screen.queryAllByRole("link")).toHaveLength(0);
    expect(screen.getByText("High 0 · Medium 0 · Low 0")).toBeTruthy();
    expect(screen.getByText("Overdue as of 30 June 2018: 155")).toBeTruthy();
    expect(screen.getByText("No outcome recorded: 1,422")).toBeTruthy();
  });

  test("AC-66: the page shows Overdue as of 30 June 2018 and No outcome recorded apart from the total", async () => {
    stubSummary(json(SUMMARY));
    render(<RisksPage />);

    const overdue = await screen.findByText("Overdue as of 30 June 2018: 155");
    const block = overdue.parentElement as HTMLElement;
    expect(within(block).getByText("Open orders already past their promised date. They are not in the total.")).toBeTruthy();
    expect(within(block).getByText("No outcome recorded: 1,422")).toBeTruthy();
    expect(
      within(block).getByText("Open orders more than 45 days past their promised date. They are not counted as overdue."),
    ).toBeTruthy();
    expect(within(block).queryByText("672 orders at risk")).toBeNull();
    expect(within(block).queryByRole("link")).toBeNull();
  });

  test("AC-67: the page shows only its unavailable message", async () => {
    stubSummary(unavailable());
    const { container } = render(<RisksPage />);

    await waitFor(() =>
      expect(screen.getByRole("status").textContent).toBe("The risk breakdown is not available right now."),
    );
    expect(container.querySelector("section")?.textContent).toBe("The risk breakdown is not available right now.");
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  test("a late answer after unmount is ignored and the request is aborted", () => {
    let signal: AbortSignal | undefined;
    vi.stubGlobal(
      "fetch",
      vi.fn((_input: RequestInfo | URL, init?: RequestInit) => {
        signal = init?.signal ?? undefined;
        return new Promise<Response>(() => {});
      }),
    );
    const { unmount } = render(<RisksPage />);

    unmount();

    expect(signal?.aborted).toBe(true);
  });
});
