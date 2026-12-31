import { useEffect, useRef, useState } from "react";
import {
  fetchOrderVolume,
  formatCount,
  OrderVolumeError,
  type OrderVolume as OrderVolumeData,
  type Period,
} from "./api.ts";
import DailyOrdersChart from "./DailyOrdersChart.tsx";
import PeriodFields from "./PeriodFields.tsx";

const UNAVAILABLE = "Order volumes are not available right now.";

type Status = "loading" | "ready" | "unavailable";

interface OrderVolumeProps {
  /**
   * Called with the period of the figures after each successful response (spec OV-02 §6.2),
   * and the latest order date in the data.
   */
  onPeriodShown?: (period: Period, latestOrderDate: string) => void;
  /**
   * False when the page shows one common period filter instead (OrdersPeriodFilter): the
   * section then hides its own date fields and shows `period`. Default true.
   */
  periodFields?: boolean;
  /** With periodFields false: the period to show; undefined for the default period. */
  period?: Period;
  /** With periodFields false: called when the API rejects `period` (start after end). */
  onPeriodRejected?: () => void;
  /**
   * The period to show when none is chosen, worked out from the latest order date in the
   * data; without it, the server's default period is shown.
   */
  defaultPeriod?: (latestOrderDate: string) => Period;
  /** Called when the order volumes cannot be loaded. */
  onUnavailable?: () => void;
}

/** The order-volume section of the overview (spec §6.2). */
export default function OrderVolume({
  onPeriodShown,
  periodFields = true,
  period,
  onPeriodRejected,
  defaultPeriod,
  onUnavailable,
}: OrderVolumeProps = {}) {
  // undefined: the default period, chosen by the server. Used only with its own fields.
  const [ownRequested, setRequested] = useState<Period | undefined>(undefined);
  const chosen = periodFields ? ownRequested : period;
  // The request re-runs on a new start or end, not on a new object with the same dates.
  const start = chosen?.start;
  const end = chosen?.end;
  const [data, setData] = useState<OrderVolumeData | null>(null);
  const [status, setStatus] = useState<Status>("loading");
  const [rejected, setRejected] = useState(false);
  // Read through a ref, so a new callback never re-runs the request effect.
  const periodShown = useRef(onPeriodShown);
  periodShown.current = onPeriodShown;
  const periodRejected = useRef(onPeriodRejected);
  periodRejected.current = onPeriodRejected;
  const defaultRule = useRef(defaultPeriod);
  defaultRule.current = defaultPeriod;
  const unavailable = useRef(onUnavailable);
  unavailable.current = onUnavailable;

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    setStatus("loading");
    const requested = start === undefined || end === undefined ? undefined : { start, end };

    const rule = defaultRule.current;
    // No period chosen yet: ask the API for the latest order date (its default answer carries
    // it), then load the default period from it. The first answer is never shown.
    const load =
      requested === undefined && rule
        ? fetchOrderVolume(undefined, controller.signal).then((first) =>
            fetchOrderVolume(rule(first.latest_order_date), controller.signal),
          )
        : fetchOrderVolume(requested, controller.signal);

    load.then(
      (result) => {
        if (!current) return;
        setData(result);
        setStatus("ready");
        periodShown.current?.(result.period, result.latest_order_date);
      },
      (error: unknown) => {
        if (!current) return;
        if (error instanceof OrderVolumeError && error.kind === "start-after-end") {
          // Keep showing the last valid period (intent §9).
          setRejected(true);
          periodRejected.current?.();
          setStatus("ready");
        } else {
          // Aborts only happen after cleanup (current is false), so this is a real failure.
          setData(null);
          setStatus("unavailable");
          unavailable.current?.();
        }
      },
    );

    // A newer period cancels this request, so an older answer never replaces a newer one.
    return () => {
      current = false;
      controller.abort();
    };
  }, [start, end]);

  if (status === "unavailable") {
    return (
      <section className="card" aria-busy={false}>
        <p className="notice--error" role="alert">
          {UNAVAILABLE}
        </p>
      </section>
    );
  }

  const loading = status === "loading";

  return (
    <section className="card" aria-busy={loading}>
      <div
        className="order-volume"
        data-dimmed={loading && data !== null ? "" : undefined}
        style={{ opacity: loading && data !== null ? 0.5 : 1 }}
      >
        <dl className="order-volume__summary">
          <div className="order-volume__main">
            <dt>Orders placed</dt>
            <dd className="order-volume__total">{data === null ? "" : formatCount(data.total)}</dd>
          </div>
          {data !== null && <Metrics data={data} />}
        </dl>
        {data !== null && (
          <>
            {periodFields && (
              <PeriodFields
                period={data.period}
                rejected={rejected}
                onChange={(next) => {
                  setRejected(false);
                  setRequested(next);
                }}
              />
            )}
            <DailyOrdersChart daily={data.daily} />
          </>
        )}
      </div>
    </section>
  );
}

const shortDates = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

/** The daily average and the busiest day of the shown period. */
function Metrics({ data }: { data: OrderVolumeData }) {
  const days = data.period.days > 0 ? data.period.days : Math.max(data.daily.length, 1);
  const busiest = data.daily.reduce<OrderVolumeData["daily"][number] | null>(
    (best, day) => (day.orders > 0 && (best === null || day.orders > best.orders) ? day : best),
    null,
  );
  return (
    <>
      <div className="order-volume__metric">
        <dt>Daily average</dt>
        <dd>{formatCount(Math.round(data.total / days))}</dd>
      </div>
      <div className="order-volume__metric">
        <dt>Busiest day</dt>
        <dd>
          {busiest === null ? (
            "None"
          ) : (
            <>
              {formatCount(busiest.orders)}{" "}
              <span className="order-volume__metric-note">{shortDates.format(new Date(`${busiest.date}T00:00:00Z`))}</span>
            </>
          )}
        </dd>
      </div>
    </>
  );
}
