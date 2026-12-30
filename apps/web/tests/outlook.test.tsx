import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import {
  fetchOutlook,
  formatAccuracyLine,
  formatAgentLine,
  formatEstimateLine,
  formatOutlookDay,
  formatPercent,
  formatRecentLine,
  OutlookError,
  runDemandAgent,
  type DailyUnits,
  type DemandAgentResult,
  type Estimate,
  type Outlook,
} from "../src/features/outlook/api.ts";
import ExpectedDemand from "../src/features/outlook/ExpectedDemand.tsx";
import OutlookChart from "../src/features/outlook/OutlookChart.tsx";
import OutlookTable from "../src/features/outlook/OutlookTable.tsx";
import OverviewPage from "../src/pages/OverviewPage.tsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// --- fixtures ---------------------------------------------------------------------------

function days(start: string, count: number, units: (index: number) => number): DailyUnits[] {
  const first = Date.parse(`${start}T00:00:00Z`);
  return Array.from({ length: count }, (_, index) => ({
    date: new Date(first + index * 86_400_000).toISOString().slice(0, 10),
    units: units(index),
  }));
}

/** 56 recorded days, 6 May–30 June 2018: 230 a day, then 240 a day in the last 28 (6,720). */
const RECORDED = days("2018-05-06", 56, (index) => (index < 28 ? 230 : 240));
/** 28 estimated days, 1–28 July 2018: 241 a day, 6,748 in all. */
const EXPECTED = days("2018-07-01", 28, () => 241);

function estimate(overrides: Partial<Estimate> = {}): Estimate {
  return {
    method: "recent_average",
    method_label: "Recent average",
    total: 6_748,
    low: 5_392,
    high: 10_369,
    accuracy: { average_error_percent: 16.0, ranges_held: 27, tests: 33 },
    uncertain: false,
    ...overrides,
  };
}

function outlook(overrides: Partial<Outlook> = {}): Outlook {
  return {
    data_date: "2018-06-30",
    period: { start: "2018-07-01", end: "2018-07-28" },
    enough_sales: true,
    last_28_total: 6_720,
    recorded: RECORDED,
    expected: EXPECTED,
    estimate: estimate(),
    ...overrides,
  };
}

const TOO_FEW: Outlook = outlook({
  enough_sales: false,
  last_28_total: 12,
  recorded: days("2018-05-06", 56, (index) => (index >= 44 ? 1 : 0)),
  expected: [],
  estimate: null,
});

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

const UNAVAILABLE_BODY = {
  detail: { code: "EXPECTED_DEMAND_UNAVAILABLE", message: "Expected demand is not available right now" },
};

function stubFetch(handler: (url: string, init?: RequestInit) => Response | Promise<Response>) {
  const mock = vi.fn((input: RequestInfo | URL, init?: RequestInit) => Promise.resolve(handler(String(input), init)));
  vi.stubGlobal("fetch", mock);
  return mock;
}

const region = () => screen.getByRole("region", { name: "Expected demand" });

// --- T6: api.ts -------------------------------------------------------------------------

