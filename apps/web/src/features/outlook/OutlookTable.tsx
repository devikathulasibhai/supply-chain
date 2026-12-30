import { formatCount, formatLongDate, formatRange, type DailyUnits, type DateRange } from "./api.ts";

interface OutlookTableProps {
  recorded: DailyUnits[];
  expected: DailyUnits[];
  period: DateRange;
  last28Total: number;
  /** Null with too few sales: then there is no estimate row. */
  estimateTotal: number | null;
}

/**
 * The chart's values as a table (intent BR117; spec OV-08 §6.2): every day with its kind, and
 * the two totals, which the last 28 recorded rows and the estimate rows add up to.
 */
export default function OutlookTable({ recorded, expected, period, last28Total, estimateTotal }: OutlookTableProps) {
  const rows = [
    ...recorded.map((day) => ({ day, kind: "Recorded" })),
    ...expected.map((day) => ({ day, kind: "Estimate" })),
  ];
  return (
    <details className="units-table">
      <summary>Show values as a table</summary>
      <div className="units-table__wrap">
        <table className="units-table__table">
          <thead>
            <tr>
              <th scope="col">Date</th>
              <th scope="col" className="units-table__number">
                Units
              </th>
              <th scope="col">Kind</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ day, kind }) => (
              <tr key={day.date}>
                <td>{formatLongDate(day.date)}</td>
                <td className="units-table__number">{formatCount(day.units)}</td>
                <td>{kind}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th scope="row">Recorded, last 28 days</th>
              <td className="units-table__number">{formatCount(last28Total)}</td>
              <td />
            </tr>
            {estimateTotal !== null && (
              <tr>
                <th scope="row">Estimate, {formatRange(period)}</th>
                <td className="units-table__number">{formatCount(estimateTotal)}</td>
                <td />
              </tr>
            )}
          </tfoot>
        </table>
      </div>
    </details>
  );
}
