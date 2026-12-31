// OV-03: delivery performance (spec tasks/work/OV-03/spec.md §6, plan §9).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import {
  DeliveryPerformanceError,
  fetchDeliveryPerformance,
  formatRate,
  type DeliveryPerformance,
} from "../src/features/orders/api.ts";
import DeliveryPerformanceSection from "../src/features/orders/DeliveryPerformance.tsx";
import OverviewPage from "../src/pages/OverviewPage.tsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// --- fixtures ---------------------------------------------------------------------------

/** Intent §13 case 4: 2018-08-01 to 2018-08-28 on today's data (spec §6.1 example). */
function delivery(overrides: Partial<DeliveryPerformance> = {}): DeliveryPerformance {
  return {
    period: { start: "2018-08-01", end: "2018-08-28", days: 28 },
    is_default_period: false,
    latest_order_date: "2018-10-17",
    delivered: { on_time: 5_947, late: 393, on_time_rate: 93.80126182965299 },
    open: { reference_date: "2018-10-17", overdue: 4, no_outcome: 1_733, no_outcome_after_days: 45 },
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
    if (error instanceof DeliveryPerformanceError) return error.kind;
    throw error;
  }
  throw new Error("expected the request to fail");
}

// --- T4: api.ts -------------------------------------------------------------------------

describe("api", () => {
  test("api: requests the default period with no query, and an explicit period with start and end", async () => {
    const fetchMock = stubFetch(
      jsonResponse(200, delivery({ is_default_period: true })),
      jsonResponse(200, delivery()),
    );

    expect((await fetchDeliveryPerformance()).is_default_period).toBe(true);
    expect((await fetchDeliveryPerformance({ start: "2018-08-01", end: "2018-08-28" })).delivered.on_time).toBe(5_947);

    expect(fetchMock.mock.calls[0][0]).toBe("/api/orders/delivery");
    expect(fetchMock.mock.calls[1][0]).toBe("/api/orders/delivery?start=2018-08-01&end=2018-08-28");
  });

  test("api: passes the abort signal to fetch", async () => {
    const fetchMock = stubFetch(jsonResponse(200, delivery()));
    const controller = new AbortController();

    await fetchDeliveryPerformance(undefined, controller.signal);

    expect(fetchMock.mock.calls[0][1]).toEqual({ signal: controller.signal });
  });

  test("api: returns the body unchanged, a null rate included", async () => {
    const body = delivery({ delivered: { on_time: 0, late: 0, on_time_rate: null } });
    stubFetch(jsonResponse(200, body));

    expect(await fetchDeliveryPerformance()).toEqual(body);
  });

  test("AC-29 api: non-2xx, network and JSON failures map to unavailable", async () => {
    stubFetch(
      jsonResponse(503, { detail: { code: "ORDER_DATA_UNAVAILABLE", message: "x" } }),
      jsonResponse(503, { detail: "Database not available" }),
      jsonResponse(500, {}),
      jsonResponse(422, { detail: { code: "PERIOD_START_AFTER_END", message: "x" } }),
      jsonResponse(404, { detail: "Not Found" }),
      new TypeError("Failed to fetch"),
      new Response("not json", { status: 200 }),
    );

    for (let call = 0; call < 7; call += 1) {
      expect(await errorKind(fetchDeliveryPerformance())).toBe("unavailable");
    }
  });

  test("AC-29 api: a wrong-shape body maps to unavailable (plan A6)", async () => {
    const { delivered: _delivered, ...noDelivered } = delivery();
    const { open: _open, ...noOpen } = delivery();
    const stagesBody = {
      period: { start: "2018-08-01", end: "2018-08-28", days: 28 },
      total: 6_493,
      stages: [],
    };
    stubFetch(
      jsonResponse(200, noDelivered),
      jsonResponse(200, noOpen),
      jsonResponse(200, { ...delivery(), delivered: null }),
      jsonResponse(200, { ...delivery(), open: 4 }),
      jsonResponse(200, stagesBody),
      jsonResponse(200, null),
      jsonResponse(200, []),
    );

    for (let call = 0; call < 7; call += 1) {
      expect(await errorKind(fetchDeliveryPerformance())).toBe("unavailable");
    }
  });

  test("AC-29 api: a fetch that resolves to nothing maps to unavailable", async () => {
    stubFetch();

    expect(await errorKind(fetchDeliveryPerformance())).toBe("unavailable");
  });

  test("AC-29 api: an abort is rethrown unchanged, not mapped", async () => {
    const abort = new DOMException("The operation was aborted.", "AbortError");
    stubFetch(abort);

    await expect(fetchDeliveryPerformance()).rejects.toBe(abort);
  });

  test("AC-22 api: formatRate rounds half away from zero", () => {
    expect(formatRate(200 / 3)).toBe("67%");
    expect(formatRate(93.80126182965299)).toBe("94%");
    expect(formatRate(92.5)).toBe("93%");
    expect(formatRate(92.49)).toBe("92%");
    expect(formatRate(0)).toBe("0%");
    expect(formatRate(100)).toBe("100%");
  });
});