describe("fetchOutlook and runDemandAgent", () => {
  test("fetchOutlook calls the relative GET URL and returns the body", async () => {
    const mock = stubFetch(() => json(outlook()));
    await expect(fetchOutlook()).resolves.toEqual(outlook());
    expect(mock).toHaveBeenCalledTimes(1);
    expect(mock.mock.calls[0][0]).toBe("/api/demand/outlook");
    expect(mock.mock.calls[0][1]?.method).toBeUndefined();
  });

  test.each([
    ["503", () => json(UNAVAILABLE_BODY, 503)],
    ["500", () => json({ detail: "boom" }, 500)],
    ["a wrong-shape body", () => json({ total: 3 })],
    ["a body that is not JSON", () => new Response("<html>", { status: 200 })],
  ])("fetchOutlook maps %s to unavailable", async (_, respond) => {
    stubFetch(respond);
    await expect(fetchOutlook()).rejects.toEqual(new OutlookError("unavailable"));
  });

  test("fetchOutlook maps a network failure to unavailable and rethrows an abort", async () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(new TypeError("Failed to fetch"))));
    await expect(fetchOutlook()).rejects.toMatchObject({ kind: "unavailable" });
    const abort = Object.assign(new Error("aborted"), { name: "AbortError" });
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(abort)));
    await expect(fetchOutlook()).rejects.toBe(abort);
  });

  const READY: DemandAgentResult = {
    status: "ready",
    standard: { method: "recent_average", choosing_error_percent: 13.4 },
    estimate: estimate({ method: "recent_average_no_spikes", method_label: "Recent average, ignoring unusual days" }),
    explanation: "Units fell from {history.previous_28_total} to {history.last_28_total}.",
    explanation_text: "Units fell from 6,791 to 6,709.",
    figures: [{ key: "history.last_28_total", label: "Units, last 28 days", value: 6709, display: "6,709" }],
    checks: ["Recent demand", "Tested: Recent average, ignoring unusual days"],
  };

  test("runDemandAgent POSTs to the relative agent URL", async () => {
    const mock = stubFetch(() => json(READY));
    await expect(runDemandAgent()).resolves.toEqual(READY);
    expect(mock.mock.calls[0][0]).toBe("/api/demand/outlook/agent");
    expect(mock.mock.calls[0][1]?.method).toBe("POST");
  });

  test("runDemandAgent maps 422 TOO_FEW_SALES to too_few", async () => {
    stubFetch(() =>
      json({ detail: { code: "TOO_FEW_SALES", message: "There are too few sales to estimate demand." } }, 422),
    );
    await expect(runDemandAgent()).rejects.toEqual(new OutlookError("too_few"));
  });

  test.each([
    ["503 DEMAND_AGENT_UNAVAILABLE", () =>
      json({ detail: { code: "DEMAND_AGENT_UNAVAILABLE", message: "x" } }, 503)],
    ["503 EXPECTED_DEMAND_UNAVAILABLE", () => json(UNAVAILABLE_BODY, 503)],
    ["another 422", () => json({ detail: { code: "OTHER", message: "x" } }, 422)],
    ["an unknown status", () => json({ ...READY, status: "maybe" })],
    ["a ready result with no estimate", () => json({ ...READY, estimate: null })],
    ["checks that are not words", () => json({ ...READY, checks: [1, 2] })],
  ])("runDemandAgent maps %s to unavailable", async (_, respond) => {
    stubFetch(respond);
    await expect(runDemandAgent()).rejects.toEqual(new OutlookError("unavailable"));
  });

  test("runDemandAgent rethrows an abort", async () => {
    const abort = Object.assign(new Error("aborted"), { name: "AbortError" });
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(abort)));
    await expect(runDemandAgent()).rejects.toBe(abort);
  });
});

describe("display formats (intent §11)", () => {
  test("the estimate, recent and accuracy lines", () => {
    expect(formatEstimateLine(outlook().period, estimate({ total: 6_750 }))).toBe(
      "Expected units, 1–28 July 2018: 6,750 (likely between 5,392 and 10,369)",
    );
    expect(formatRecentLine("2018-06-30", 6_709)).toBe("Units in the 28 days to 30 June 2018: 6,709");
    expect(formatAccuracyLine({ average_error_percent: 16.0, ranges_held: 27, tests: 33 })).toBe(
      "In past tests, this method missed the 28-day total by 16% on average. Its range held the actual total in 27 of 33 tests.",
    );
  });

  test("whole percent and the agent line", () => {
    expect(formatPercent(15.1)).toBe("15%");
    expect(formatPercent(15.5)).toBe("16%");
    expect(formatAgentLine(estimate({ total: 6_534, low: 5_759, high: 10_038, method_label: "Recent trend" }))).toBe(
      "Agent's estimate: 6,534 (likely between 5,759 and 10,038). Method: Recent trend. Average error in past tests: 16%.",
    );
  });

  test("a chart day's readout", () => {
    expect(formatOutlookDay({ date: "2018-07-01", units: 198 }, "estimate")).toBe("1 July 2018: 198 units, estimate");
    expect(formatOutlookDay({ date: "2018-06-30", units: 1 }, "recorded")).toBe("30 June 2018: 1 unit, recorded");
  });
});

// --- T7: chart and table ----------------------------------------------------------------

