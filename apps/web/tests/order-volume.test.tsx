import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import App from "../src/App.tsx";
import {
  threeMonthsEndingOn,
  daysEndingOn,
  daysInPeriod,
  monthsEndingOn,
  fetchOrderVolume,
  formatChange,
  formatCount,
  formatDayLine,
  formatLongDate,
  OrderVolumeError,
  type OrderVolume,
} from "../src/features/orders/api.ts";
import DailyOrdersChart, { countTicks, dateTicks } from "../src/features/orders/DailyOrdersChart.tsx";
import OrderVolumeSection from "../src/features/orders/OrderVolume.tsx";
import PeriodFields from "../src/features/orders/PeriodFields.tsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// --- fixtures ---------------------------------------------------------------------------

function volume(overrides: Partial<OrderVolume> = {}): OrderVolume {
  return {
    period: { start: "2017-11-23", end: "2017-11-25", days: 3 },
    previous_period: { start: "2017-11-20", end: "2017-11-22" },
    is_default_period: false,
    latest_order_date: "2018-10-17",
    total: 1_643,
    previous_total: 1_000,
    change_percent: 64.3,
    daily: [
      { date: "2017-11-23", orders: 467 },
      { date: "2017-11-24", orders: 1_176 },
      { date: "2017-11-25", orders: 0 },
    ],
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
    if (error instanceof OrderVolumeError) return error.kind;
    throw error;
  }
  throw new Error("expected the request to fail");
}

// --- T5: api.ts -------------------------------------------------------------------------

describe("api", () => {
  test("AC-2: formats the change as a signed whole number, rounded half away from zero", () => {
    expect(formatChange(50)).toBe("+50%");
    expect(formatChange(-98.48)).toBe("\u221298%");
    expect(formatChange(0)).toBe("0%");
    expect(formatChange(0.4)).toBe("0%");
    expect(formatChange(-0.4)).toBe("0%");
    expect(formatChange(-0.5)).toBe("\u22121%");
    expect(formatChange(13.51)).toBe("+14%");
    expect(formatChange(1234.5)).toBe("+1,235%");
  });

  test("AC-1: formats counts with en-GB thousands separators", () => {
    expect(formatCount(0)).toBe("0");
    expect(formatCount(1176)).toBe("1,176");
    expect(formatCount(99441)).toBe("99,441");
  });

  test("AC-7: formats a day as its long date and exact count", () => {
    expect(formatLongDate("2017-11-24")).toBe("24 November 2017");
    expect(formatLongDate("2018-01-01")).toBe("1 January 2018");
    expect(formatDayLine({ date: "2017-11-24", orders: 1176 })).toBe("24 November 2017: 1,176 orders");
  });

  test("S1: requests the default period from the relative URL without query parameters", async () => {
    const fetchMock = stubFetch(jsonResponse(200, volume({ is_default_period: true })));

    const result = await fetchOrderVolume();

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/orders/volume");
    expect(result.is_default_period).toBe(true);
  });

  test("BR2: sends start and end as query parameters and passes the abort signal", async () => {
    const fetchMock = stubFetch(jsonResponse(200, volume()));
    const controller = new AbortController();

    const result = await fetchOrderVolume({ start: "2017-11-23", end: "2017-11-25" }, controller.signal);

    expect(fetchMock.mock.calls[0][0]).toBe("/api/orders/volume?start=2017-11-23&end=2017-11-25");
    expect(fetchMock.mock.calls[0][1]?.signal).toBe(controller.signal);
    expect(result.total).toBe(1_643);
  });

  test("BR2: maps 422 PERIOD_START_AFTER_END to the start-after-end error", async () => {
    stubFetch(
      jsonResponse(422, {
        detail: { code: "PERIOD_START_AFTER_END", message: "The start date must be on or before the end date." },
      }),
    );

    expect(await errorKind(fetchOrderVolume({ start: "2018-08-28", end: "2018-08-01" }))).toBe("start-after-end");
  });

  test("unavailable: maps 503, other 5xx, other 422 codes, bad bodies and network failures to unavailable", async () => {
    const failures: Array<Response | Error> = [
      jsonResponse(503, { detail: { code: "ORDER_DATA_UNAVAILABLE", message: "Order volumes are not available right now." } }),
      jsonResponse(503, { detail: "Olist database not found. Run `npm run data:import` first." }),
      jsonResponse(500, { detail: "Internal Server Error" }),
      jsonResponse(422, { detail: { code: "PERIOD_INCOMPLETE", message: "start and end must be given together." } }),
      jsonResponse(422, { detail: [{ loc: ["query", "start"], msg: "Input should be a valid date" }] }),
      new Response("not json", { status: 200 }),
      new TypeError("Failed to fetch"),
    ];
    stubFetch(...failures);

    for (let i = 0; i < failures.length; i++) {
      expect(await errorKind(fetchOrderVolume())).toBe("unavailable");
    }
  });

  test("BR2: an aborted request is rethrown as an abort, not as unavailable", async () => {
    stubFetch(new DOMException("The operation was aborted.", "AbortError"));

    await expect(fetchOrderVolume()).rejects.toMatchObject({ name: "AbortError" });
  });
});

