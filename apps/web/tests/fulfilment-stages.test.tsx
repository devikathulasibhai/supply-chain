// OV-02: fulfilment stages (spec tasks/work/OV-02/spec.md §6, plan §9).
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import {
  fetchFulfilmentStages,
  FulfilmentStagesError,
  STAGE_LABELS,
  type FulfilmentStages,
  type OrderVolume,
} from "../src/features/orders/api.ts";
import FulfilmentStagesSection from "../src/features/orders/FulfilmentStages.tsx";
import OrderVolumeSection from "../src/features/orders/OrderVolume.tsx";
import OverviewPage from "../src/pages/OverviewPage.tsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

// --- fixtures ---------------------------------------------------------------------------

/** Intent §13 case 3: 2018-08-01 to 2018-08-28 on today's data. */
function stages(overrides: Partial<FulfilmentStages> = {}): FulfilmentStages {
  return {
    period: { start: "2018-08-01", end: "2018-08-28", days: 28 },
    is_default_period: false,
    latest_order_date: "2018-10-17",
    total: 6_493,
    stages: [
      { stage: "awaiting_approval", orders: 0 },
      { stage: "with_seller", orders: 23 },
      { stage: "with_carrier", orders: 47 },
      { stage: "delivered", orders: 6_340 },
      { stage: "cancelled", orders: 83 },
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
    if (error instanceof FulfilmentStagesError) return error.kind;
    throw error;
  }
  throw new Error("expected the request to fail");
}

// --- T4: api.ts -------------------------------------------------------------------------

describe("api", () => {
  test("BR6 api: the stage labels are the five names, in order", () => {
    expect(Object.entries(STAGE_LABELS)).toEqual([
      ["awaiting_approval", "Awaiting approval"],
      ["with_seller", "With seller"],
      ["with_carrier", "With carrier"],
      ["delivered", "Delivered"],
      ["cancelled", "Cancelled"],
    ]);
  });

  test("api: requests the default period with no query, and an explicit period with start and end", async () => {
    const fetchMock = stubFetch(jsonResponse(200, stages({ is_default_period: true })), jsonResponse(200, stages()));

    expect((await fetchFulfilmentStages()).is_default_period).toBe(true);
    expect((await fetchFulfilmentStages({ start: "2018-08-01", end: "2018-08-28" })).total).toBe(6_493);

    expect(fetchMock.mock.calls[0][0]).toBe("/api/orders/stages");
    expect(fetchMock.mock.calls[1][0]).toBe("/api/orders/stages?start=2018-08-01&end=2018-08-28");
  });

  test("api: passes the abort signal to fetch", async () => {
    const fetchMock = stubFetch(jsonResponse(200, stages()));
    const controller = new AbortController();

    await fetchFulfilmentStages(undefined, controller.signal);

    expect(fetchMock.mock.calls[0][1]).toEqual({ signal: controller.signal });
  });

  test("AC-16 api: non-2xx, network and JSON failures map to unavailable", async () => {
    stubFetch(
      jsonResponse(503, { detail: { code: "ORDER_DATA_UNAVAILABLE", message: "x" } }),
      jsonResponse(500, {}),
      jsonResponse(422, { detail: { code: "PERIOD_START_AFTER_END", message: "x" } }),
      new TypeError("Failed to fetch"),
      new Response("not json", { status: 200 }),
    );

    for (let call = 0; call < 5; call += 1) {
      expect(await errorKind(fetchFulfilmentStages())).toBe("unavailable");
    }
  });

  test("AC-16 api: a fetch that resolves to nothing maps to unavailable", async () => {
    // What App-level tests give the section when their stub has no answer for it (plan §12).
    stubFetch();

    expect(await errorKind(fetchFulfilmentStages())).toBe("unavailable");
  });

  test("api: an abort is rethrown unchanged, not mapped", async () => {
    const abort = new DOMException("The operation was aborted.", "AbortError");
    stubFetch(abort);

    await expect(fetchFulfilmentStages()).rejects.toBe(abort);
  });
});

// --- T5: FulfilmentStages ---------------------------------------------------------------

const HEADING = "Fulfilment status";
const UNAVAILABLE = "Fulfilment status is not available right now.";
const NOTE =
  "Olist does not record when an order was cancelled, so cancelled and unavailable orders are counted as Cancelled by their status.";
const NAMES = ["Awaiting approval", "With seller", "With carrier", "Delivered", "Cancelled"];

/** The stages as [name, count] pairs, in the order they are shown. */
function shownStages(): Array<[string, string]> {
  const list = screen.getByRole("heading", { name: HEADING }).closest("section")!.querySelector("dl")!;
  return [...list.querySelectorAll("dt")].map((dt) => [dt.textContent ?? "", dt.nextElementSibling?.textContent ?? ""]);
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => (resolve = done));
  return { promise, resolve };
}