describe("OutlookChart", () => {
  const chart = () => screen.getByRole("group", { name: "Units per day" });

  test("AC-116: one chart, both lines, a divider after D", () => {
    const { container } = render(<OutlookChart recorded={RECORDED} expected={EXPECTED} label="Units per day" />);
    expect(container.querySelectorAll("svg")).toHaveLength(1);
    expect(container.querySelectorAll('[data-series="recorded"]')).toHaveLength(1);
    expect(container.querySelectorAll('[data-series="estimate"]')).toHaveLength(1);
    expect(within(chart()).getAllByRole("button")).toHaveLength(84);
    const divider = container.querySelector("[data-divider]");
    expect(divider?.getAttribute("x1")).toBe(String(56 * 10));
    expect(container.querySelectorAll('[data-kind="recorded"]')).toHaveLength(56);
    expect(container.querySelectorAll('[data-kind="estimate"]')).toHaveLength(28);
  });

  test("AC-117: 'Recorded' and 'Estimate' in words; the estimate line is dashed and the recorded one is not", () => {
    const { container } = render(<OutlookChart recorded={RECORDED} expected={EXPECTED} label="Units per day" />);
    expect(screen.getByText("Recorded")).toBeTruthy();
    expect(screen.getByText("Estimate")).toBeTruthy();
    expect(container.querySelector('[data-series="estimate"]')?.getAttribute("stroke-dasharray")).toBe("6 4");
    expect(container.querySelector('[data-series="recorded"]')?.getAttribute("stroke-dasharray")).toBeNull();
  });

  test("one y-scale for both lines: the largest day is at the top", () => {
    const expected = days("2018-07-01", 28, (index) => (index === 3 ? 480 : 241));
    const { container } = render(<OutlookChart recorded={RECORDED} expected={expected} label="Units per day" />);
    const estimatePoints = container.querySelector('[data-series="estimate"]')?.getAttribute("points")?.split(" ") ?? [];
    // The estimate line starts on D's point, so day 4 of July is its fifth point.
    expect(estimatePoints[4]).toBe(`${59 * 10 + 5},0`);
    const recordedPoints = container.querySelector('[data-series="recorded"]')?.getAttribute("points")?.split(" ") ?? [];
    expect(recordedPoints).toHaveLength(56);
    expect(recordedPoints[55]).toBe(`${55 * 10 + 5},50`);
    expect(estimatePoints[0]).toBe(recordedPoints[55]);
  });

  test("too few sales: the recorded line only, no divider and no 'Estimate' label", () => {
    const { container } = render(<OutlookChart recorded={RECORDED} expected={[]} label="Units per day" />);
    expect(container.querySelector('[data-series="estimate"]')).toBeNull();
    expect(container.querySelector("[data-divider]")).toBeNull();
    expect(screen.queryByText("Estimate")).toBeNull();
    expect(within(chart()).getAllByRole("button")).toHaveLength(56);
  });

  test("days are reachable by keyboard and announce their kind", () => {
    render(<OutlookChart recorded={RECORDED} expected={EXPECTED} label="Units per day" />);
    const buttons = within(chart()).getAllByRole("button");
    expect(buttons.filter((b) => b.getAttribute("tabindex") === "0")).toEqual([buttons[55]]);
    act(() => buttons[55].focus());
    fireEvent.keyDown(buttons[55], { key: "ArrowRight" });
    expect(document.activeElement).toBe(buttons[56]);
    fireEvent.keyDown(buttons[56], { key: "Enter" });
    expect(buttons[56].getAttribute("aria-pressed")).toBe("true");
    expect(buttons[56].getAttribute("aria-label")).toBe("1 July 2018: 241 units, estimate");
    expect(document.querySelector(".chart__selection")?.textContent).toBe("1 July 2018: 241 units, estimate");
    fireEvent.keyDown(buttons[56], { key: "Home" });
    expect(document.activeElement).toBe(buttons[0]);
    fireEvent.keyDown(buttons[0], { key: "End" });
    expect(document.activeElement).toBe(buttons[83]);
  });

  test("a click selects a day and hovering shows its value", () => {
    render(<OutlookChart recorded={RECORDED} expected={EXPECTED} label="Units per day" />);
    const buttons = within(chart()).getAllByRole("button");
    fireEvent.click(buttons[0]);
    expect(document.querySelector(".chart__selection")?.textContent).toBe("6 May 2018: 230 units, recorded");
    fireEvent.mouseEnter(buttons[83]);
    expect(document.querySelector(".chart__selection")?.textContent).toBe("28 July 2018: 241 units, estimate");
    fireEvent.mouseLeave(chart());
    expect(document.querySelector(".chart__selection")?.textContent).toBe("6 May 2018: 230 units, recorded");
  });
});