// --- T5: DeliveryPerformance ------------------------------------------------------------

const HEADING = "Delivery performance";
const UNAVAILABLE = "Delivery performance is not available right now.";
const OVERDUE_NOTE = "Overdue includes every open order past its promised date, whatever the period.";
const NO_OUTCOME_NOTE =
  "No outcome recorded: open orders more than 45 days past their promised date. Olist has no later record of them.";

/** The group with this sub-heading. */
function group(name: string): HTMLElement {
  return screen.getByRole("group", { name });
}

/** A group's figures as [name, value] pairs, in the order they are shown. */
function figures(name: string): Array<[string, string]> {
  const list = group(name).querySelector("dl")!;
  return [...list.querySelectorAll("dt")].map((dt) => [dt.textContent ?? "", dt.nextElementSibling?.textContent ?? ""]);
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => (resolve = done));
  return { promise, resolve };
}

describe("DeliveryPerformance section", () => {
  test("AC-21 section: shows On time, Late and Overdue with their counts", async () => {
    stubFetch(jsonResponse(200, delivery()));

    render(<DeliveryPerformanceSection />);

    await waitFor(() => expect(figures("Delivered orders")[0]).toEqual(["On time", "5,947"]));
    expect(screen.getByRole("heading", { name: HEADING })).toBeTruthy();
    expect(figures("Delivered orders")[1]).toEqual(["Late", "393"]);
    expect(figures("Open orders")[0]).toEqual(["Overdue", "4"]);
  });

  test("AC-22 section: shows the rate as a whole percentage", async () => {
    stubFetch(jsonResponse(200, delivery()));

    render(<DeliveryPerformanceSection />);

    await waitFor(() => expect(figures("Delivered orders")[2]).toEqual(["On-time rate", "94%"]));
  });

  test("AC-24 section: the open group is a separate box with its own heading; every figure is a text name and value", async () => {
    stubFetch(jsonResponse(200, delivery()));

    render(<DeliveryPerformanceSection />);

    await waitFor(() => expect(figures("Open orders")).toHaveLength(2));
    const delivered = group("Delivered orders");
    const open = group("Open orders");
    expect(delivered.contains(open)).toBe(false);
    expect(open.contains(delivered)).toBe(false);
    expect(within(delivered).getByRole("heading", { name: "Delivered orders" })).toBeTruthy();
    expect(within(open).getByRole("heading", { name: "Open orders" })).toBeTruthy();
    expect(figures("Delivered orders")).toEqual([
      ["On time", "5,947"],
      ["Late", "393"],
      ["On-time rate", "94%"],
    ]);
    expect(figures("Open orders")).toEqual([
      ["Overdue", "4"],
      ["No outcome recorded", "1,733"],
    ]);
    // No colour or icon carries meaning: no images or SVG, and no inline colour.
    expect(document.querySelectorAll("svg, img, [style*='color']")).toHaveLength(0);
  });

  test("AC-25 section: the statement that overdue ignores the period is shown", async () => {
    stubFetch(jsonResponse(200, delivery()));

    render(<DeliveryPerformanceSection />);

    expect(within(await screen.findByRole("group", { name: "Open orders" })).getByText(OVERDUE_NOTE)).toBeTruthy();
  });

  test("AC-26 section: 'No deliveries yet', never 0%", async () => {
    stubFetch(jsonResponse(200, delivery({ is_default_period: true, delivered: { on_time: 0, late: 0, on_time_rate: null } })));

    render(<DeliveryPerformanceSection />);

    await waitFor(() =>
      expect(figures("Delivered orders")).toEqual([
        ["On time", "0"],
        ["Late", "0"],
        ["On-time rate", "No deliveries yet"],
      ]),
    );
    expect(screen.queryByText("0%")).toBeNull();
    expect(figures("Open orders")).toEqual([
      ["Overdue", "4"],
      ["No outcome recorded", "1,733"],
    ]);
  });

  test("AC-27 section: 'No outcome recorded' with its explanation, not added to Overdue", async () => {
    stubFetch(jsonResponse(200, delivery()));

    render(<DeliveryPerformanceSection />);

    await waitFor(() => expect(figures("Open orders")[1]).toEqual(["No outcome recorded", "1,733"]));
    expect(figures("Open orders")[0]).toEqual(["Overdue", "4"]);
    expect(within(group("Open orders")).getByText(NO_OUTCOME_NOTE)).toBeTruthy();
  });

  test("AC-27 section: the explanation takes its limit from no_outcome_after_days", async () => {
    stubFetch(jsonResponse(200, delivery({ open: { ...delivery().open, no_outcome_after_days: 60 } })));

    render(<DeliveryPerformanceSection />);

    expect(await screen.findByText(NO_OUTCOME_NOTE.replace("45", "60"))).toBeTruthy();
  });

  test.each([
    ["503", () => jsonResponse(503, { detail: { code: "ORDER_DATA_UNAVAILABLE", message: "Order volumes are not available right now." } })],
    ["500", () => jsonResponse(500, {})],
    ["a network failure", () => new TypeError("Failed to fetch")],
    ["a wrong-shape body", () => jsonResponse(200, { total: 1, stages: [] })],
  ])("AC-29 section: %s shows only the unavailable message, no figures", async (_label, failure) => {
    stubFetch(failure());

    const { container } = render(<DeliveryPerformanceSection />);

    expect((await screen.findByRole("alert")).textContent).toBe(UNAVAILABLE);
    expect(container.querySelector("dl")).toBeNull();
    expect(screen.queryByText(OVERDUE_NOTE)).toBeNull();
    expect(screen.queryByText("Order volumes are not available right now.")).toBeNull();
    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("false");
  });

  test("section: figures are plain text, nothing focusable; clicking a figure changes nothing", async () => {
    const fetchMock = stubFetch(jsonResponse(200, delivery()));

    const { container } = render(<DeliveryPerformanceSection />);
    await waitFor(() => expect(figures("Open orders")).toHaveLength(2));
    const section = container.querySelector("section")!;
    const before = section.innerHTML;

    expect(within(section).queryAllByRole("button")).toHaveLength(0);
    expect(within(section).queryAllByRole("link")).toHaveLength(0);
    expect(section.querySelectorAll("a, button, input, select, textarea, [tabindex], [onclick]")).toHaveLength(0);
    for (const name of ["On time", "Late", "On-time rate", "Overdue", "No outcome recorded"]) {
      fireEvent.click(screen.getByText(name));
      fireEvent.keyDown(screen.getByText(name), { key: "Enter" });
    }
    expect(section.innerHTML).toBe(before);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  test("section: loading marks busy with empty placeholders, then shows the figures", async () => {
    const pending = deferred<Response>();
    vi.stubGlobal("fetch", vi.fn<typeof fetch>(() => pending.promise));

    const { container } = render(<DeliveryPerformanceSection />);

    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("true");
    expect(figures("Delivered orders").map(([, value]) => value)).toEqual(["", "", ""]);
    expect(figures("Open orders").map(([, value]) => value)).toEqual(["", ""]);
    expect(screen.queryByText(OVERDUE_NOTE)).toBeNull();
    await act(async () => pending.resolve(jsonResponse(200, delivery())));
    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("false");
    expect(figures("Delivered orders")[0][1]).toBe("5,947");
  });

  test("section: loading marks busy and keeps the last figures, dimmed, until the new ones arrive", async () => {
    const next = deferred<Response>();
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValueOnce(jsonResponse(200, delivery())).mockReturnValueOnce(next.promise);
    vi.stubGlobal("fetch", fetchMock);

    const { container, rerender } = render(<DeliveryPerformanceSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);
    await waitFor(() => expect(figures("Delivered orders")[0][1]).toBe("5,947"));

    rerender(<DeliveryPerformanceSection period={{ start: "2018-08-02", end: "2018-08-28" }} />);

    expect(fetchMock.mock.calls[1][0]).toBe("/api/orders/delivery?start=2018-08-02&end=2018-08-28");
    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("true");
    expect(container.querySelector("[data-dimmed]")).not.toBeNull();
    expect(figures("Delivered orders")[0][1]).toBe("5,947");

    await act(async () =>
      next.resolve(jsonResponse(200, delivery({
        period: { start: "2018-08-02", end: "2018-08-28", days: 27 },
        delivered: { on_time: 3, late: 1, on_time_rate: 75 },
      }))),
    );
    expect(figures("Delivered orders")).toEqual([
      ["On time", "3"],
      ["Late", "1"],
      ["On-time rate", "75%"],
    ]);
    expect(container.querySelector("[data-dimmed]")).toBeNull();
  });

  test("section: an older answer never replaces a newer one", async () => {
    const first = deferred<Response>();
    const second = deferred<Response>();
    const fetchMock = vi.fn<typeof fetch>().mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
    vi.stubGlobal("fetch", fetchMock);

    const { rerender } = render(<DeliveryPerformanceSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);
    rerender(<DeliveryPerformanceSection period={{ start: "2017-11-01", end: "2017-11-30" }} />);

    await act(async () =>
      second.resolve(jsonResponse(200, delivery({
        period: { start: "2017-11-01", end: "2017-11-30", days: 30 },
        delivered: { on_time: 1, late: 1, on_time_rate: 50 },
      }))),
    );
    await act(async () => first.resolve(jsonResponse(200, delivery())));

    expect(figures("Delivered orders")[0][1]).toBe("1");
    expect((fetchMock.mock.calls[0][1] as RequestInit).signal!.aborted).toBe(true);
  });

  test("section: the same period sends no new request", async () => {
    const fetchMock = stubFetch(jsonResponse(200, delivery({ is_default_period: true })));

    const { rerender } = render(<DeliveryPerformanceSection />);
    await waitFor(() => expect(figures("Delivered orders")[0][1]).toBe("5,947"));

    // The order-volume section then reports the period it shows: the same default period.
    rerender(<DeliveryPerformanceSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);
    rerender(<DeliveryPerformanceSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/orders/delivery");
  });

  test("section: returning to the shown period while another loads clears the busy state", async () => {
    const pending = deferred<Response>();
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValueOnce(jsonResponse(200, delivery())).mockReturnValueOnce(pending.promise);
    vi.stubGlobal("fetch", fetchMock);

    const { container, rerender } = render(<DeliveryPerformanceSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);
    await waitFor(() => expect(figures("Delivered orders")[0][1]).toBe("5,947"));
    rerender(<DeliveryPerformanceSection period={{ start: "2017-11-01", end: "2017-11-30" }} />);
    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("true");

    rerender(<DeliveryPerformanceSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);

    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("false");
    expect(container.querySelector("[data-dimmed]")).toBeNull();
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect((fetchMock.mock.calls[1][1] as RequestInit).signal!.aborted).toBe(true);
  });

  test("section: after a failure, the same period reported again is requested again", async () => {
    const fetchMock = stubFetch(new TypeError("Failed to fetch"), jsonResponse(200, delivery()));
    const period = { start: "2018-08-01", end: "2018-08-28" };

    const { rerender } = render(<DeliveryPerformanceSection period={period} />);
    await screen.findByRole("alert");

    rerender(<DeliveryPerformanceSection period={{ ...period }} />);

    await waitFor(() => expect(figures("Delivered orders")[0][1]).toBe("5,947"));
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});

// --- T6: OverviewPage --------------------------------------------------------------------

const DEFAULT = { start: "2018-09-20", end: "2018-10-17" };
/** The overview's first period: the 3 months up to the latest order date (2018-10-17). */
const FIRST_QUERY = "?start=2018-07-17&end=2018-10-17";

/**
 * fetch routed by URL: each endpoint answers for the period in its query (or the default).
 * The server's default and the overview's first period (the 3 months) get the same figures.
 */
function routedFetch() {
  const mock = vi.fn<typeof fetch>(async (input) => {
    const url = new URL(String(input), "http://localhost");
    const start = url.searchParams.get("start") ?? DEFAULT.start;
    const end = url.searchParams.get("end") ?? DEFAULT.end;
    const isDefault = !url.searchParams.has("start") || start === "2018-07-17";
    const total = isDefault ? 8 : 6_493;
    const period = { start, end, days: 28 };
    switch (url.pathname) {
      case "/api/orders/volume":
        return jsonResponse(200, {
          period,
          previous_period: { start, end },
          is_default_period: isDefault,
          latest_order_date: "2018-10-17",
          total,
          previous_total: total,
          change_percent: 0,
          daily: [{ date: start, orders: total }],
        });
      case "/api/orders/stages": {
        const counts = isDefault ? [0, 0, 0, 0, 8] : [0, 23, 47, 6_340, 83];
        const keys = ["awaiting_approval", "with_seller", "with_carrier", "delivered", "cancelled"];
        return jsonResponse(200, {
          period,
          is_default_period: isDefault,
          latest_order_date: "2018-10-17",
          total,
          stages: keys.map((stage, index) => ({ stage, orders: counts[index] })),
        });
      }
      case "/api/orders/delivery":
        return jsonResponse(200, delivery({
          period,
          is_default_period: isDefault,
          delivered: isDefault ? { on_time: 0, late: 0, on_time_rate: null } : delivery().delivered,
        }));
      default:
        return jsonResponse(404, { detail: "Not Found" });
    }
  });
  vi.stubGlobal("fetch", mock);
  return mock;
}

const deliveryRequests = (mock: ReturnType<typeof vi.fn>) =>
  mock.mock.calls.map(([input]) => String(input)).filter((url) => url.startsWith("/api/orders/delivery"));

describe("OverviewPage", () => {
  test("BR11 overview: the delivery section is shown below the fulfilment section", async () => {
    routedFetch();

    const { container } = render(<OverviewPage />);

    await waitFor(() => expect(figures("Delivered orders")[2]).toEqual(["On-time rate", "No deliveries yet"]));
    const sections = [...container.querySelectorAll("section")];
    expect(sections).toHaveLength(3);
    expect(within(sections[0]).getByText("Orders placed")).toBeTruthy();
    expect(within(sections[1]).getByRole("heading", { name: "Fulfilment status" })).toBeTruthy();
    expect(within(sections[2]).getByRole("heading", { name: HEADING })).toBeTruthy();
  });

  test("AC-25 overview: changing the period keeps the open figures", async () => {
    const fetchMock = routedFetch();
    render(<OverviewPage />);
    await waitFor(() => expect(figures("Delivered orders")[2]).toEqual(["On-time rate", "No deliveries yet"]));
    // The first period: one request, made once the order-volume section reports it.
    expect(deliveryRequests(fetchMock)).toEqual([`/api/orders/delivery${FIRST_QUERY}`]);
    const openBefore = figures("Open orders");

    fireEvent.change(screen.getByLabelText("Start date"), { target: { value: "2018-08-01" } });

    await waitFor(() => expect(figures("Delivered orders")[0]).toEqual(["On time", "5,947"]));
    expect(deliveryRequests(fetchMock)).toEqual([
      `/api/orders/delivery${FIRST_QUERY}`,
      "/api/orders/delivery?start=2018-08-01&end=2018-10-17",
    ]);
    expect(figures("Open orders")).toEqual(openBefore);
    expect(openBefore).toEqual([
      ["Overdue", "4"],
      ["No outcome recorded", "1,733"],
    ]);
  });

  test("AC-30 overview: an unavailable delivery section leaves the other sections as they are", async () => {
    const routed = routedFetch();
    const mock = vi.fn<typeof fetch>(async (input, init) =>
      String(input).startsWith("/api/orders/delivery") ? jsonResponse(503, { detail: "Database not available" }) : routed(input, init),
    );
    vi.stubGlobal("fetch", mock);

    render(<OverviewPage />);

    expect((await screen.findByRole("alert")).textContent).toBe(UNAVAILABLE);
    expect(await screen.findByRole("heading", { name: "Fulfilment status" })).toBeTruthy();
    expect(screen.getByText("Orders placed")).toBeTruthy();
    expect(screen.getAllByRole("alert")).toHaveLength(1);
  });
});