describe("FulfilmentStages section", () => {
  test("AC-9 section: shows each stage's count for the period", async () => {
    stubFetch(jsonResponse(200, stages()));

    render(<FulfilmentStagesSection />);

    await waitFor(() => expect(shownStages()[3]).toEqual(["Delivered", "6,340"]));
    expect(screen.getByRole("heading", { name: HEADING })).toBeTruthy();
  });

  test("AC-12 section: each stage shows its name and count as text, in BR6 order", async () => {
    stubFetch(jsonResponse(200, stages()));

    render(<FulfilmentStagesSection />);

    await waitFor(() =>
      expect(shownStages()).toEqual([
        ["Awaiting approval", "0"],
        ["With seller", "23"],
        ["With carrier", "47"],
        ["Delivered", "6,340"],
        ["Cancelled", "83"],
      ]),
    );
  });

  test("AC-11 section: a stage with no orders shows 0 and is not hidden", async () => {
    // Intent §13 case 2: the default period on today's data.
    const counts = [0, 0, 0, 0, 8];
    stubFetch(
      jsonResponse(200, stages({
        is_default_period: true,
        total: 8,
        stages: stages().stages.map((entry, index) => ({ ...entry, orders: counts[index] })),
      })),
    );

    render(<FulfilmentStagesSection />);

    await waitFor(() => expect(shownStages().map(([, count]) => count)).toEqual(["0", "0", "0", "0", "8"]));
    expect(shownStages().map(([name]) => name)).toEqual(NAMES);
  });

  test("AC-15 section: the cancellation note is shown with the counts", async () => {
    stubFetch(jsonResponse(200, stages()));

    render(<FulfilmentStagesSection />);

    expect(await screen.findByText(NOTE)).toBeTruthy();
  });

  test.each([
    ["503", () => jsonResponse(503, { detail: { code: "ORDER_DATA_UNAVAILABLE", message: "Order volumes are not available right now." } })],
    ["500", () => jsonResponse(500, {})],
    ["a network failure", () => new TypeError("Failed to fetch")],
  ])("AC-16 section: %s shows only the unavailable message", async (_label, failure) => {
    stubFetch(failure());

    const { container } = render(<FulfilmentStagesSection />);

    expect((await screen.findByRole("alert")).textContent).toBe(UNAVAILABLE);
    expect(container.querySelector("dl")).toBeNull();
    expect(screen.queryByText(NOTE)).toBeNull();
    expect(screen.queryByText("Order volumes are not available right now.")).toBeNull();
  });

  test("AC-20 section: no link, button or focusable element; clicking a stage changes nothing", async () => {
    const fetchMock = stubFetch(jsonResponse(200, stages()));

    const { container } = render(<FulfilmentStagesSection />);
    await waitFor(() => expect(shownStages()[1]).toEqual(["With seller", "23"]));
    const section = container.querySelector("section")!;
    const before = section.innerHTML;

    expect(within(section).queryAllByRole("button")).toHaveLength(0);
    expect(within(section).queryAllByRole("link")).toHaveLength(0);
    expect(section.querySelectorAll("a, button, input, select, textarea, [tabindex], [onclick], [role]")).toHaveLength(0);
    for (const name of NAMES) {
      fireEvent.click(screen.getByText(name));
      fireEvent.keyDown(screen.getByText(name), { key: "Enter" });
    }
    expect(section.innerHTML).toBe(before);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  test("section: loading marks the section busy, then shows the counts", async () => {
    const pending = deferred<Response>();
    vi.stubGlobal("fetch", vi.fn<typeof fetch>(() => pending.promise));

    const { container } = render(<FulfilmentStagesSection />);

    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("true");
    expect(shownStages().map(([, count]) => count)).toEqual(["", "", "", "", ""]);
    await act(async () => pending.resolve(jsonResponse(200, stages())));
    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("false");
  });

  test("section: a new period keeps the last counts dimmed and busy until the new ones arrive", async () => {
    const next = deferred<Response>();
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValueOnce(jsonResponse(200, stages())).mockReturnValueOnce(next.promise);
    vi.stubGlobal("fetch", fetchMock);

    const { container, rerender } = render(<FulfilmentStagesSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);
    await waitFor(() => expect(shownStages()[3][1]).toBe("6,340"));

    rerender(<FulfilmentStagesSection period={{ start: "2018-08-02", end: "2018-08-28" }} />);

    expect(fetchMock.mock.calls[1][0]).toBe("/api/orders/stages?start=2018-08-02&end=2018-08-28");
    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("true");
    expect(container.querySelector("[data-dimmed]")).not.toBeNull();
    expect(shownStages()[3][1]).toBe("6,340");

    const counts = [0, 1, 2, 3, 4];
    await act(async () =>
      next.resolve(jsonResponse(200, stages({
        period: { start: "2018-08-02", end: "2018-08-28", days: 27 },
        total: 10,
        stages: stages().stages.map((entry, index) => ({ ...entry, orders: counts[index] })),
      }))),
    );
    expect(shownStages().map(([, count]) => count)).toEqual(["0", "1", "2", "3", "4"]);
    expect(container.querySelector("[data-dimmed]")).toBeNull();
  });

  test("section: an older answer never replaces a newer one", async () => {
    const first = deferred<Response>();
    const second = deferred<Response>();
    const fetchMock = vi.fn<typeof fetch>().mockReturnValueOnce(first.promise).mockReturnValueOnce(second.promise);
    vi.stubGlobal("fetch", fetchMock);

    const { rerender } = render(<FulfilmentStagesSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);
    rerender(<FulfilmentStagesSection period={{ start: "2017-11-01", end: "2017-11-30" }} />);

    const newer = [1, 1, 1, 1, 1];
    await act(async () =>
      second.resolve(jsonResponse(200, stages({
        period: { start: "2017-11-01", end: "2017-11-30", days: 30 },
        total: 5,
        stages: stages().stages.map((entry, index) => ({ ...entry, orders: newer[index] })),
      }))),
    );
    await act(async () => first.resolve(jsonResponse(200, stages())));

    expect(shownStages().map(([, count]) => count)).toEqual(["1", "1", "1", "1", "1"]);
    expect((fetchMock.mock.calls[0][1] as RequestInit).signal!.aborted).toBe(true);
  });

  test("section: the same period sends no new request", async () => {
    const fetchMock = stubFetch(jsonResponse(200, stages({ is_default_period: true })));

    const { rerender } = render(<FulfilmentStagesSection />);
    await waitFor(() => expect(shownStages()[3][1]).toBe("6,340"));

    // The order-volume section then reports the period it shows: the same default period.
    rerender(<FulfilmentStagesSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);
    rerender(<FulfilmentStagesSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/orders/stages");
  });

  test("section: after a failure, a new period is requested again", async () => {
    const fetchMock = stubFetch(new TypeError("Failed to fetch"), jsonResponse(200, stages()));

    const { rerender } = render(<FulfilmentStagesSection />);
    await screen.findByRole("alert");

    rerender(<FulfilmentStagesSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);

    await waitFor(() => expect(shownStages()[3][1]).toBe("6,340"));
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  test("section: returning to the shown period while another loads clears the busy state (plan §18 row 1)", async () => {
    const pending = deferred<Response>();
    const fetchMock = vi.fn<typeof fetch>().mockResolvedValueOnce(jsonResponse(200, stages())).mockReturnValueOnce(pending.promise);
    vi.stubGlobal("fetch", fetchMock);

    const { container, rerender } = render(<FulfilmentStagesSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);
    await waitFor(() => expect(shownStages()[3][1]).toBe("6,340"));
    rerender(<FulfilmentStagesSection period={{ start: "2017-11-01", end: "2017-11-30" }} />);
    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("true");

    rerender(<FulfilmentStagesSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);

    expect(container.querySelector("section")!.getAttribute("aria-busy")).toBe("false");
    expect(container.querySelector("[data-dimmed]")).toBeNull();
    expect(shownStages()[3][1]).toBe("6,340");
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect((fetchMock.mock.calls[1][1] as RequestInit).signal!.aborted).toBe(true);
  });

  test("section: after a failure, the same period reported again is requested again (plan §18 row 2)", async () => {
    const fetchMock = stubFetch(new TypeError("Failed to fetch"), jsonResponse(200, stages()));

    const { rerender } = render(<FulfilmentStagesSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);
    await screen.findByRole("alert");

    // The order-volume section answers again for the same period: a new period object, same dates.
    rerender(<FulfilmentStagesSection period={{ start: "2018-08-01", end: "2018-08-28" }} />);

    await waitFor(() => expect(shownStages()[3][1]).toBe("6,340"));
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });
});

// --- T6: OrderVolume.onPeriodShown and OverviewPage --------------------------------------

/** A minimal order-volume response for a period (spec OV-01 §6.1). */
function volumeFor(start: string, end: string, total: number): OrderVolume {
  return {
    period: { start, end, days: 1 },
    previous_period: { start, end },
    is_default_period: false,
    latest_order_date: "2018-10-17",
    total,
    previous_total: total,
    change_percent: 0,
    daily: [{ date: start, orders: total }],
  };
}

const DEFAULT = { start: "2018-09-20", end: "2018-10-17" };
/** The overview's first period: the 3 months up to the latest order date (2018-10-17). */
const FIRST_PERIOD = { start: "2018-07-17", end: "2018-10-17" };
const FIRST_QUERY = `?start=${FIRST_PERIOD.start}&end=${FIRST_PERIOD.end}`;

/**
 * fetch routed by URL: each endpoint answers for the period in its query (or the default).
 * Any other path, such as OV-03's /api/orders/delivery, gets a 404 (plan §18 row 5).
 */
function routedFetch() {
  const mock = vi.fn<typeof fetch>(async (input) => {
    const url = new URL(String(input), "http://localhost");
    const start = url.searchParams.get("start") ?? DEFAULT.start;
    const end = url.searchParams.get("end") ?? DEFAULT.end;
    const isDefault = !url.searchParams.has("start");
    const total = start === DEFAULT.start || start === FIRST_PERIOD.start ? 8 : 6_493;
    if (url.pathname === "/api/orders/volume") {
      return jsonResponse(200, { ...volumeFor(start, end, total), is_default_period: isDefault });
    }
    if (url.pathname !== "/api/orders/stages") {
      return jsonResponse(404, { detail: "Not Found" });
    }
    const base = total === 8 ? [0, 0, 0, 0, 8] : [0, 23, 47, 6_340, 83];
    return jsonResponse(200, stages({
      period: { start, end, days: 28 },
      is_default_period: isDefault,
      total,
      stages: stages().stages.map((entry, index) => ({ ...entry, orders: base[index] })),
    }));
  });
  vi.stubGlobal("fetch", mock);
  return mock;
}

const stageRequests = (mock: ReturnType<typeof vi.fn>) =>
  mock.mock.calls.map(([input]) => String(input)).filter((url) => url.startsWith("/api/orders/stages"));

describe("OrderVolume and OverviewPage", () => {
  test("AC-17 order volume: onPeriodShown is called with the shown period after each success", async () => {
    stubFetch(jsonResponse(200, volumeFor("2018-08-01", "2018-08-28", 6_493)));
    const onPeriodShown = vi.fn();

    render(<OrderVolumeSection onPeriodShown={onPeriodShown} />);

    await waitFor(() => expect(onPeriodShown).toHaveBeenCalledTimes(1));
    expect(onPeriodShown).toHaveBeenCalledWith({ start: "2018-08-01", end: "2018-08-28", days: 1 }, "2018-10-17");
  });

  test("AC-17 order volume: a rejected period does not call onPeriodShown", async () => {
    stubFetch(
      jsonResponse(200, volumeFor("2018-08-01", "2018-08-28", 6_493)),
      jsonResponse(422, { detail: { code: "PERIOD_START_AFTER_END", message: "x" } }),
    );
    const onPeriodShown = vi.fn();
    render(<OrderVolumeSection onPeriodShown={onPeriodShown} />);
    await waitFor(() => expect(onPeriodShown).toHaveBeenCalledTimes(1));

    fireEvent.change(screen.getByLabelText("Start date"), { target: { value: "2018-08-02" } });

    await screen.findByText("The start date must be on or before the end date.");
    expect(onPeriodShown).toHaveBeenCalledTimes(1);
  });

  test("AC-17 order volume: a failure does not call onPeriodShown", async () => {
    stubFetch(new TypeError("Failed to fetch"));
    const onPeriodShown = vi.fn();

    render(<OrderVolumeSection onPeriodShown={onPeriodShown} />);

    await screen.findByText("Order volumes are not available right now.");
    expect(onPeriodShown).not.toHaveBeenCalled();
  });

  test("BR3 overview: the overview shows the fulfilment section below the order-volume section", async () => {
    routedFetch();

    const { container } = render(<OverviewPage />);

    await waitFor(() => expect(shownStages()[4]).toEqual(["Cancelled", "8"]));
    // The first two sections, in order; later features may add more below (plan §18 row 5).
    const sections = [...container.querySelectorAll("section")];
    expect(sections.length).toBeGreaterThanOrEqual(2);
    expect(within(sections[0]).getByText("Orders placed")).toBeTruthy();
    expect(within(sections[1]).getByRole("heading", { name: HEADING })).toBeTruthy();
  });

  test("AC-10 overview: the stages follow the period shown by the order-volume section", async () => {
    const fetchMock = routedFetch();
    render(<OverviewPage />);
    await waitFor(() => expect(shownStages()[4]).toEqual(["Cancelled", "8"]));
    // The 3 months up to the latest order date: one request, made once the period is known.
    expect(stageRequests(fetchMock)).toEqual([`/api/orders/stages${FIRST_QUERY}`]);

    fireEvent.change(screen.getByLabelText("Start date"), { target: { value: "2018-08-01" } });

    await waitFor(() => expect(shownStages()[3]).toEqual(["Delivered", "6,340"]));
    expect(stageRequests(fetchMock)).toEqual([
      `/api/orders/stages${FIRST_QUERY}`,
      "/api/orders/stages?start=2018-08-01&end=2018-10-17",
    ]);
    const total = shownStages().reduce((sum, [, count]) => sum + Number(count.replace(/,/g, "")), 0);
    expect(total).toBe(6_493);
  });
});

// --- One period filter for Orders placed, Fulfilment status and Delivery performance ----

const deliveryRequests = (mock: ReturnType<typeof vi.fn>) =>
  mock.mock.calls.map(([input]) => String(input)).filter((url) => url.startsWith("/api/orders/delivery"));
const volumeRequests = (mock: ReturnType<typeof vi.fn>) =>
  mock.mock.calls.map(([input]) => String(input)).filter((url) => url.startsWith("/api/orders/volume"));

describe("Overview period filter", () => {
  test("the overview shows one Period filter, above Orders placed, and no date fields in the sections", async () => {
    routedFetch();

    const { container } = render(<OverviewPage />);

    const filter = await screen.findByRole("group", { name: "Period" });
    expect(within(filter).queryByRole("heading")).toBeNull();
    expect(screen.getAllByLabelText("Start date")).toHaveLength(1);
    expect(within(filter).getByLabelText("Start date")).toBeTruthy();
    const firstSection = container.querySelector("section");
    expect(firstSection).not.toBeNull();
    expect(filter.compareDocumentPosition(firstSection!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(within(firstSection!).queryByLabelText("Start date")).toBeNull();
  });

  test("changing the filter requests the new period for all three sections", async () => {
    const fetchMock = routedFetch();
    render(<OverviewPage />);
    await waitFor(() => expect(shownStages()[4]).toEqual(["Cancelled", "8"]));

    fireEvent.change(screen.getByLabelText("Start date"), { target: { value: "2018-08-01" } });

    await waitFor(() => expect(shownStages()[3]).toEqual(["Delivered", "6,340"]));
    const query = "?start=2018-08-01&end=2018-10-17";
    expect(volumeRequests(fetchMock)).toEqual([
      "/api/orders/volume",
      `/api/orders/volume${FIRST_QUERY}`,
      `/api/orders/volume${query}`,
    ]);
    expect(stageRequests(fetchMock)).toContain(`/api/orders/stages${query}`);
    await waitFor(() => expect(deliveryRequests(fetchMock)).toContain(`/api/orders/delivery${query}`));
    expect((screen.getByLabelText("Start date") as HTMLInputElement).value).toBe("2018-08-01");
  });

  test("a start after the end shows the message in the filter and keeps the shown period", async () => {
    const fetchMock = routedFetch();
    render(<OverviewPage />);
    await waitFor(() => expect(shownStages()[4]).toEqual(["Cancelled", "8"]));
    fetchMock.mockImplementationOnce(async () =>
      jsonResponse(422, { detail: { code: "PERIOD_START_AFTER_END", message: "x" } }),
    );

    fireEvent.change(screen.getByLabelText("Start date"), { target: { value: "2018-10-18" } });

    const filter = screen.getByRole("group", { name: "Period" });
    await within(filter).findByText("The start date must be on or before the end date.");
    expect(shownStages()[4]).toEqual(["Cancelled", "8"]);
    expect(stageRequests(fetchMock)).toEqual([`/api/orders/stages${FIRST_QUERY}`]);
  });

  test("OrderVolume with periodFields false shows no date fields and asks for the given period", async () => {
    const fetchMock = stubFetch(jsonResponse(200, volumeFor("2018-08-01", "2018-08-28", 6_493)));

    render(<OrderVolumeSection periodFields={false} period={{ start: "2018-08-01", end: "2018-08-28" }} />);

    await screen.findByText("6,493", { selector: ".order-volume__total" });
    expect(screen.queryByLabelText("Start date")).toBeNull();
    expect(String(fetchMock.mock.calls[0][0])).toBe("/api/orders/volume?start=2018-08-01&end=2018-08-28");
  });
});

describe("Overview period toolbar", () => {
  test("states the period in words with its days, and marks the 3 months as chosen", async () => {
    routedFetch();
    render(<OverviewPage />);
    const filter = await screen.findByRole("group", { name: "Period" });
    expect(within(filter).getByText("17 July–17 October 2018 · 93 days")).toBeTruthy();
    const quick = within(filter).getByRole("group", { name: "Quick ranges" });
    const pressed = within(quick)
      .getAllByRole("button")
      .map((button) => [button.textContent, button.getAttribute("aria-pressed")]);
    expect(pressed).toEqual([
      ["28 days", "false"],
      ["3 months", "true"],
      ["6 months", "false"],
      ["12 months", "false"],
    ]);
  });

  test("a quick range asks for that range up to the latest order date, for all three sections", async () => {
    const fetchMock = routedFetch();
    render(<OverviewPage />);
    const filter = await screen.findByRole("group", { name: "Period" });
    await waitFor(() => expect(shownStages()[4]).toEqual(["Cancelled", "8"]));

    fireEvent.click(within(filter).getByRole("button", { name: "6 months" }));

    const query = "?start=2018-04-17&end=2018-10-17";
    await waitFor(() => expect(volumeRequests(fetchMock)).toContain(`/api/orders/volume${query}`));
    await waitFor(() => expect(stageRequests(fetchMock)).toContain(`/api/orders/stages${query}`));
    await waitFor(() =>
      expect(within(filter).getByRole("button", { name: "6 months" }).getAttribute("aria-pressed")).toBe("true"),
    );
    expect((within(filter).getByLabelText("Start date") as HTMLInputElement).value).toBe("2018-04-17");
  });

  test("the chosen quick range asks for nothing new; a custom date leaves none chosen", async () => {
    const fetchMock = routedFetch();
    render(<OverviewPage />);
    const filter = await screen.findByRole("group", { name: "Period" });
    await waitFor(() => expect(shownStages()[4]).toEqual(["Cancelled", "8"]));
    const before = volumeRequests(fetchMock).length;

    fireEvent.click(within(filter).getByRole("button", { name: "3 months" }));
    expect(volumeRequests(fetchMock)).toHaveLength(before);

    fireEvent.change(within(filter).getByLabelText("Start date"), { target: { value: "2018-08-01" } });
    await waitFor(() => expect(within(filter).getByText("1 August–17 October 2018 · 78 days")).toBeTruthy());
    expect(within(filter).queryAllByRole("button", { pressed: true })).toHaveLength(0);
  });
});

describe("Overview default period", () => {
  test("opens on the 3 months up to the latest order date, shown in both date fields", async () => {
    const fetchMock = routedFetch();
    render(<OverviewPage />);

    const filter = await screen.findByRole("group", { name: "Period" });
    expect((within(filter).getByLabelText("Start date") as HTMLInputElement).value).toBe(FIRST_PERIOD.start);
    expect((within(filter).getByLabelText("End date") as HTMLInputElement).value).toBe(FIRST_PERIOD.end);
    // The latest order date comes from the API's default answer; the 3 months are then loaded.
    expect(volumeRequests(fetchMock)).toEqual(["/api/orders/volume", `/api/orders/volume${FIRST_QUERY}`]);
    await waitFor(() => expect(stageRequests(fetchMock)).toEqual([`/api/orders/stages${FIRST_QUERY}`]));
  });

  test("when the order volumes fail, the other sections still load the server's default", async () => {
    const fetchMock = vi.fn<typeof fetch>(async (input) => {
      const url = String(input);
      if (url.startsWith("/api/orders/volume")) throw new TypeError("Failed to fetch");
      if (url.startsWith("/api/orders/stages")) return jsonResponse(200, stages());
      return jsonResponse(404, { detail: "Not Found" });
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<OverviewPage />);

    await screen.findByText("Order volumes are not available right now.");
    await waitFor(() => expect(stageRequests(fetchMock)).toEqual(["/api/orders/stages"]));
  });
});
