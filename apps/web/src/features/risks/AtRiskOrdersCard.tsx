import { useEffect, useId, useState, type KeyboardEvent } from "react";
import { estimateLabel, fetchRiskSummary, formatCount, type RiskSummary } from "./api.ts";

// Wording from OV-13 intent §11 and spec §13 OQ-03 (the loading line).
const HEADING = "Orders at risk";
const LOADING = "Loading orders at risk…";
const UNAVAILABLE = "Not available: the order data cannot be read right now.";
const NONE = "No orders at risk";
const BREAKDOWN = "/risks";

type Status = "loading" | "ready" | "unavailable";

interface AtRiskOrdersCardProps {
  /** Opens a URL; a test passes a spy (plan §21 OQ-02). Defaults to a normal page load. */
  navigate?: (url: string) => void;
}

function openPage(url: string): void {
  window.location.assign(url);
}

/**
 * The overview's "Orders at risk" card (OV-13 spec §6.2): the number of orders at risk on the
 * data date as a link to the risk breakdown. A labelled region, not a <section>, and its
 * messages are status messages, so the overview's existing sections stay as they are (spec §13 OQ-07).
 * It fetches once on mount and does not follow the overview's period (intent O3).
 */
export default function AtRiskOrdersCard({ navigate = openPage }: AtRiskOrdersCardProps) {
  const headingId = useId();
  const [summary, setSummary] = useState<RiskSummary | null>(null);
  const [status, setStatus] = useState<Status>("loading");

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    fetchRiskSummary(controller.signal).then(
      (result) => {
        if (!current) return;
        setSummary(result);
        setStatus("ready");
      },
      () => {
        if (!current) return; // an abort after unmount
        setStatus("unavailable");
      },
    );
    return () => {
      current = false;
      controller.abort();
    };
  }, []);

  // A link activates on Enter; Space activates a button. The total looks like a button, so Space
  // opens it too, without scrolling the page (intent BR49, spec §6.2).
  function onKeyDown(event: KeyboardEvent<HTMLAnchorElement>) {
    if (event.key === " ") {
      event.preventDefault();
      navigate(BREAKDOWN);
    }
  }

  return (
    <div className="card" role="region" aria-labelledby={headingId} aria-busy={status === "loading"}>
      <div className="risks risk-card">
        <h3 id={headingId} className="delivery__title">
          {HEADING}
        </h3>
        {status === "loading" && <p role="status">{LOADING}</p>}
        {status === "unavailable" && (
          <p className="risks__message" role="status">
            {UNAVAILABLE}
          </p>
        )}
        {status === "ready" && summary !== null && (
          <div className="risk-card__figure">
            {summary.at_risk_orders > 0 ? (
              <a
                className="button risk-total"
                href={BREAKDOWN}
                aria-label={`${formatCount(summary.at_risk_orders)} orders at risk: see the risks behind them`}
                onKeyDown={onKeyDown}
              >
                {formatCount(summary.at_risk_orders)}
              </a>
            ) : (
              <p className="risk-card__none">{NONE}</p>
            )}
            <p className="risks__estimate">{estimateLabel(summary.data_date)}</p>
          </div>
        )}
      </div>
    </div>
  );
}
