import { useEffect, useId, useRef, useState } from "react";
import { StatusLabel } from "./InventoryTable.tsx";
import {
  categoryLabel,
  fetchExplanation,
  fetchPosition,
  formatDaysLeft,
  formatDecimal,
  formatLongDate,
  formatUnitCount,
  formatUnits,
  type Explanation,
  type PositionDetail,
  type PositionRow,
} from "./api.ts";

const UNAVAILABLE = "Inventory is not available right now.";
const NOT_FOUND = "That product is not in the stock list.";
const EXPLANATION_UNAVAILABLE = "The inventory explanation is not available right now.";
const WRITING = "Writing the explanation…";

type DetailState =
  | { status: "loading" }
  | { status: "ready"; data: PositionDetail }
  | { status: "error"; message: string };

type ExplanationState = { status: "loading" } | { status: "ready"; data: Explanation } | { status: "error" };

interface PositionDetailsProps {
  row: PositionRow;
  onClose: () => void;
}

function signed(units: number): string {
  if (units < 0) return `− ${formatDecimal(-units)}`;
  return `+ ${formatDecimal(units)}`;
}

/** One product's details, as a panel over the page. The explanation is asked for only now (AC-146). */
export default function PositionDetails({ row, onClose }: PositionDetailsProps) {
  const titleId = useId();
  const closeRef = useRef<HTMLButtonElement>(null);
  const [detail, setDetail] = useState<DetailState>({ status: "loading" });
  const [explanation, setExplanation] = useState<ExplanationState>({ status: "loading" });

  useEffect(() => {
    closeRef.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    setDetail({ status: "loading" });
    setExplanation({ status: "loading" });
    fetchPosition(row.store_id, row.product_id, controller.signal).then(
      (data) => current && setDetail({ status: "ready", data }),
      (error: { kind?: string }) => {
        if (!current || controller.signal.aborted) return;
        setDetail({ status: "error", message: error.kind === "not-found" ? NOT_FOUND : UNAVAILABLE });
      },
    );
    fetchExplanation(row.store_id, row.product_id, controller.signal).then(
      (data) => current && setExplanation({ status: "ready", data }),
      () => current && !controller.signal.aborted && setExplanation({ status: "error" }),
    );
    return () => {
      current = false;
      controller.abort();
    };
  }, [row.store_id, row.product_id]);

  return (
    <div className="stock-drawer__backdrop" onClick={onClose}>
      <div
        className="stock-drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        onClick={(event) => event.stopPropagation()}
      >
        <div className="stock-drawer__head">
          <div>
            <h3 id={titleId} className="stock-drawer__title">
              Product {row.product_id}
            </h3>
            <p className="stock-drawer__sub">
              {categoryLabel(row.category.name)} · Seller {row.store_id} ({row.location})
            </p>
          </div>
          <button ref={closeRef} type="button" className="button" onClick={onClose}>
            Close
          </button>
        </div>

        <p className="stock-note">
          <strong>Simulated data.</strong> Stock levels and stock on the way are simulated from the real orders.
        </p>

        <div className="stock-drawer__summary">
          <StatusLabel row={row} />
          <span className={`stock-action stock-action--${row.action}`}>{row.action_label}</span>
          {row.quantity !== null && row.quantity > 0 && <span>{formatUnitCount(row.quantity)}</span>}
          {row.order_by && <span>Order by {formatLongDate(row.order_by)}</span>}
        </div>
        <p className="stock-drawer__line">{row.summary}</p>

        <section className="stock-drawer__block" aria-label="Explanation">
          <h4>Explanation</h4>
          {explanation.status === "loading" && <p role="status">{WRITING}</p>}
          {explanation.status === "error" && <p role="status">{EXPLANATION_UNAVAILABLE}</p>}
          {explanation.status === "ready" && (
            <>
              {explanation.data.status === "ready" && explanation.data.explanation ? (
                <p>
                  <span className="ai-label">AI-generated</span> {explanation.data.explanation}
                </p>
              ) : explanation.data.status === "not_enough_data" ? (
                <p>{explanation.data.explanation}</p>
              ) : (
                <p role="status">{EXPLANATION_UNAVAILABLE}</p>
              )}
              <p className="stock-table__muted">{explanation.data.suggestion_only}</p>
            </>
          )}
        </section>

        {detail.status === "loading" && <p role="status">Loading the details…</p>}
        {detail.status === "error" && (
          <p className="notice--error" role="alert">
            {detail.message}
          </p>
        )}
        {detail.status === "ready" && <Figures data={detail.data} />}
      </div>
    </div>
  );
}

function Figures({ data }: { data: PositionDetail }) {
  return (
    <>
      <section className="stock-drawer__block" aria-label="Stock and demand">
        <h4>Stock and demand on {formatLongDate(data.stock_date)}</h4>
        <dl className="stock-facts">
          {data.inputs.map((input) => (
            <div key={input.name}>
              <dt>{input.name}</dt>
              <dd>
                {input.value} <span className={`stock-source stock-source--${input.source.toLowerCase()}`}>{input.source}</span>
              </dd>
            </div>
          ))}
          <div>
            <dt>Available stock</dt>
            <dd>{formatUnitCount(data.available)}</dd>
          </div>
          <div>
            <dt>Expected demand a day</dt>
            <dd>{data.daily_demand === null ? "Not available" : formatUnits(data.daily_demand)}</dd>
          </div>
          <div>
            <dt>Days of stock left</dt>
            <dd>{formatDaysLeft(data)}</dd>
          </div>
          {data.reorder_point !== null && data.safety_stock !== null && data.lead_demand !== null && (
            <div>
              <dt>Reorder point</dt>
              <dd>
                {formatUnits(data.reorder_point)} = {formatDecimal(data.lead_demand)} demand during the lead time +{" "}
                {formatDecimal(data.safety_stock)} safety stock
              </dd>
            </div>
          )}
          {data.runs_out_on && (
            <div>
              <dt>Expected to run out</dt>
              <dd>{formatLongDate(data.runs_out_on)} (estimate)</dd>
            </div>
          )}
        </dl>
      </section>

      <section className="stock-drawer__block" aria-label="Stock on the way">
        <h4>Stock on the way</h4>
        {data.incoming.length === 0 ? (
          <p>None.</p>
        ) : (
          <ul className="stock-list">
            {data.incoming.map((item) => (
              <li key={item.ordered_on}>
                {formatUnitCount(item.units)} ordered on {formatLongDate(item.ordered_on)}, arriving on{" "}
                {formatLongDate(item.arrives_on)} <span className="stock-source stock-source--simulated">Simulated</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="stock-drawer__block" aria-label="How the quantity was worked out">
        <h4>How the quantity was worked out</h4>
        {data.quantity_parts.length === 0 ? (
          <p>Not enough data for a recommendation. Missing: {data.missing.join(", ")}.</p>
        ) : (
          <table className="stock-sum">
            <tbody>
              {data.quantity_parts.map((part, index) => (
                <tr key={part.label}>
                  <th scope="row">{part.label}</th>
                  <td>{index === 0 ? formatDecimal(part.units) : signed(part.units)}</td>
                </tr>
              ))}
              <tr className="stock-sum__total">
                <th scope="row">Total</th>
                <td>{formatDecimal(data.quantity_before_rounding ?? 0)}</td>
              </tr>
              <tr className="stock-sum__total">
                <th scope="row">Suggested quantity (rounded up, at least 0)</th>
                <td>{formatUnitCount(data.quantity ?? 0)}</td>
              </tr>
            </tbody>
          </table>
        )}
        {data.why_no_order && <p>{data.why_no_order}</p>}
      </section>
    </>
  );
}
