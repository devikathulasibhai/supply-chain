import { useId, useState } from "react";
import type { Period } from "./api.ts";

const START_AFTER_END = "The start date must be on or before the end date.";

interface PeriodFieldsProps {
  /** The period the figures show; the fields follow it when it changes. */
  period: Period;
  /** The API rejected the requested period with PERIOD_START_AFTER_END. */
  rejected: boolean;
  /** Called with a complete, valid period; never with start after end (spec §6.2). */
  onChange: (period: Period) => void;
}

export default function PeriodFields({ period, rejected, onChange }: PeriodFieldsProps) {
  const id = useId();
  const [draft, setDraft] = useState<Period>(period);
  const [shown, setShown] = useState<Period>(period);

  // Follow a new period from the response without remounting, so focus stays in the field.
  if (shown.start !== period.start || shown.end !== period.end) {
    setShown(period);
    setDraft(period);
  }

  const complete = draft.start !== "" && draft.end !== "";
  // ISO dates compare correctly as strings.
  const invalid = complete && draft.start > draft.end;
  // The parent clears `rejected` when it sends a new period.
  const showMessage = invalid || rejected;

  function update(next: Period) {
    setDraft(next);
    if (next.start !== "" && next.end !== "" && next.start <= next.end) onChange(next);
  }

  const messageId = `${id}-message`;
  return (
    <div className="period-fields">
      <div className="field">
        <label htmlFor={`${id}-start`}>Start date</label>
        <input
          id={`${id}-start`}
          type="date"
          value={draft.start}
          aria-invalid={showMessage}
          aria-describedby={showMessage ? messageId : undefined}
          onChange={(event) => update({ ...draft, start: event.target.value })}
        />
      </div>
      <div className="field">
        <label htmlFor={`${id}-end`}>End date</label>
        <input
          id={`${id}-end`}
          type="date"
          value={draft.end}
          aria-invalid={showMessage}
          aria-describedby={showMessage ? messageId : undefined}
          onChange={(event) => update({ ...draft, end: event.target.value })}
        />
      </div>
      {showMessage && (
        <p id={messageId} className="field-error" role="alert">
          {START_AFTER_END}
        </p>
      )}
    </div>
  );
}
