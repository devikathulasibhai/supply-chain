import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import {
  fetchOrderVolume,
  formatChange,
  formatCount,
  formatDayLine,
  formatLongDate,
  OrderVolumeError,
  type OrderVolume,
} from "../src/features/orders/api.ts";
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
