import {
  RULE_NAMES,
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
  return (
    <div className="risk-table__wrap">
      <table className="risk-table">
        <caption className="visually-hidden">At-risk orders, highest risk first</caption>
        <thead>
          <tr>
            <th scope="col">Level</th>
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
            return (
              <tr key={order.order_id}>
                <td>
                  <span className={`risk-level risk-level--${order.level.toLowerCase()}`}>{order.level}</span>
                </td>
                <td className="risk-table__number">{order.score}</td>
                <td>{formatLongDate(order.promised_date)}</td>
                <td className="risk-table__number">{formatDaysLeft(order.days_left)}</td>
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
                  <ul className="risk-table__list">
                    {matched.map((rule) => (
                      <li key={rule.rule}>{RULE_NAMES[rule.rule]}</li>
                    ))}
                  </ul>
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
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
