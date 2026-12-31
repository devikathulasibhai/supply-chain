import { useEffect, useRef, useState } from "react";
import {
  DecisionError,
  InvestigationError,
  formatDecidedAt,
  saveDecision,
  startInvestigation,
  type DecisionKind,
  type Investigation,
  type InvestigationFigure,
  type SavedDecision,
  type Suggestion,
} from "./api.ts";

// DR-07 (#59): AI-generated next steps for a High order, each waiting for a person's decision
// (spec tasks/work/OV-04/DR-07/spec.md §6.2; wording from intent §11). Every message uses
// role="status", never role="alert". Nothing here sends anything or changes an order: a
// decision only saves a row in the decision store.

export const MESSAGES = {
  investigate: "Investigate",
  running: "Investigating…",
  heading: "Suggested next steps",
  ai: "AI-generated",
  limit: "Suggestions only. Nothing is sent and no order is changed.",
  checked: "What was checked",
  basedOn: "Based on:",
  waiting: "Waiting for approval",
  emptyEdit: "Enter the text of the suggestion.",
  saveFailed: "Your decision could not be saved. Try again.",
  noSuggestion: "No suggestion could be made",
  unavailable: "AI suggestions are not available right now",
  not_high: "Investigate is available only for High orders.",
} as const;

const SAVED_PREFIX: Record<DecisionKind, string> = {
  approved: "Approved on",
  edited: "Edited and approved on",
  rejected: "Rejected on",
};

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
            An AI agent looks up this order and suggests next steps for you to approve, edit or reject. Nothing is sent
            and no order is changed.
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
        <Result key={state.investigation.investigation_id} orderId={orderId} investigation={state.investigation} />
      )}
    </section>
  );
}

function Result({ orderId, investigation }: { orderId: string; investigation: Investigation }) {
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
              <SuggestionItem key={suggestion.suggestion_id} orderId={orderId} suggestion={suggestion} />
            ))}
          </ol>
        </>
      ) : (
        <p role="status">{MESSAGES.noSuggestion}</p>
      )}
      <h4 className="investigation__checked-heading">{MESSAGES.checked}</h4>
      <FigureList figures={investigation.checked} label={MESSAGES.checked} />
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

type Decision =
  | { kind: "waiting"; failed: boolean }
  | { kind: "editing"; text: string; empty: boolean; failed: boolean }
  | { kind: "saving"; editing: string | null }
  | { kind: "saved"; saved: SavedDecision };

function SuggestionItem({ orderId, suggestion }: { orderId: string; suggestion: Suggestion }) {
  const [decision, setDecision] = useState<Decision>({ kind: "waiting", failed: false });
  const savedLine = useRef<HTMLParagraphElement>(null);
  const controller = useRef<AbortController | null>(null);
  const editId = `edit-${suggestion.suggestion_id}`;

  useEffect(() => () => controller.current?.abort(), []);
  useEffect(() => {
    if (decision.kind === "saved") savedLine.current?.focus();
  }, [decision.kind]);

  function decide(kind: DecisionKind, text?: string) {
    const current = new AbortController();
    controller.current = current;
    setDecision({ kind: "saving", editing: kind === "edited" ? (text ?? "") : null });
    saveDecision(orderId, suggestion.suggestion_id, kind, text, current.signal).then(
      (saved) => {
        if (!current.signal.aborted) setDecision({ kind: "saved", saved });
      },
      (error: unknown) => {
        if (current.signal.aborted || !(error instanceof DecisionError)) return;
        setDecision(
          kind === "edited"
            ? { kind: "editing", text: text ?? "", empty: false, failed: true }
            : { kind: "waiting", failed: true },
        );
      },
    );
  }

  function saveEdit(text: string) {
    if (!text.trim()) {
      setDecision({ kind: "editing", text, empty: true, failed: false });
      return;
    }
    decide("edited", text);
  }

  const saving = decision.kind === "saving";
  const failed = (decision.kind === "waiting" || decision.kind === "editing") && decision.failed;
  const editing = decision.kind === "editing" || (decision.kind === "saving" && decision.editing !== null);
  const editText = decision.kind === "editing" ? decision.text : decision.kind === "saving" ? (decision.editing ?? "") : "";

  return (
    <li className="investigation__suggestion">
      <p className="investigation__action">{suggestion.action_label}</p>
      <p className="investigation__reason">{suggestion.reason}</p>
      <div className="investigation__based-on">
        <span>{MESSAGES.basedOn}</span>
        <FigureList figures={suggestion.figures} label={MESSAGES.basedOn} />
      </div>
      {decision.kind === "saved" ? (
        <div className="investigation__decided">
          <p ref={savedLine} tabIndex={-1} role="status">
            {SAVED_PREFIX[decision.saved.decision]} {formatDecidedAt(decision.saved.decided_at)}
          </p>
          <p className="investigation__final">{decision.saved.final_text}</p>
        </div>
      ) : (
        <>
          <p className="investigation__waiting" role="status">
            {MESSAGES.waiting}
          </p>
          {failed && <p role="status">{MESSAGES.saveFailed}</p>}
          {editing ? (
            <div className="investigation__edit">
              <label htmlFor={editId}>Text of the suggestion</label>
              <textarea
                id={editId}
                maxLength={500}
                value={editText}
                disabled={saving}
                onChange={(event) => setDecision({ kind: "editing", text: event.target.value, empty: false, failed: false })}
              />
              {decision.kind === "editing" && decision.empty && <p role="status">{MESSAGES.emptyEdit}</p>}
              <div className="investigation__buttons">
                <button type="button" disabled={saving} onClick={() => saveEdit(editText)}>
                  Save
                </button>
                <button type="button" disabled={saving} onClick={() => setDecision({ kind: "waiting", failed: false })}>
                  Cancel
                </button>
              </div>
            </div>
          ) : (
            <div className="investigation__buttons">
              <button type="button" disabled={saving} onClick={() => decide("approved")}>
                Approve
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={() => setDecision({ kind: "editing", text: suggestion.reason, empty: false, failed: false })}
              >
                Edit
              </button>
              <button type="button" disabled={saving} onClick={() => decide("rejected")}>
                Reject
              </button>
            </div>
          )}
        </>
      )}
    </li>
  );
}
