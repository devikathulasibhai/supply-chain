import type { Period } from "./api.ts";
import PeriodFields from "./PeriodFields.tsx";

interface OrdersPeriodFilterProps {
  /** The period the three sections show; the filter is hidden until there is one. */
  period: Period | undefined;
  /** The API rejected the requested period (start after end). */
  rejected: boolean;
  /** Called with a complete, valid period. */
  onChange: (period: Period) => void;
}

/** One date filter for the overview's three order sections, above them. */
export default function OrdersPeriodFilter({ period, rejected, onChange }: OrdersPeriodFilterProps) {
  if (period === undefined) return null;
  return (
    <div className="card period-filter" role="group" aria-label="Period">
      <PeriodFields period={period} rejected={rejected} onChange={onChange} />
    </div>
  );
}
