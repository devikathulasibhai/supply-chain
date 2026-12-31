import { formatRange } from "../demand/api.ts";
import { daysEndingOn, daysInPeriod, formatCount, monthsEndingOn, type Period } from "./api.ts";
import PeriodFields from "./PeriodFields.tsx";

interface OrdersPeriodFilterProps {
  /** The period the three sections show; the filter is hidden until there is one. */
  period: Period | undefined;
  /** The latest order date in the data: the quick ranges end on it. Without it, none are shown. */
  latestOrderDate?: string;
  /** The API rejected the requested period (start after end). */
  rejected: boolean;
  /** Called with a complete, valid period. */
  onChange: (period: Period) => void;
}

/** The quick ranges, each ending on the latest order date (the data has a fixed end, not today). */
const QUICK_RANGES: { label: string; period: (end: string) => Period }[] = [
  { label: "28 days", period: (end) => daysEndingOn(end, 28) },
  { label: "3 months", period: (end) => monthsEndingOn(end, 3) },
  { label: "6 months", period: (end) => monthsEndingOn(end, 6) },
  { label: "12 months", period: (end) => monthsEndingOn(end, 12) },
];

/** One date filter for the overview's three order sections, above them: a slim toolbar. */
export default function OrdersPeriodFilter({ period, latestOrderDate, rejected, onChange }: OrdersPeriodFilterProps) {
  if (period === undefined) return null;
  const days = daysInPeriod(period);
  return (
    <div className="card period-filter" role="group" aria-label="Period">
      <div className="period-filter__summary">
        <svg className="period-filter__icon" viewBox="0 0 24 24" aria-hidden="true">
          <rect x="3.5" y="5" width="17" height="15.5" rx="2" />
          <path d="M3.5 10h17M8 3v4M16 3v4" />
        </svg>
        <span className="period-filter__label">Period</span>
        <span className="period-filter__range">
          {formatRange(period)} · {formatCount(days)} {days === 1 ? "day" : "days"}
        </span>
      </div>
      {latestOrderDate !== undefined && (
        <div className="period-filter__quick" role="group" aria-label="Quick ranges">
          {QUICK_RANGES.map(({ label, period: rangeFor }) => {
            const range = rangeFor(latestOrderDate);
            const active = range.start === period.start && range.end === period.end;
            return (
              <button
                key={label}
                type="button"
                className="period-filter__chip"
                aria-pressed={active}
                onClick={() => {
                  if (!active) onChange(range);
                }}
              >
                {label}
              </button>
            );
          })}
        </div>
      )}
      <PeriodFields period={period} rejected={rejected} onChange={onChange} />
    </div>
  );
}
