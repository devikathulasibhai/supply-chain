import { RULE_NAMES, type AtRiskOrder } from "./api.ts";

// DR-04 (#56): an order's reasons, as written by the server (spec tasks/work/OV-04/DR-04/spec.md
// §6.2). The text is never built or changed here, so every screen shows the same wording (BR45).

interface RiskReasonsProps {
  order: AtRiskOrder;
  expanded: boolean;
  onToggle: () => void;
  /** The id of the element holding the full list (RiskReasonList). */
  controls: string;
}

/** The main reason (the first, BR40) and the button that shows or hides all reasons (BR44). */
export function RiskReasons({ order, expanded, onToggle, controls }: RiskReasonsProps) {
  const reasons = order.reasons ?? [];
  if (reasons.length === 0) return null; // spec §13 OQ-07
  return (
    <div className="risk-reasons">
      <p className="risk-reasons__main">{reasons[0]!.text}</p>
      <button
        type="button"
        className="reasons-toggle"
        aria-expanded={expanded}
        aria-controls={controls}
        onClick={onToggle}
      >
        {expanded ? "Hide reasons" : "Show all reasons"}
        <svg className="reasons-toggle__chevron" viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" focusable="false">
          <path d="m4 6 4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
    </div>
  );
}

interface RiskReasonListProps {
  order: AtRiskOrder;
}

/** Every reason in the order received, then "Not available: <missing>" for each such rule (BR42). */
export function RiskReasonList({ order }: RiskReasonListProps) {
  const reasons = order.reasons ?? [];
  const unavailable = order.rules.filter((rule) => rule.status === "not_available");
  return (
    <div className="risk-reasons__all">
      <ol className="risk-reasons__list" aria-label="All reasons">
        {reasons.map((reason) => (
          <li key={reason.rule}>{reason.text}</li>
        ))}
      </ol>
      {unavailable.length > 0 && (
        <ul className="risk-reasons__list risk-reasons__list--muted">
          {unavailable.map((rule) => (
            <li key={rule.rule}>
              <span className="visually-hidden">{RULE_NAMES[rule.rule]}: </span>
              Not available: {rule.missing}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