describe("OutlookTable", () => {
  test("AC-117: every day with its kind; the footer totals match the day rows", () => {
    render(
      <OutlookTable
        recorded={RECORDED}
        expected={EXPECTED}
        period={outlook().period}
        last28Total={6_720}
        estimateTotal={6_748}
      />,
    );
    expect(screen.getByText("Show values as a table")).toBeTruthy();
    const table = screen.getByRole("table");
    const bodyRows = within(table).getAllByRole("row").slice(1, 85);
    expect(bodyRows).toHaveLength(84);
    const cells = bodyRows.map((row) => within(row).getAllByRole("cell").map((cell) => cell.textContent));
    expect(cells[0]).toEqual(["6 May 2018", "230", "Recorded"]);
    expect(cells[56]).toEqual(["1 July 2018", "241", "Estimate"]);
    const units = (rows: (string | null)[][]) => rows.reduce((sum, row) => sum + Number(row[1]?.replace(",", "")), 0);
    expect(units(cells.slice(28, 56))).toBe(6_720);
    expect(units(cells.slice(56))).toBe(6_748);
    expect(screen.getByRole("rowheader", { name: "Recorded, last 28 days" }).nextElementSibling?.textContent).toBe(
      "6,720",
    );
    expect(screen.getByRole("rowheader", { name: "Estimate, 1–28 July 2018" }).nextElementSibling?.textContent).toBe(
      "6,748",
    );
  });

  test("too few sales: no estimate rows and no estimate total", () => {
    render(<OutlookTable recorded={RECORDED} expected={[]} period={outlook().period} last28Total={6_720} estimateTotal={null} />);
    expect(screen.queryByText("Estimate")).toBeNull();
    expect(screen.queryByRole("rowheader", { name: /Estimate/ })).toBeNull();
  });
});

// --- T8: the section --------------------------------------------------------------------

