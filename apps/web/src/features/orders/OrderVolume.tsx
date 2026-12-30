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
  /** Called with the period of the figures after each successful response (spec OV-02 §6.2). */
  onPeriodShown?: (period: Period) => void;
  /**
   * False when the page shows one common period filter instead (OrdersPeriodFilter): the
   * section then hides its own date fields and shows `period`. Default true.
   */
  periodFields?: boolean;
  /** With periodFields false: the period to show; undefined for the default period. */
  period?: Period;
  /** With periodFields false: called when the API rejects `period` (start after end). */
  onPeriodRejected?: () => void;
}

/** The order-volume section of the overview (spec §6.2). */
export default function OrderVolume({
  onPeriodShown,
  periodFields = true,
  period,
  onPeriodRejected,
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

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    setStatus("loading");
    const requested = start === undefined || end === undefined ? undefined : { start, end };

    fetchOrderVolume(requested, controller.signal).then(
      (result) => {
        if (!current) return;
        setData(result);
        setStatus("ready");
        periodShown.current?.(result.period);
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
        <dl className="order-volume__figures">
          <div className="stat">
            <dt>Orders placed</dt>
            <dd>{data === null ? "" : formatCount(data.total)}</dd>
          </div>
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