// --- T6: PeriodFields -------------------------------------------------------------------

const START_AFTER_END = "The start date must be on or before the end date.";

function renderPeriodFields(rejected = false) {
  const fetchMock = stubFetch();
  const onChange = vi.fn();
  const view = render(
    <PeriodFields period={{ start: "2018-08-01", end: "2018-08-28" }} rejected={rejected} onChange={onChange} />,
  );
  return { fetchMock, onChange, view };
}

const startField = () => screen.getByLabelText("Start date") as HTMLInputElement;
const endField = () => screen.getByLabelText("End date") as HTMLInputElement;

describe("PeriodFields", () => {
  test("BR2: shows labelled start and end date fields filled from the period", () => {
    renderPeriodFields();

    expect(startField().type).toBe("date");
    expect(startField().value).toBe("2018-08-01");
    expect(endField().type).toBe("date");
    expect(endField().value).toBe("2018-08-28");
    expect(screen.queryByText(START_AFTER_END)).toBeNull();
  });

  test("BR2: a valid change reports the new period", () => {
    const { onChange } = renderPeriodFields();

    fireEvent.change(startField(), { target: { value: "2018-08-10" } });

    expect(onChange).toHaveBeenCalledTimes(1);
    expect(onChange).toHaveBeenCalledWith({ start: "2018-08-10", end: "2018-08-28" });
  });

  test("BR2: a single-day period is valid", () => {
    const { onChange } = renderPeriodFields();

    fireEvent.change(endField(), { target: { value: "2018-08-01" } });

    expect(onChange).toHaveBeenCalledWith({ start: "2018-08-01", end: "2018-08-01" });
    expect(screen.queryByText(START_AFTER_END)).toBeNull();
  });

  test("BR2: start after end shows the message and sends no request", () => {
    const { fetchMock, onChange } = renderPeriodFields();

    fireEvent.change(startField(), { target: { value: "2018-09-01" } });

    expect(screen.getByRole("alert").textContent).toBe(START_AFTER_END);
    expect(startField().getAttribute("aria-invalid")).toBe("true");
    expect(endField().getAttribute("aria-invalid")).toBe("true");
    expect(onChange).not.toHaveBeenCalled();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  test("BR2: correcting the dates clears the message and reports the period", () => {
    const { onChange } = renderPeriodFields();

    fireEvent.change(startField(), { target: { value: "2018-09-01" } });
    fireEvent.change(endField(), { target: { value: "2018-09-30" } });

    expect(screen.queryByText(START_AFTER_END)).toBeNull();
    expect(onChange).toHaveBeenCalledTimes(1);
    expect(onChange).toHaveBeenCalledWith({ start: "2018-09-01", end: "2018-09-30" });
  });

  test("BR2: an emptied field sends nothing", () => {
    const { onChange } = renderPeriodFields();

    fireEvent.change(endField(), { target: { value: "" } });

    expect(onChange).not.toHaveBeenCalled();
    expect(screen.queryByText(START_AFTER_END)).toBeNull();
  });

  test("BR2: shows the message when the API rejected the period", () => {
    renderPeriodFields(true);

    expect(screen.getByRole("alert").textContent).toBe(START_AFTER_END);
  });

  test("BR2: follows a new period from the response", () => {
    const { view, onChange } = renderPeriodFields();

    view.rerender(<PeriodFields period={{ start: "2018-09-20", end: "2018-10-17" }} rejected={false} onChange={onChange} />);

    expect(startField().value).toBe("2018-09-20");
    expect(endField().value).toBe("2018-10-17");
    expect(onChange).not.toHaveBeenCalled();
  });
});

// --- T7: DailyOrdersChart ---------------------------------------------------------------

const DAY_23 = "23 November 2017: 467 orders";
const DAY_24 = "24 November 2017: 1,176 orders";
const DAY_25 = "25 November 2017: 0 orders";

const bars = () => screen.getAllByRole("button");
const barHeight = (bar: HTMLElement) => Number(bar.querySelector("[data-bar]")?.getAttribute("height"));
const liveRegion = (container: HTMLElement) => container.querySelector('[aria-live="polite"]') as HTMLElement;

describe("DailyOrdersChart", () => {
  test("AC-3: draws one bar per day, including days with no orders, in date order", () => {
    render(<DailyOrdersChart daily={volume().daily} />);

    expect(bars().map((bar) => bar.getAttribute("aria-label"))).toEqual([DAY_23, DAY_24, DAY_25]);
    // Scaled to the largest value: the busiest day is full height, the empty day has no height.
    const [low, high, empty] = bars().map(barHeight);
    expect(high).toBeGreaterThan(low);
    expect(low).toBeGreaterThan(0);
    expect(empty).toBe(0);
  });

  test("AC-3: a period without orders still draws one empty bar per day", () => {
    const daily = ["2030-01-01", "2030-01-02", "2030-01-03", "2030-01-04"].map((date) => ({ date, orders: 0 }));

    render(<DailyOrdersChart daily={daily} />);

    expect(bars()).toHaveLength(4);
    expect(bars().map(barHeight)).toEqual([0, 0, 0, 0]);
    expect(bars()[0].getAttribute("aria-label")).toBe("1 January 2030: 0 orders");
  });

  test("AC-7: selecting a day by click shows its date and exact count", () => {
    const { container } = render(<DailyOrdersChart daily={volume().daily} />);
    expect(liveRegion(container).textContent).toBe("");

    fireEvent.click(screen.getByRole("button", { name: DAY_24 }));

    expect(liveRegion(container).textContent).toBe(DAY_24);
    expect(screen.getByRole("button", { name: DAY_24 }).getAttribute("aria-pressed")).toBe("true");
    expect(screen.getByRole("button", { name: DAY_23 }).getAttribute("aria-pressed")).toBe("false");
  });

  test("AC-7: selecting a day by keyboard: Tab to the chart, arrows between days, Enter or Space", () => {
    const { container } = render(<DailyOrdersChart daily={volume().daily} />);
    // Only one bar is in the Tab order, so Tab reaches the chart once.
    const tabbable = bars().filter((bar) => bar.getAttribute("tabindex") === "0");
    expect(tabbable).toHaveLength(1);
    tabbable[0].focus();
    expect(document.activeElement?.getAttribute("aria-label")).toBe(DAY_23);

    fireEvent.keyDown(document.activeElement!, { key: "ArrowLeft" });
    expect(document.activeElement?.getAttribute("aria-label")).toBe(DAY_23);
    fireEvent.keyDown(document.activeElement!, { key: "ArrowRight" });
    expect(document.activeElement?.getAttribute("aria-label")).toBe(DAY_24);
    expect(liveRegion(container).textContent).toBe("");

    fireEvent.keyDown(document.activeElement!, { key: "Enter" });
    expect(liveRegion(container).textContent).toBe(DAY_24);

    fireEvent.keyDown(document.activeElement!, { key: "ArrowRight" });
    fireEvent.keyDown(document.activeElement!, { key: "ArrowRight" });
    expect(document.activeElement?.getAttribute("aria-label")).toBe(DAY_25);
    fireEvent.keyDown(document.activeElement!, { key: " " });
    expect(liveRegion(container).textContent).toBe(DAY_25);
    expect(bars().filter((bar) => bar.getAttribute("tabindex") === "0").map((bar) => bar.getAttribute("aria-label"))).toEqual([DAY_25]);
  });

  test("AC-7: a new period drops a selected day that is not in it", () => {
    const { container, rerender } = render(<DailyOrdersChart daily={volume().daily} />);
    fireEvent.click(screen.getByRole("button", { name: DAY_24 }));

    rerender(<DailyOrdersChart daily={[{ date: "2018-08-01", orders: 5 }]} />);

    expect(liveRegion(container).textContent).toBe("");
    expect(bars()).toHaveLength(1);
    expect(bars()[0].getAttribute("tabindex")).toBe("0");
  });
});

// --- T8: OrderVolume --------------------------------------------------------------------

const UNAVAILABLE = "Order volumes are not available right now.";

function deferred() {
  let resolve!: (response: Response) => void;
  const promise = new Promise<Response>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

/** The value shown under a figure's label, e.g. figure("Orders placed") → "1,643". */
function figure(label: string): string | null | undefined {
  return screen.getByText(label).nextElementSibling?.textContent;
}

function section(container: HTMLElement): HTMLElement {
  return container.querySelector("section") as HTMLElement;
}

async function renderLoaded(...responses: Array<Response | Error | DOMException>) {
  const fetchMock = stubFetch(...responses);
  const view = render(<OrderVolumeSection />);
  await waitFor(() => expect(section(view.container).getAttribute("aria-busy")).toBe("false"));
  return { fetchMock, ...view };
}

describe("OrderVolume", () => {
  test("loading: marks the section busy on first load, with empty figures and no loading text", async () => {
    const pending = deferred();
    vi.stubGlobal("fetch", vi.fn<typeof fetch>(() => pending.promise));

    const { container } = render(<OrderVolumeSection />);

    expect(section(container).getAttribute("aria-busy")).toBe("true");
    expect(figure("Orders placed")).toBe("");
    expect(section(container).textContent).not.toMatch(/load/i);
    await act(async () => pending.resolve(jsonResponse(200, volume())));
    expect(section(container).getAttribute("aria-busy")).toBe("false");
  });

  test("AC-1: shows the total orders placed in the period", async () => {
    const { fetchMock } = await renderLoaded(jsonResponse(200, volume({ is_default_period: true })));

    expect(fetchMock.mock.calls[0][0]).toBe("/api/orders/volume");
    expect(figure("Orders placed")).toBe("1,643");
    expect((screen.getByLabelText("Start date") as HTMLInputElement).value).toBe("2017-11-23");
    expect((screen.getByLabelText("End date") as HTMLInputElement).value).toBe("2017-11-25");
    expect(screen.getAllByRole("button")).toHaveLength(3);
  });

  test("AC-1: a period without orders shows a total of 0", async () => {
    await renderLoaded(jsonResponse(200, volume({
      total: 0,
      previous_total: 0,
      change_percent: null,
      daily: volume().daily.map((day) => ({ ...day, orders: 0 })),
    })));

    expect(figure("Orders placed")).toBe("0");
  });

  test("the daily average and the busiest day sit beside the total", async () => {
    await renderLoaded(jsonResponse(200, volume()));
    // 1,643 orders over 3 days; the busiest is 24 November with 1,176.
    expect(figure("Daily average")).toBe("548");
    expect(figure("Busiest day")).toBe("1,176 24 Nov 2017");
  });

  test("with no orders: an average of 0 and no busiest day", async () => {
    await renderLoaded(jsonResponse(200, volume({
      total: 0,
      previous_total: 0,
      change_percent: null,
      daily: volume().daily.map((day) => ({ ...day, orders: 0 })),
    })));
    expect(figure("Daily average")).toBe("0");
    expect(figure("Busiest day")).toBe("None");
  });

  test("the daily figures are not shown before the first answer", () => {
    vi.stubGlobal("fetch", vi.fn<typeof fetch>(() => new Promise<Response>(() => {})));
    render(<OrderVolumeSection />);
    expect(screen.queryByText("Daily average")).toBeNull();
    expect(screen.queryByText("Busiest day")).toBeNull();
  });

  test("the change from the previous period is not shown", async () => {
    const { container } = await renderLoaded(jsonResponse(200, volume({ change_percent: 64.3 })));
    expect(screen.queryByText("Change from previous period")).toBeNull();
    expect(section(container).textContent).not.toContain("%");
    cleanup();

    await renderLoaded(jsonResponse(200, volume({ previous_total: 0, change_percent: null })));
    expect(screen.queryByText("No earlier orders to compare")).toBeNull();
  });

  test("unavailable: 503 or network failure shows only the unavailable message", async () => {
    const failures = [
      jsonResponse(503, { detail: { code: "ORDER_DATA_UNAVAILABLE", message: UNAVAILABLE } }),
      new TypeError("Failed to fetch"),
    ];
    for (const failure of failures) {
      const { container } = await renderLoaded(failure);

      expect(section(container).textContent).toBe(UNAVAILABLE);
      expect(screen.getByRole("alert").textContent).toBe(UNAVAILABLE);
      expect(screen.queryByLabelText("Start date")).toBeNull();
      expect(screen.queryAllByRole("button")).toHaveLength(0);
      cleanup();
    }
  });

  test("loading: marks the section busy and keeps the last figures while a new period loads", async () => {
    const pending = deferred();
    const fetchMock = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(jsonResponse(200, volume()))
      .mockImplementationOnce(() => pending.promise);
    vi.stubGlobal("fetch", fetchMock);
    const { container } = render(<OrderVolumeSection />);
    await waitFor(() => expect(figure("Orders placed")).toBe("1,643"));

    fireEvent.change(screen.getByLabelText("Start date"), { target: { value: "2017-11-24" } });

    expect(fetchMock.mock.calls[1][0]).toBe("/api/orders/volume?start=2017-11-24&end=2017-11-25");
    expect(section(container).getAttribute("aria-busy")).toBe("true");
    expect(figure("Orders placed")).toBe("1,643");
    expect(section(container).querySelector("[data-dimmed]")).not.toBeNull();

    const next = volume({
      period: { start: "2017-11-24", end: "2017-11-25", days: 2 },
      total: 1_176,
      daily: volume().daily.slice(1),
    });
    await act(async () => pending.resolve(jsonResponse(200, next)));
    expect(section(container).getAttribute("aria-busy")).toBe("false");
    expect(figure("Orders placed")).toBe("1,176");
    expect(section(container).querySelector("[data-dimmed]")).toBeNull();
  });

  test("BR2: an older answer never replaces a newer one", async () => {
    const older = deferred();
    const newer = deferred();
    const fetchMock = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(jsonResponse(200, volume()))
      .mockImplementationOnce(() => older.promise)
      .mockImplementationOnce(() => newer.promise);
    vi.stubGlobal("fetch", fetchMock);
    render(<OrderVolumeSection />);
    await waitFor(() => expect(figure("Orders placed")).toBe("1,643"));

    fireEvent.change(screen.getByLabelText("Start date"), { target: { value: "2017-11-24" } });
    fireEvent.change(screen.getByLabelText("Start date"), { target: { value: "2017-11-25" } });
    expect(fetchMock.mock.calls[1][1]?.signal?.aborted).toBe(true);

    await act(async () => newer.resolve(jsonResponse(200, volume({ total: 0 }))));
    await act(async () => older.resolve(jsonResponse(200, volume({ total: 1_176 }))));

    expect(figure("Orders placed")).toBe("0");
  });

  test("BR2: the API's PERIOD_START_AFTER_END shows the message and keeps the last figures", async () => {
    const fetchMock = stubFetch(
      jsonResponse(200, volume()),
      jsonResponse(422, { detail: { code: "PERIOD_START_AFTER_END", message: START_AFTER_END } }),
    );
    const { container } = render(<OrderVolumeSection />);
    await waitFor(() => expect(figure("Orders placed")).toBe("1,643"));

    fireEvent.change(screen.getByLabelText("End date"), { target: { value: "2017-11-30" } });

    await waitFor(() => expect(screen.getByRole("alert").textContent).toBe(START_AFTER_END));
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(section(container).getAttribute("aria-busy")).toBe("false");
    expect(figure("Orders placed")).toBe("1,643");
  });
});

// --- T9: OverviewPage and App -----------------------------------------------------------

describe("OverviewPage", () => {
  test("BR1: the overview page shows the order-volume section below the Supply Chain heading", async () => {
    // The other overview sections ask too; only the order volumes are answered.
    const fetchMock = vi.fn<typeof fetch>((input) => {
      const url = String(input);
      if (url === "/api/orders/volume") return Promise.resolve(jsonResponse(200, volume({ is_default_period: true, total: 99 })));
      if (url.startsWith("/api/orders/volume?")) return Promise.resolve(jsonResponse(200, volume()));
      return new Promise<Response>(() => {});
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<App />);

    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Supply Chain");
    await waitFor(() => expect(figure("Orders placed")).toBe("1,643"));
    // First the latest order date, then the 3 months up to it; the first answer is never shown.
    const volumeCalls = fetchMock.mock.calls.map(([url]) => String(url)).filter((url) => url.startsWith("/api/orders/volume"));
    expect(volumeCalls).toEqual(["/api/orders/volume", "/api/orders/volume?start=2018-07-17&end=2018-10-17"]);
    // Count only the section's own controls (the chart's day bars), not the page layout's
    // buttons such as Menu (OV-01 plan §18 row 2).
    const orderVolume = screen.getByText("Orders placed").closest("section") as HTMLElement;
    expect(within(orderVolume).getAllByRole("button")).toHaveLength(3);
  });
});

// --- the overview's default period and the chart's legend, axes and hover note ----------

describe("quick-range helpers", () => {
  test("daysEndingOn counts the end day in", () => {
    expect(daysEndingOn("2026-10-17", 28)).toEqual({ start: "2026-09-20", end: "2026-10-17" });
    expect(daysEndingOn("2026-03-01", 2)).toEqual({ start: "2026-02-28", end: "2026-03-01" });
  });

  test("monthsEndingOn follows the 3-month rule for any number of months", () => {
    expect(monthsEndingOn("2026-10-17", 6)).toEqual({ start: "2026-04-17", end: "2026-10-17" });
    expect(monthsEndingOn("2026-10-17", 12)).toEqual({ start: "2025-10-17", end: "2026-10-17" });
    expect(monthsEndingOn("2026-08-31", 6)).toEqual({ start: "2026-02-28", end: "2026-08-31" });
  });

  test("daysInPeriod includes both ends", () => {
    expect(daysInPeriod({ start: "2026-07-17", end: "2026-10-17" })).toBe(93);
    expect(daysInPeriod({ start: "2026-10-17", end: "2026-10-17" })).toBe(1);
  });
});

describe("threeMonthsEndingOn", () => {
  test("ends on the latest order date and starts on the same day 3 months earlier", () => {
    expect(threeMonthsEndingOn("2026-10-17")).toEqual({ start: "2026-07-17", end: "2026-10-17" });
    expect(threeMonthsEndingOn("2026-02-10")).toEqual({ start: "2025-11-10", end: "2026-02-10" });
  });

  test("a day the earlier month does not have becomes that month's last day", () => {
    expect(threeMonthsEndingOn("2026-05-31")).toEqual({ start: "2026-02-28", end: "2026-05-31" });
    expect(threeMonthsEndingOn("2028-05-31")).toEqual({ start: "2028-02-29", end: "2028-05-31" });
    expect(threeMonthsEndingOn("2026-12-31")).toEqual({ start: "2026-09-30", end: "2026-12-31" });
  });
});

describe("DailyOrdersChart", () => {
  const DAYS = [
    { date: "2017-11-23", orders: 467 },
    { date: "2017-11-24", orders: 1_176 },
    { date: "2017-11-25", orders: 0 },
  ];

  test("has a legend whose colours are the bars' colours", () => {
    const { container } = render(<DailyOrdersChart daily={DAYS} />);
    const legend = within(screen.getByRole("list", { name: "Legend" }));
    expect(legend.getAllByRole("listitem").map((item) => item.textContent)).toEqual([
      "Orders placed per day",
      "Selected day (click a bar)",
    ]);
    expect(container.querySelector(".chart__swatch--bar")).not.toBeNull();
    expect(container.querySelector(".chart__swatch--selected")).not.toBeNull();
    // The swatches and the bars use the same theme colours (styles/app.css).
    expect(container.querySelector("[data-bar].chart__bar")).not.toBeNull();
  });

  test("labels the axes with the period and the number of orders", () => {
    const { container } = render(<DailyOrdersChart daily={DAYS} />);
    expect(screen.getByText("Order date, 23 November 2017 to 25 November 2017")).toBeTruthy();
    expect(container.querySelector(".chart__y-title")?.textContent).toBe("Number of orders");
    const ticks = [...container.querySelectorAll(".chart__y-tick")].map((tick) => tick.textContent);
    expect(ticks).toEqual(["0", "500", "1,000", "1,500"]);
  });

  test("on hover shows the day and its exact order count, and hides it on leaving", () => {
    const { container } = render(<DailyOrdersChart daily={DAYS} />);
    const bar = screen.getByRole("button", { name: "24 November 2017: 1,176 orders" });
    fireEvent.mouseEnter(bar);
    expect(container.querySelector(".chart__tooltip")?.textContent).toBe("24 November 2017: 1,176 orders");
    fireEvent.mouseLeave(container.querySelector(".chart__plot") as Element);
    expect(container.querySelector(".chart__tooltip")).toBeNull();
  });

  test("a period over 4 months gets month ticks, the first and each January with the year", () => {
    const days = (length: number) =>
      Array.from({ length }, (_, index) => ({
        date: new Date(Date.UTC(2025, 10, 15 + index)).toISOString().slice(0, 10),
        orders: index,
      }));
    expect(dateTicks(days(150)).map((tick) => tick.label)).toEqual(["Dec 2025", "Jan 2026", "Feb", "Mar", "Apr"]);
    // 3 months: about 7 day labels, two weeks apart.
    const short = dateTicks(days(92));
    expect(short.map((tick) => tick.index)).toEqual([0, 14, 28, 42, 56, 70, 84]);
    expect(short[0].label).toBe("15 Nov");
    expect(countTicks(0)).toEqual([0]);
  });
});
