import { useEffect, useState } from "react";
import {
  estimateLabel,
  fetchRiskSummary,
  formatCount,
  formatLongDate,
  formatOrders,
  type RiskSummary,
} from "../features/risks/api.ts";

// Wording from OV-13 intent §11; the loading line, caption and column headers from spec §13 OQ-03.
const LOADING = "Loading the risk breakdown…";
const UNAVAILABLE = "The risk breakdown is not available right now.";
const NONE = "No orders at risk";
const COUNTING_NOTE = "One order can have more than one risk, so these counts can add up to more than the total.";
const OVERDUE_NOTE = "Open orders already past their promised date. They are not in the total.";
const NO_OUTCOME_NOTE = "Open orders more than 45 days past their promised date. They are not counted as overdue.";

type State = { status: "loading" } | { status: "ready"; data: RiskSummary } | { status: "unavailable" };

/**
 * The risk breakdown at /risks (OV-13 spec §6.2): the at-risk total, the orders per level and per
 * risk, each risk with orders linking to the list filtered by it, and the overdue figures apart.
 */
export default function RisksPage() {
  const [state, setState] = useState<State>({ status: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    fetchRiskSummary(controller.signal).then(
      (data) => {
        if (current) setState({ status: "ready", data });
      },
      () => {
        if (current) setState({ status: "unavailable" }); // an abort only happens after unmount
      },
    );
    return () => {
      current = false;
      controller.abort();
    };
  }, []);

  if (state.status !== "ready") {
    return (
      <section className="card risks" aria-label="Risk breakdown" aria-busy={state.status === "loading"}>
        <p className={state.status === "unavailable" ? "risks__message" : undefined} role="status">
          {state.status === "loading" ? LOADING : UNAVAILABLE}
        </p>
      </section>
    );
  }

  const data = state.data;
  const levels = data.levels.map((entry) => `${entry.level} ${formatCount(entry.orders)}`).join(" · ");
  const asOf = formatLongDate(data.data_date);

  return (
    <section className="card risks" aria-label="Risk breakdown">
      <p className="risk-breakdown__figure">
        {data.at_risk_orders > 0 ? `${formatCount(data.at_risk_orders)} orders at risk` : NONE}
      </p>
      <p className="risks__estimate">{estimateLabel(data.data_date)}</p>
      <p className="risk-breakdown__levels">{levels}</p>
      <div className="risk-table__wrap">
        <table className="risk-table">
          <caption className="risk-breakdown__caption">Orders by risk</caption>
          <thead>
            <tr>
              <th scope="col">Risk</th>
              <th scope="col">Severity</th>
              <th scope="col" className="risk-table__number">
                Orders
              </th>
            </tr>
          </thead>
          <tbody>
            {data.risks.map((risk) => (
              <tr key={risk.rule}>
                <th scope="row">
                  {risk.orders > 0 ? <a href={`/risks/orders?risk=${risk.rule}`}>{risk.name}</a> : risk.name}
                </th>
                <td>
                  <span className={`risk-level risk-level--${risk.severity.toLowerCase()}`}>{risk.severity}</span>
                </td>
                <td className="risk-table__number">{formatOrders(risk.orders)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="risks__note">{COUNTING_NOTE}</p>
      <div className="risk-breakdown__overdue">
        <p className="risk-breakdown__figure">{`Overdue as of ${asOf}: ${formatCount(data.overdue_orders)}`}</p>
        <p className="risks__note">{OVERDUE_NOTE}</p>
        <p className="risk-breakdown__figure">{`No outcome recorded: ${formatCount(data.no_outcome_orders)}`}</p>
        <p className="risks__note">{NO_OUTCOME_NOTE}</p>
      </div>
    </section>
  );
}
