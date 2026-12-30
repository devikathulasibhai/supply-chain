import { useEffect, useState } from "react";
import {
  fetchDemandTrend,
  formatChange,
  formatCount,
  formatLongDate,
  formatPeriodLine,
  type DemandTrend as DemandTrendData,
} from "./api.ts";
import CategoryList from "./CategoryList.tsx";
import DailyUnitsChart from "./DailyUnitsChart.tsx";
import UnitsTable from "./UnitsTable.tsx";

// Wording from intent OV-07 §11.
const UNAVAILABLE = "Demand trends are not available right now.";
const NO_EARLIER = "No earlier units to compare";
const RANGE_NOTE = "The date range changes only how far back the chart goes.";
/** Shown when the chart could not reach back to the range's start (intent BR104 v0.4). */
const chartStartLimited = (start: string) =>
  `The chart starts on ${formatLongDate(start)}, the first day with recorded orders.`;

type Status = "loading" | "ready" | "unavailable";

interface DemandTrendProps {
  /** The overview period's start; it only moves the chart's start (intent BR104). */
  from?: string;
}

/**
 * The overview's demand section (spec OV-07 §6.2). A labelled region, not a <section>, with its
 * messages as status, as OV-13's card is, so the overview's existing sections stay as they are
 * (OV-13 spec §13 OQ-07; plan OV-07 §18 #3).
 */
export default function DemandTrend({ from }: DemandTrendProps) {
  const [data, setData] = useState<DemandTrendData | null>(null);
  const [status, setStatus] = useState<Status>("loading");

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    setStatus("loading");
    fetchDemandTrend(from, controller.signal).then(
      (result) => {
        if (!current) return;
        setData(result);
        setStatus("ready");
      },
      () => {
        // Aborts only happen after cleanup (current is false), so this is a real failure.
        if (!current) return;
        setData(null);
        setStatus("unavailable");
      },
    );
    // A newer `from` cancels this request, so an older answer never replaces a newer one.
    return () => {
      current = false;
      controller.abort();
    };
  }, [from]);

  if (status === "unavailable") {
    return (
      <div className="card demand" role="region" aria-label="Demand trends" aria-busy={false}>
        <p className="notice--error" role="status">
          {UNAVAILABLE}
        </p>
      </div>
    );
  }

  const loading = status === "loading";
  return (
    <div className="card demand" role="region" aria-label="Demand trends" aria-busy={loading}>
      {data === null ? (
        <p className="demand__note" role="status">
          Loading demand trends…
        </p>
      ) : (
        <div className="demand__body" data-dimmed={loading ? "" : undefined} style={{ opacity: loading ? 0.5 : 1 }}>
          <h3 className="demand__title">Units ordered, as of {formatLongDate(data.data_date)}</h3>
          <p className="demand__note">{formatPeriodLine(data.period, data.previous_period)}</p>
          <dl className="order-volume__figures">
            <div className="stat">
              <dt>Units ordered, last 28 days</dt>
              <dd>{formatCount(data.total)}</dd>
            </div>
            <div className="stat">
              <dt>Change from the 28 days before</dt>
              <dd>{data.change_percent === null ? NO_EARLIER : formatChange(data.change_percent)}</dd>
            </div>
          </dl>
          <p className="demand__note">{RANGE_NOTE}</p>
          {data.chart_start_limited && <p className="demand__note">{chartStartLimited(data.chart.start)}</p>}
          {/* Keyed on the start so a longer or shorter chart starts with the last day active again. */}
          <DailyUnitsChart key={data.chart.start} daily={data.daily} label="Units ordered per day" />
          <UnitsTable
            daily={data.daily}
            period={data.period}
            previousPeriod={data.previous_period}
            total={data.total}
            previousTotal={data.previous_total}
          />
          <CategoryList increasing={data.increasing} decreasing={data.decreasing} rule={data.label_rule} />
        </div>
      )}
    </div>
  );
}
