import { useEffect, useRef, useState } from "react";
import {
  fetchOrderVolume,
  formatChange,
  formatCount,
  OrderVolumeError,
  type OrderVolume as OrderVolumeData,
  type Period,
} from "./api.ts";
import DailyOrdersChart from "./DailyOrdersChart.tsx";
import PeriodFields from "./PeriodFields.tsx";

const UNAVAILABLE = "Order volumes are not available right now.";
const NO_EARLIER = "No earlier orders to compare";

type Status = "loading" | "ready" | "unavailable";

interface OrderVolumeProps {
  /** Called with the period of the figures after each successful response (spec OV-02 §6.2). */
  onPeriodShown?: (period: Period) => void;
}

/** The order-volume section of the overview (spec §6.2). */
export default function OrderVolume({ onPeriodShown }: OrderVolumeProps = {}) {
  // undefined: the default period, chosen by the server.
  const [requested, setRequested] = useState<Period | undefined>(undefined);
  const [data, setData] = useState<OrderVolumeData | null>(null);
  const [status, setStatus] = useState<Status>("loading");
  const [rejected, setRejected] = useState(false);
  // Read through a ref, so a new callback never re-runs the request effect.
  const periodShown = useRef(onPeriodShown);
  periodShown.current = onPeriodShown;

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    setStatus("loading");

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
  }, [requested]);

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
  const change =
    data === null ? "" : data.change_percent === null ? NO_EARLIER : formatChange(data.change_percent);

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
          <div className="stat">
            <dt>Change from previous period</dt>
            <dd>{change}</dd>
          </div>
        </dl>
        {data !== null && (
          <>
            <PeriodFields
              period={data.period}
              rejected={rejected}
              onChange={(period) => {
                setRejected(false);
                setRequested(period);
              }}
            />
            <DailyOrdersChart daily={data.daily} />
          </>
        )}
      </div>
    </section>
  );
}