describe("ExpectedDemand", () => {
  test("loading: a status message in the region", async () => {
    let resolve: (response: Response) => void = () => {};
    stubFetch(() => new Promise<Response>((done) => (resolve = done)));
    render(<ExpectedDemand />);
    expect(region().getAttribute("aria-busy")).toBe("true");
    expect(within(region()).getByRole("status").textContent).toBe("Loading expected demand…");
    await act(async () => resolve(json(outlook())));
    await waitFor(() => expect(region().getAttribute("aria-busy")).toBe("false"));
  });

  test("AC-115 and AC-118: the estimate with its range, and the 28 days to D beside it", async () => {
    stubFetch(() => json(outlook()));
    render(<ExpectedDemand />);
    expect(
      await within(region()).findByText("Expected units, 1–28 July 2018: 6,748 (likely between 5,392 and 10,369)"),
    ).toBeTruthy();
    expect(within(region()).getByText("Units in the 28 days to 30 June 2018: 6,720")).toBeTruthy();
    expect(within(region()).getByRole("heading", { name: "Expected demand" })).toBeTruthy();
    expect(within(region()).getByText("Estimates only. Nothing is saved and no stock is changed.")).toBeTruthy();
    expect(within(region()).getByRole("group", { name: "Units per day, recorded and estimated" })).toBeTruthy();
  });

  test("AC-119: the accuracy sentence, and no 'uncertain' under 20%", async () => {
    stubFetch(() => json(outlook()));
    render(<ExpectedDemand />);
    expect(
      await within(region()).findByText(
        "In past tests, this method missed the 28-day total by 16% on average. Its range held the actual total in 27 of 33 tests.",
      ),
    ).toBeTruthy();
    expect(within(region()).queryByText("This estimate is uncertain.")).toBeNull();
  });

  test("AC-119: 'This estimate is uncertain.' when uncertain", async () => {
    stubFetch(() =>
      json(outlook({ estimate: estimate({ uncertain: true, accuracy: { average_error_percent: 20.0, ranges_held: 8, tests: 10 } }) })),
    );
    render(<ExpectedDemand />);
    expect(await within(region()).findByText("This estimate is uncertain.")).toBeTruthy();
    expect(within(region()).getByText(/missed the 28-day total by 20% on average/)).toBeTruthy();
  });

  test("AC-119: 'There is not enough history to test this estimate.' with no accuracy", async () => {
    stubFetch(() => json(outlook({ estimate: estimate({ accuracy: null, low: 6_748, high: 6_748 }) })));
    render(<ExpectedDemand />);
    expect(await within(region()).findByText("There is not enough history to test this estimate.")).toBeTruthy();
    expect(within(region()).queryByText(/In past tests/)).toBeNull();
  });

  test("AC-120: too few sales: the message, the recorded line only, no estimate and no agent control", async () => {
    stubFetch(() => json(TOO_FEW));
    const view = render(<ExpectedDemand />);
    expect(await within(region()).findByText("There are too few sales to estimate demand.")).toBeTruthy();
    expect(within(region()).getByText("Units in the 28 days to 30 June 2018: 12")).toBeTruthy();
    expect(within(region()).queryByText(/Expected units/)).toBeNull();
    expect(within(region()).queryByText(/In past tests/)).toBeNull();
    expect(view.container.querySelector('[data-series="recorded"]')).not.toBeNull();
    expect(view.container.querySelector('[data-series="estimate"]')).toBeNull();
    expect(within(region()).queryByRole("button", { name: "Run demand agent" })).toBeNull();
  });

  test("AC-132: unavailable: the message, no figures, no chart and no 0", async () => {
    stubFetch(() => json(UNAVAILABLE_BODY, 503));
    render(<ExpectedDemand />);
    expect(await within(region()).findByRole("status")).toBeTruthy();
    expect(within(region()).getByRole("status").textContent).toBe("Expected demand is not available right now");
    expect(within(region()).queryByRole("group")).toBeNull();
    expect(region().textContent).not.toMatch(/\d/);
  });

  test("AC-127: loading the section calls only the GET endpoint, never the agent", async () => {
    const mock = stubFetch(() => json(outlook()));
    render(<ExpectedDemand />);
    await within(region()).findByText(/Expected units/);
    expect(mock.mock.calls.map((call) => [call[0], call[1]?.method])).toEqual([["/api/demand/outlook", undefined]]);
  });

  test("leaving the page aborts the request and ignores its answer", async () => {
    let signal: AbortSignal | undefined;
    stubFetch((_, init) => {
      signal = init?.signal ?? undefined;
      return new Promise<Response>(() => {});
    });
    const view = render(<ExpectedDemand />);
    view.unmount();
    expect(signal?.aborted).toBe(true);
  });
});

describe("OverviewPage with expected demand", () => {
  function routed(outlookResponse: () => Response) {
    return stubFetch((url) => {
      if (url === "/api/demand/outlook") return outlookResponse();
      return json({ detail: "Not Found" }, 404);
    });
  }

  test("the section comes after delivery performance and directly before demand trends, with no alert", async () => {
    routed(() => json(outlook()));
    const { container } = render(<OverviewPage />);
    await within(region()).findByText(/Expected units/);
    const page = container;
    const children = Array.from(page.children);
    const own = children.indexOf(region());
    // Delivery performance is the third of the three sections; its request fails in this stub,
    // so it shows only its error and has no name to find it by.
    const delivery = children.indexOf(container.querySelectorAll("section")[2]);
    const trends = children.indexOf(screen.getByRole("region", { name: "Demand trends" }));
    expect(delivery).toBeGreaterThanOrEqual(0);
    // The at-risk card sits directly under delivery performance, then this section.
    const atRisk = children.indexOf(screen.getByRole("region", { name: "Orders at risk" }));
    expect(atRisk).toBe(delivery + 1);
    expect(own).toBe(atRisk + 1);
    expect(trends).toBe(own + 1);
    // Demand trends is last on the page.
    expect(trends).toBe(children.length - 1);
    expect(container.querySelectorAll("section")).toHaveLength(3);
    // The other sections answer 404 here and show their own alerts; this one adds none.
    expect(within(region()).queryByRole("alert")).toBeNull();
  });

  test("AC-132: an unavailable outlook leaves the other overview sections in place", async () => {
    routed(() => json(UNAVAILABLE_BODY, 503));
    render(<OverviewPage />);
    await waitFor(() =>
      expect(within(region()).getByRole("status").textContent).toBe("Expected demand is not available right now"),
    );
    expect(screen.getByRole("region", { name: "Demand trends" })).toBeTruthy();
    expect(within(region()).queryByRole("alert")).toBeNull();
  });
});

