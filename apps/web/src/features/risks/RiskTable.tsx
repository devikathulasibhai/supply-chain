import { Fragment, useState } from "react";
import { RiskReasonList, RiskReasons } from "./RiskReasons.tsx";
import ReviewEvidence from "./ReviewEvidence.tsx";
import InvestigationPanel from "./InvestigationPanel.tsx";
import {
  RULE_NAMES,
  categoryLabel,
  formatDaysLeft,
  formatLongDate,
  formatOtherSellers,
  shortSellerId,
  type AtRiskOrder,
} from "./api.ts";

interface RiskTableProps {
  orders: AtRiskOrder[];
}

/** The ranked at-risk orders, in the order the API returns them (intent BR28, spec §6.2). */
export default function RiskTable({ orders }: RiskTableProps) {
  // DR-04: expanded rows, kept only for the orders they were opened on, so that a new page of
  // results arrives collapsed (DR-04 spec §6.2, §13 OQ-04).
  const [opened, setOpened] = useState<{ orders: AtRiskOrder[]; ids: ReadonlySet<string> }>({
    orders,
    ids: new Set(),
  });
  const expanded = opened.orders === orders ? opened.ids : new Set<string>();
  const toggle = (orderId: string) => {
    const ids = new Set(expanded);
    if (ids.has(orderId)) ids.delete(orderId);
    else ids.add(orderId);
    setOpened({ orders, ids });
  };

  return (
    <div className="risk-table__wrap">
      <table className="risk-table">
        <caption className="visually-hidden">At-risk orders, highest risk first</caption>
        <thead>
          <tr>
            <th scope="col">Level</th>
            <th scope="col">Order</th>
            <th scope="col">Score</th>
            <th scope="col">Promised</th>
            <th scope="col">Days left</th>
            <th scope="col">Seller</th>
            <th scope="col">Destination</th>
            <th scope="col">Risks</th>
            <th scope="col">Not available</th>
          </tr>
        </thead>
        <tbody>
          {orders.map((order) => {
            const matched = order.rules.filter((rule) => rule.status === "matched");
            const unavailable = order.rules.filter((rule) => rule.status === "not_available");
            const others = formatOtherSellers(order.other_sellers);
            const isExpanded = expanded.has(order.order_id);
            const reasonsId = `risk-reasons-${order.order_id}`;
            return (
              <Fragment key={order.order_id}>
                <tr>
                  <td>
                    <span className={`risk-level risk-level--${order.level.toLowerCase()}`}>{order.level}</span>
                  </td>
                  <td>
                    <span className="risk-table__id" title={order.order_id} aria-hidden="true">
                      {shortSellerId(order.order_id)}
                    </span>
                    <span className="visually-hidden">{order.order_id}</span>
                    {order.categories.length > 0 && (
                      <span className="risk-table__categories">{order.categories.map(categoryLabel).join(", ")}</span>
                    )}
                  </td>
                  <td className="risk-table__number">{order.score}</td>
                  <td className="risk-table__nowrap">{formatLongDate(order.promised_date)}</td>
                  <td className={order.days_left <= 7 ? "risk-table__number risk-table__days--soon" : "risk-table__number"}>
                    {formatDaysLeft(order.days_left)}
                  </td>
                  <td>
                    {order.seller === null ? (
                      "—"
                    ) : (
                      <>
                        <span className="risk-table__id" title={order.seller.seller_id} aria-hidden="true">
                          {shortSellerId(order.seller.seller_id)}
                        </span>
                        <span className="visually-hidden">{order.seller.seller_id}</span>
                        {order.seller.state && <> ({order.seller.state})</>}
                        {others && <span className="risk-table__more"> {others}</span>}
                      </>
                    )}
                  </td>
                  <td>{order.customer_state ?? "—"}</td>
                  <td>
                    <ul className="risk-table__list risk-table__chips">
                      {matched.map((rule) => (
                        <li key={rule.rule}>{RULE_NAMES[rule.rule]}</li>
                      ))}
                    </ul>
                    <RiskReasons
                      order={order}
                      expanded={isExpanded}
                      onToggle={() => toggle(order.order_id)}
                      controls={reasonsId}
                    />
                  </td>
                  <td>
                    <ul className="risk-table__list risk-table__list--muted">
                      {unavailable.map((rule) => (
                        <li key={rule.rule}>
                          <span className="visually-hidden">{RULE_NAMES[rule.rule]}: </span>
                          Not available: {rule.missing}
                        </li>
                      ))}
                    </ul>
                  </td>
                </tr>
                {isExpanded && (
                  <tr className="risk-table__reasons">
                    <td colSpan={9} id={reasonsId}>
                      <div className="risk-detail">
                        <div className="risk-detail__block">
                          <h3 className="risk-detail__heading">Why this order is at risk</h3>
                          <RiskReasonList order={order} />
                        </div>
                        <ReviewEvidence orderId={order.order_id} />
                        {order.level === "High" && <InvestigationPanel orderId={order.order_id} />}
                      </div>
                    </td>
                  </tr>
                )}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
