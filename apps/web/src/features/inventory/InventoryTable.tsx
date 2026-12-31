import {
  categoryLabel,
  formatCount,
  formatDaysLeft,
  formatDecimal,
  formatLongDate,
  shortId,
  type PositionRow,
} from "./api.ts";

interface InventoryTableProps {
  positions: PositionRow[];
  onOpen: (row: PositionRow) => void;
}

export function StatusLabel({ row }: { row: Pick<PositionRow, "status" | "status_label"> }) {
  return <span className={`stock-status stock-status--${row.status}`}>{row.status_label}</span>;
}

function Quantity({ row }: { row: PositionRow }) {
  if (row.quantity === null) return <span className="stock-table__muted">—</span>;
  return <>{formatCount(row.quantity)}</>;
}

/** The stock list, in the server's order (most urgent first). Each product opens its details. */
export default function InventoryTable({ positions, onOpen }: InventoryTableProps) {
  return (
    <div className="stock-table__wrap">
      <table className="stock-table">
        <caption className="visually-hidden">Stock by product and location, most urgent first</caption>
        <thead>
          <tr>
            <th scope="col">Product</th>
            <th scope="col">Category</th>
            <th scope="col">Location</th>
            <th scope="col">Available</th>
            <th scope="col">Expected demand</th>
            <th scope="col">Days left</th>
            <th scope="col">Status</th>
            <th scope="col">Suggested action</th>
            <th scope="col">Suggested quantity</th>
          </tr>
        </thead>
        <tbody>
          {positions.map((row) => (
            <tr key={`${row.store_id}-${row.product_id}`}>
              <td data-label="Product">
                <button
                  type="button"
                  className="stock-table__open"
                  onClick={() => onOpen(row)}
                  aria-label={`Open product ${row.product_id} at seller ${row.store_id}`}
                >
                  {shortId(row.product_id)}
                </button>
              </td>
              <td data-label="Category">{categoryLabel(row.category.name)}</td>
              <td data-label="Location">
                {row.location}
                <span className="stock-table__seller" title={row.store_id}>
                  Seller {shortId(row.store_id)}
                </span>
              </td>
              <td data-label="Available" className="stock-table__number">
                {formatCount(row.available)}
              </td>
              <td data-label="Expected demand" className="stock-table__number">
                {row.daily_demand === null ? (
                  <span className="stock-table__muted">Not available</span>
                ) : (
                  <>
                    {formatDecimal(row.daily_demand)} a day
                    {row.expected_28 !== null && (
                      <span className="stock-table__sub">{formatCount(row.expected_28)} in 28 days</span>
                    )}
                  </>
                )}
              </td>
              <td data-label="Days left" className="stock-table__number">
                {formatDaysLeft(row)}
              </td>
              <td data-label="Status">
                <StatusLabel row={row} />
              </td>
              <td data-label="Suggested action">
                <span className={`stock-action stock-action--${row.action}`}>{row.action_label}</span>
                {row.order_by && row.action === "order_soon" && (
                  <span className="stock-table__sub">by {formatLongDate(row.order_by)}</span>
                )}
                {row.missing.length > 0 && (
                  <span className="stock-table__sub">Missing: {row.missing.join(", ")}</span>
                )}
              </td>
              <td data-label="Suggested quantity" className="stock-table__number">
                <Quantity row={row} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