// --- T11: DemandAgentPanel ------------------------------------------------------------

const AGENT_URL = "/api/demand/outlook/agent";

const READY: DemandAgentResult = {
  status: "ready",
  standard: { method: "recent_average", choosing_error_percent: 13.4 },
  estimate: estimate({
    method: "recent_average_no_spikes",
    method_label: "Recent average, ignoring unusual days",
    total: 6_534,
    low: 5_759,
    high: 10_038,
    accuracy: { average_error_percent: 15.1, ranges_held: 27, tests: 33 },
  }),
  explanation: "Units went from {history.previous_28_total} to {history.last_28_total}.",
  explanation_text: "Units went from 6,791 to 6,709.",
  figures: [
    { key: "history.previous_28_total", label: "Units, the 28 days before", value: 6_791, display: "6,791" },
    { key: "history.last_28_total", label: "Units, last 28 days", value: 6_709, display: "6,709" },
  ],
  checks: ["Recent demand", "Tested: Recent average", "Tested: Recent average, ignoring unusual days"],
};

const NO_BETTER: DemandAgentResult = {
  status: "no_better_estimate",
  standard: { method: "recent_average", choosing_error_percent: 13.4 },
  estimate: null,
  explanation: null,
  explanation_text: null,
  figures: null,
  checks: ["Recent demand", "Tested: Recent trend"],
};

const NO_ESTIMATE: DemandAgentResult = {
  status: "no_estimate",
  standard: null,
  estimate: null,
  explanation: null,
  explanation_text: null,
  figures: null,
  checks: [],
};

const AGENT_DOWN = {
  detail: { code: "DEMAND_AGENT_UNAVAILABLE", message: "The demand agent is not available right now" },
};

/** The GET answers the outlook; each POST answers the next of `agent`. */
function withAgent(...agent: Array<() => Response | Promise<Response>>) {
  return stubFetch((url, init) => {
    if (url === AGENT_URL && init?.method === "POST") {
      const next = agent.shift();
      if (next === undefined) throw new Error("unexpected agent call");
      return next();
    }
    return json(outlook());
  });
}

async function runAgent() {
  const button = await within(region()).findByRole("button", { name: "Run demand agent" });
  fireEvent.click(button);
  return button;
}

const agentPanel = () => within(region()).getByRole("group", { name: "Demand agent" });

