import { useEffect, useRef, useState } from "react";
import {
  InvestigationError,
  startInvestigation,
  type Investigation,
  type InvestigationFigure,
  type Suggestion,
} from "./api.ts";

// DR-07 (#59): AI-generated next steps for a High order (spec tasks/work/OV-04/DR-07/spec.md
// §6.2; wording from intent §11). Every message uses role="status", never role="alert".
// Nothing here sends anything or changes an order. The approve, edit and reject controls were
// taken off this screen; the decisions endpoint and saveDecision in api.ts are kept.

export const MESSAGES = {
  investigate: "Investigate",
  running: "Investigating…",
  heading: "Suggested next steps",
  ai: "AI-generated",
  limit: "Suggestions only. Nothing is sent and no order is changed.",
  basedOn: "Based on:",
  noSuggestion: "No suggestion could be made",
  unavailable: "AI suggestions are not available right now",
  not_high: "Investigate is available only for High orders.",
} as const;

type State =
  | { kind: "idle" }
  | { kind: "running" }
  | { kind: "error"; error: InvestigationError["kind"] }
  | { kind: "done"; investigation: Investigation };

interface InvestigationPanelProps {
  orderId: string;
}

/** The "Investigate" control and its states, in the expanded row of a High order (spec §6.2). */
export default function InvestigationPanel({ orderId }: InvestigationPanelProps) {
  const [state, setState] = useState<State>({ kind: "idle" });
  const controller = useRef<AbortController | null>(null);

  // Collapsing the row (unmounting) aborts a pending request; its answer is ignored.
  useEffect(() => () => controller.current?.abort(), []);

  function investigate() {
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    setState({ kind: "running" });
    startInvestigation(orderId, current.signal).then(
      (investigation) => {
        if (!current.signal.aborted) setState({ kind: "done", investigation });
      },
      (error: unknown) => {
        if (current.signal.aborted) return;
        setState({ kind: "error", error: error instanceof InvestigationError ? error.kind : "unavailable" });
      },
    );
  }

  return (
    <section className="investigation risk-detail__block" aria-label="Investigation">
      <div className="risk-detail__head">
        <div>
          <h3 className="risk-detail__heading">AI next steps</h3>
          <p className="risk-detail__hint">
            An AI agent looks up this order and suggests next steps. Nothing is sent and no order is changed.
          </p>
        </div>
        <button
          type="button"
          className="action-button action-button--ai"
          onClick={investigate}
          disabled={state.kind === "running"}
          aria-busy={state.kind === "running"}
        >
          {state.kind === "running" ? (
            <span className="action-button__spinner" aria-hidden="true" />
          ) : (
            <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">
              <path
                d="M12 3.5 13.8 9a2 2 0 0 0 1.2 1.2l5.5 1.8-5.5 1.8a2 2 0 0 0-1.2 1.2L12 20.5 10.2 15A2 2 0 0 0 9 13.8L3.5 12 9 10.2A2 2 0 0 0 10.2 9ZM19 3v4M17 5h4"
                fill="currentColor"
                stroke="currentColor"
                strokeWidth="1.2"
                strokeLinejoin="round"
              />
            </svg>
          )}
          {MESSAGES.investigate}
        </button>
      </div>
      {state.kind === "running" && <p role="status">{MESSAGES.running}</p>}
      {state.kind === "error" && <p role="status">{MESSAGES[state.error]}</p>}
      {state.kind === "done" && (
        <Result key={state.investigation.investigation_id} investigation={state.investigation} />
      )}
    </section>
  );
}

function Result({ investigation }: { investigation: Investigation }) {
  return (
    <div className="investigation__result">
      {investigation.status === "ready" ? (
        <>
          <h3 className="investigation__heading">
            {MESSAGES.heading} <span className="investigation__ai">{MESSAGES.ai}</span>
          </h3>
          <p className="investigation__limit">{MESSAGES.limit}</p>
          <ol className="investigation__suggestions">
            {investigation.suggestions.map((suggestion) => (
              <SuggestionItem key={suggestion.suggestion_id} suggestion={suggestion} />
            ))}
          </ol>
        </>
      ) : (
        <p role="status">{MESSAGES.noSuggestion}</p>
      )}
    </div>
  );
}

function FigureList({ figures, label }: { figures: InvestigationFigure[]; label: string }) {
  return (
    <ul className="investigation__figures" aria-label={label}>
      {figures.map((figure) => (
        <li key={figure.key}>
          {figure.label}: {figure.display}
        </li>
      ))}
    </ul>
  );
}

function SuggestionItem({ suggestion }: { suggestion: Suggestion }) {
  return (
    <li className="investigation__suggestion">
      <p className="investigation__action">{suggestion.action_label}</p>
      <p className="investigation__reason">{suggestion.reason}</p>
      <div className="investigation__based-on">
        <span>{MESSAGES.basedOn}</span>
        <FigureList figures={suggestion.figures} label={MESSAGES.basedOn} />
      </div>
    </li>
  );
}
