import { useEffect, useId, useRef, useState } from "react";
import {
  fetchFulfilmentStages,
  formatCount,
  STAGE_LABELS,
  type FulfilmentStages as FulfilmentStagesData,
  type Period,
  type StageKey,
} from "./api.ts";

// Wording decided in intent OV-02 §14 (OQ-09, OQ-11) and spec OV-02 §13 (OQ-S1).
const HEADING = "Fulfilment status";
const UNAVAILABLE = "Fulfilment status is not available right now.";
const NOTE =
  "Olist does not record when an order was cancelled, so cancelled and unavailable orders are counted as Cancelled by their status.";

const STAGE_KEYS = Object.keys(STAGE_LABELS) as StageKey[];

type Status = "loading" | "ready" | "unavailable";

interface FulfilmentStagesProps {
  /** The period the order-volume section shows; undefined until it has one (the default period). */
  period?: Period;
}

function samePeriod(a: Period | undefined, b: Period | undefined): boolean {
  return a !== undefined && b !== undefined && a.start === b.start && a.end === b.end;
}

/**
 * The fulfilment section of the overview (spec OV-02 §6.2): orders placed in the period, by
 * stage, as plain text. Nothing in it can be clicked or focused (intent AC-20).
 */
export default function FulfilmentStages({ period }: FulfilmentStagesProps) {
  const headingId = useId();
  const [data, setData] = useState<FulfilmentStagesData | null>(null);
  const [status, setStatus] = useState<Status>("loading");
  // The period of the counts on screen, read by the effect without re-running it.
  const shown = useRef<Period | undefined>(undefined);

  // Runs for each period the order-volume section reports (a new object per answer), so the same
  // dates reported again after a failure are requested again (plan §18 row 2).
  useEffect(() => {
    const requested = period === undefined ? undefined : { start: period.start, end: period.end };
    // If these counts already cover the reported period, there is nothing to fetch (spec §6.2).
    // A request for another period may have been cancelled on the way here, so the counts on
    // screen are current again (plan §18 row 1).
    if (samePeriod(requested, shown.current)) {
      setStatus("ready");
      return;
    }

    const controller = new AbortController();
    let current = true;
    setStatus("loading");

    fetchFulfilmentStages(requested, controller.signal).then(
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
  const counts = new Map(data?.stages.map((entry) => [entry.stage, entry.orders]));

  return (
    <section className="card" aria-busy={loading} aria-labelledby={headingId}>
      <div className="fulfilment" data-dimmed={dimmed ? "" : undefined} style={{ opacity: dimmed ? 0.5 : 1 }}>
        <h3 id={headingId} className="fulfilment__title">
          {HEADING}
        </h3>
        <dl className="fulfilment__stages">
          {STAGE_KEYS.map((stage) => (
            <div className="stat" key={stage}>
              <dt>{STAGE_LABELS[stage]}</dt>
              <dd>{data === null ? "" : formatCount(counts.get(stage) ?? 0)}</dd>
            </div>
          ))}
        </dl>
        {data !== null && <p className="fulfilment__note">{NOTE}</p>}
      </div>
    </section>
  );
}
