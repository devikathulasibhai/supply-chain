import { useEffect, useState } from "react";
import {
  fetchOutlook,
  formatAccuracyLine,
  formatEstimateLine,
  formatRecentLine,
  type Outlook,
} from "./api.ts";
import DemandAgentPanel from "./DemandAgentPanel.tsx";
import OutlookChart from "./OutlookChart.tsx";
import OutlookTable from "./OutlookTable.tsx";

// Wording from intent OV-08 §11 and spec §6.2.
const UNAVAILABLE = "Expected demand is not available right now";
const TOO_FEW = "There are too few sales to estimate demand.";
const UNCERTAIN = "This estimate is uncertain.";
const NO_HISTORY = "There is not enough history to test this estimate.";
const LIMIT_NOTE = "Estimates only. Nothing is saved and no stock is changed.";

type Status = "loading" | "ready" | "unavailable";

/**
 * The overview's expected-demand section (spec OV-08 §6.2). A labelled region, not a
 * <section>, with its messages as status, as OV-07's section is, so the overview's other
 * sections and their tests stay as they are (OV-07 plan §18 #3). Loading it never calls the
 * AI: the agent runs only from its panel's button, shown only with enough sales (BR113).
 */
export default function ExpectedDemand() {
  const [data, setData] = useState<Outlook | null>(null);
  const [status, setStatus] = useState<Status>("loading");

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    setStatus("loading");
    fetchOutlook(controller.signal).then(
      (result) => {
        if (!current) return;
        setData(result);
        setStatus("ready");
      },
      () => {
        if (!current) return;
        setData(null);
        setStatus("unavailable");
      },
    );
    return () => {
      current = false;
      controller.abort();
    };
  }, []);

  if (status === "unavailable") {
    return (
      <div className="card outlook" role="region" aria-label="Expected demand" aria-busy={false}>
        <h3 className="delivery__title">Expected demand</h3>
        <p className="notice--error" role="status">
          {UNAVAILABLE}
        </p>
      </div>
    );
  }

  const loading = status === "loading";
  const estimate = data?.estimate ?? null;
  return (
    <div className="card outlook" role="region" aria-label="Expected demand" aria-busy={loading}>
      <h3 className="delivery__title">Expected demand</h3>
      {data === null ? (
        <p className="demand__note" role="status">
          Loading expected demand…
        </p>
      ) : (
        <div className="demand__body" data-dimmed={loading ? "" : undefined} style={{ opacity: loading ? 0.5 : 1 }}>
          {data.enough_sales && estimate !== null ? (
            <>
              <p className="outlook__estimate">{formatEstimateLine(data.period, estimate)}</p>
              <p className="outlook__recent">{formatRecentLine(data.data_date, data.last_28_total)}</p>
              <p className="demand__note">
                {estimate.accuracy === null ? NO_HISTORY : formatAccuracyLine(estimate.accuracy)}
              </p>
              {estimate.uncertain && (
                <p className="outlook__uncertain" role="status">
                  {UNCERTAIN}
                </p>
              )}
            </>
          ) : (
            <>
              <p className="demand__note" role="status">
                {TOO_FEW}
              </p>
              <p className="outlook__recent">{formatRecentLine(data.data_date, data.last_28_total)}</p>
            </>
          )}
          <OutlookChart
            recorded={data.recorded}
            expected={data.enough_sales ? data.expected : []}
            label="Units per day, recorded and estimated"
          />
          <OutlookTable
            recorded={data.recorded}
            expected={data.enough_sales ? data.expected : []}
            period={data.period}
            last28Total={data.last_28_total}
            estimateTotal={estimate?.total ?? null}
          />
          <p className="demand__note">{LIMIT_NOTE}</p>
          {data.enough_sales && estimate !== null && <DemandAgentPanel />}
        </div>
      )}
    </div>
  );
}