describe("DemandAgentPanel", () => {
  test("AC-122 and AC-128: the agent's estimate appears beside the standard one, which stays as it was", async () => {
    const mock = withAgent(() => json(READY));
    render(<ExpectedDemand />);
    await runAgent();
    expect(
      await within(agentPanel()).findByText(
        "Agent's estimate: 6,534 (likely between 5,759 and 10,038). Method: Recent average, ignoring unusual days. Average error in past tests: 15%.",
      ),
    ).toBeTruthy();
    expect(within(agentPanel()).getByText("Units went from 6,791 to 6,709.")).toBeTruthy();
    expect(
      within(region()).getByText("Expected units, 1–28 July 2018: 6,748 (likely between 5,392 and 10,369)"),
    ).toBeTruthy();
    expect(within(region()).getByText(/missed the 28-day total by 16%/)).toBeTruthy();
    expect(mock.mock.calls.filter((call) => call[0] === AGENT_URL)).toHaveLength(1);
  });

  test("AC-125: the 'AI-generated' label and 'Checks made:' from the server's list", async () => {
    withAgent(() => json(READY));
    render(<ExpectedDemand />);
    await runAgent();
    const heading = await within(agentPanel()).findByRole("heading", { name: /Agent's estimate/ });
    expect(within(heading).getByText("AI-generated")).toBeTruthy();
    const list = within(agentPanel()).getByRole("list", { name: "Checks made:" });
    expect(within(list).getAllByRole("listitem").map((item) => item.textContent)).toEqual(READY.checks);
  });

  test("running: a status message and the button disabled", async () => {
    withAgent(() => new Promise<Response>(() => {}));
    render(<ExpectedDemand />);
    const button = await runAgent();
    expect(within(agentPanel()).getByRole("status").textContent).toBe("Running the demand agent…");
    expect((button as HTMLButtonElement).disabled).toBe(true);
  });

  test("no better estimate: the message and the checks made", async () => {
    withAgent(() => json(NO_BETTER));
    render(<ExpectedDemand />);
    await runAgent();
    expect(await within(agentPanel()).findByText("No better estimate was found")).toBeTruthy();
    const list = within(agentPanel()).getByRole("list", { name: "Checks made:" });
    expect(within(list).getAllByRole("listitem").map((item) => item.textContent)).toEqual(NO_BETTER.checks);
    expect(within(agentPanel()).queryByText("AI-generated")).toBeNull();
  });

  test("no estimate: the message only", async () => {
    withAgent(() => json(NO_ESTIMATE));
    render(<ExpectedDemand />);
    await runAgent();
    expect(await within(agentPanel()).findByText("No agent estimate could be made")).toBeTruthy();
    expect(within(agentPanel()).queryByText("Checks made:")).toBeNull();
  });

  test("AC-129: agent unavailable: the message; the estimate, chart and accuracy are still shown", async () => {
    withAgent(() => json(AGENT_DOWN, 503));
    const shown = render(<ExpectedDemand />);
    await runAgent();
    await waitFor(() =>
      expect(within(agentPanel()).getByRole("status").textContent).toBe("The demand agent is not available right now"),
    );
    expect(within(region()).getByText(/Expected units, 1–28 July 2018: 6,748/)).toBeTruthy();
    expect(within(region()).getByText(/missed the 28-day total by 16%/)).toBeTruthy();
    expect(shown.container.querySelector('[data-series="estimate"]')).not.toBeNull();
    expect(within(region()).queryByRole("alert")).toBeNull();
  });

  test("a 422 too-few-sales answer shows the too-few message", async () => {
    withAgent(() =>
      json({ detail: { code: "TOO_FEW_SALES", message: "There are too few sales to estimate demand." } }, 422),
    );
    render(<ExpectedDemand />);
    await runAgent();
    await waitFor(() =>
      expect(within(agentPanel()).getByRole("status").textContent).toBe("There are too few sales to estimate demand."),
    );
  });

  test("running it again replaces the result", async () => {
    withAgent(
      () => json(READY),
      () => json(NO_ESTIMATE),
    );
    render(<ExpectedDemand />);
    await runAgent();
    await within(agentPanel()).findByText("Units went from 6,791 to 6,709.");
    await runAgent();
    expect(await within(agentPanel()).findByText("No agent estimate could be made")).toBeTruthy();
    expect(within(agentPanel()).queryByText("Units went from 6,791 to 6,709.")).toBeNull();
  });

  test("leaving the page aborts a pending run", async () => {
    let signal: AbortSignal | undefined;
    stubFetch((url, init) => {
      if (url === AGENT_URL) {
        signal = init?.signal ?? undefined;
        return new Promise<Response>(() => {});
      }
      return json(outlook());
    });
    const view = render(<ExpectedDemand />);
    await runAgent();
    expect(signal?.aborted).toBe(false);
    view.unmount();
    expect(signal?.aborted).toBe(true);
  });

  test("AC-127: the agent runs only when its button is pressed", async () => {
    const mock = withAgent(() => json(READY));
    render(<ExpectedDemand />);
    await within(region()).findByRole("button", { name: "Run demand agent" });
    expect(mock.mock.calls.some((call) => call[0] === AGENT_URL)).toBe(false);
  });
});
