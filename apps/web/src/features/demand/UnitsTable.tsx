import { formatCount, formatLongDate, formatRange, type DailyUnits, type DateRange } from "./api.ts";

interface UnitsTableProps {
  daily: DailyUnits[];
  period: DateRange;
  previousPeriod: DateRange;
  total: number;
  previousTotal: number;
}

/**
 * The chart's values as a table (intent AC-110, BR107): one row per day shown, and the two
 * 28-day totals, which the daily rows inside each period add up to.
 */
export default function UnitsTable({ daily, period, previousPeriod, total, previousTotal }: UnitsTableProps) {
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
            </tr>
          </thead>
          <tbody>
            {daily.map((day) => (
              <tr key={day.date}>
                <td>{formatLongDate(day.date)}</td>
                <td className="units-table__number">{formatCount(day.units)}</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th scope="row">28 days before ({formatRange(previousPeriod)})</th>
              <td className="units-table__number">{formatCount(previousTotal)}</td>
            </tr>
            <tr>
              <th scope="row">Last 28 days ({formatRange(period)})</th>
              <td className="units-table__number">{formatCount(total)}</td>
            </tr>
          </tfoot>
        </table>
      </div>
    </details>
  );
}
