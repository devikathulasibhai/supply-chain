import { useEffect, useId, useRef, useState } from "react";
import {
  fetchDeliveryPerformance,
  formatCount,
  formatRate,
  type DeliveryPerformance as DeliveryPerformanceData,
  type Period,
} from "./api.ts";

// Wording decided in intent OV-03 §14 (OQ-09, OQ-10) and spec OV-03 §13 (OQ-S1).
const HEADING = "Delivery performance";
const UNAVAILABLE = "Delivery performance is not available right now.";
const DELIVERED_HEADING = "Delivered orders";
const OPEN_HEADING = "Open orders";
const NO_DELIVERIES = "No deliveries yet";
const OVERDUE_NOTE = "Overdue includes every open order past its promised date, whatever the period.";

function noOutcomeNote(days: number): string {
  return `No outcome recorded: open orders more than ${formatCount(days)} days past their promised date. Olist has no later record of them.`;
}

type Status = "loading" | "ready" | "unavailable";

interface DeliveryPerformanceProps {
  /** The period the order-volume section shows; undefined until it has one (the default period). */
  period?: Period;
}

function samePeriod(a: Period | undefined, b: Period | undefined): boolean {
  return a !== undefined && b !== undefined && a.start === b.start && a.end === b.end;
}

/**
 * The delivery section of the overview (spec OV-03 §6.2): orders delivered on time and late in
 * the period, and open orders past their promised date whatever the period, as plain text.
 * Nothing in it can be clicked or focused (intent O6).
 */
export default function DeliveryPerformance({ period }: DeliveryPerformanceProps) {
  const headingId = useId();
  const deliveredId = useId();
  const openId = useId();
  const [data, setData] = useState<DeliveryPerformanceData | null>(null);
  const [status, setStatus] = useState<Status>("loading");
  // The period of the figures on screen, read by the effect without re-running it.
  const shown = useRef<Period | undefined>(undefined);

  // The same request rules as FulfilmentStages (spec OV-02 §6.2, OV-02 plan §18 rows 1–2).
  useEffect(() => {
    const requested = period === undefined ? undefined : { start: period.start, end: period.end };
    if (samePeriod(requested, shown.current)) {
      setStatus("ready");
      return;
    }

    const controller = new AbortController();
    let current = true;
    setStatus("loading");

    fetchDeliveryPerformance(requested, controller.signal).then(
      (result) => {
        if (!current) return;
        shown.current = result.period;
        setData(result);
        setStatus("ready");
      },
      () => {
        // Aborts only happen after cleanup (current is false), so this is a real failure.
        if (!current) return;
        shown.current = undefined;
        setData(null);
        setStatus("unavailable");
      },
    );

    // A newer period cancels this request, so an older answer never replaces a newer one.
    return () => {
      current = false;
      controller.abort();
    };
  }, [period]);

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
  const dimmed = loading && data !== null;
  const count = (value: number | undefined) => (value === undefined ? "" : formatCount(value));
  const rate = data === null ? "" : data.delivered.on_time_rate === null ? NO_DELIVERIES : formatRate(data.delivered.on_time_rate);

  return (
    <section className="card" aria-busy={loading} aria-labelledby={headingId}>
      <div className="delivery" data-dimmed={dimmed ? "" : undefined} style={{ opacity: dimmed ? 0.5 : 1 }}>
        <h3 id={headingId} className="delivery__title">
          {HEADING}
        </h3>
        <div className="delivery__groups">
          <div className="delivery__group" role="group" aria-labelledby={deliveredId}>
            <h4 id={deliveredId} className="delivery__group-title">
              {DELIVERED_HEADING}
            </h4>
            <dl className="delivery__figures">
              <div className="stat">
                <dt>On time</dt>
                <dd>{count(data?.delivered.on_time)}</dd>
              </div>
              <div className="stat">
                <dt>Late</dt>
                <dd>{count(data?.delivered.late)}</dd>
              </div>
              <div className="stat">
                <dt>On-time rate</dt>
                <dd>{rate}</dd>
              </div>
            </dl>
          </div>
          <div className="delivery__group" role="group" aria-labelledby={openId}>
            <h4 id={openId} className="delivery__group-title">
              {OPEN_HEADING}
            </h4>
            <dl className="delivery__figures">
              <div className="stat">
                <dt>Overdue</dt>
                <dd>{count(data?.open.overdue)}</dd>
              </div>
              <div className="stat">
                <dt>No outcome recorded</dt>
                <dd>{count(data?.open.no_outcome)}</dd>
              </div>
            </dl>
            {data !== null && (
              <>
                <p className="delivery__note">{OVERDUE_NOTE}</p>
                <p className="delivery__note">{noOutcomeNote(data.open.no_outcome_after_days)}</p>
              </>
            )}
          </div>
        </div>
      </div>
    </section>
  );
}
