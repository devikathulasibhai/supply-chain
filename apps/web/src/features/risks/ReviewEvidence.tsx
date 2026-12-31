import { useEffect, useState } from "react";
import {
  ReviewEvidenceError,
  fetchReviewEvidence,
  formatLongDate,
  type ReviewEvidence as Evidence,
  type ReviewSource,
} from "./api.ts";

// DR-06 (#58): what past customers of the order's seller or region said, asked for on request only
// (spec tasks/work/OV-04/DR-06/spec.md §6.2; wording from intent §11). Every message uses
// role="status", never role="alert", so the list's own messages are unchanged.

const MESSAGES = {
  loading: "Looking for past reviews…",
  unavailable: "Review evidence is not available right now",
  not_at_risk: "Review evidence is not available for this order.",
  unchecked: "The summary could not be checked against the reviews, so only the reviews are shown.",
  noSeller: "This order has no seller, so only reviews from the same region are used.",
  limit: "Past reviews describe other orders. They cannot show why this order may be late.",
} as const;

type State =
  | { kind: "loading" }
  | { kind: "error"; error: ReviewEvidenceError["kind"] }
  | { kind: "done"; evidence: Evidence };

interface ReviewEvidenceProps {
  orderId: string;
}

/** The "Show review evidence" control and, once shown, its states (spec §6.2). */
export default function ReviewEvidence({ orderId }: ReviewEvidenceProps) {
  const [shown, setShown] = useState(false);
  const [state, setState] = useState<State>({ kind: "loading" });
  const panelId = `review-evidence-${orderId}`;

  useEffect(() => {
    if (!shown) return undefined;
    const controller = new AbortController();
    setState({ kind: "loading" });
    fetchReviewEvidence(orderId, controller.signal).then(
      (evidence) => setState({ kind: "done", evidence }),
      (error: unknown) => {
        if (controller.signal.aborted) return; // hidden or unmounted: the answer is ignored
        setState({ kind: "error", error: error instanceof ReviewEvidenceError ? error.kind : "unavailable" });
      },
    );
    // Hiding (or leaving) aborts a pending request; showing again asks again.
    return () => controller.abort();
  }, [shown, orderId]);

  return (
    <section className="review-evidence risk-detail__block" aria-label="Review evidence">
      <div className="risk-detail__head">
        <div>
          <h3 className="risk-detail__heading">Past reviews</h3>
          <p className="risk-detail__hint">Up to 5 reviews of this seller or region, with an AI translation and summary.</p>
        </div>
        <button
          type="button"
          className="action-button action-button--outline"
          aria-expanded={shown}
          aria-controls={panelId}
          onClick={() => setShown((value) => !value)}
        >
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" focusable="false">
            <path
              d="M5 4h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-7l-5 4v-4H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm3 6h8M8 13h5"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
          {shown ? "Hide review evidence" : "Show review evidence"}
        </button>
      </div>
      {shown && (
        <div className="review-evidence__panel" id={panelId}>
          <EvidenceBody state={state} />
        </div>
      )}
    </section>
  );
}

function EvidenceBody({ state }: { state: State }) {
  if (state.kind === "loading") return <p role="status">{MESSAGES.loading}</p>;
  if (state.kind === "error") return <p role="status">{MESSAGES[state.error]}</p>;

  const { evidence } = state;
  const noSeller = !evidence.seller_used && <p role="status">{MESSAGES.noSeller}</p>;

  if (evidence.status === "not_enough_reviews") {
    return (
      <>
        {noSeller}
        <p role="status">
          <strong>Not enough reviews</strong>{" "}
          Fewer than 3 past reviews of this seller or region were answered by {formatLongDate(evidence.data_date)}.
        </p>
      </>
    );
  }

  return (
    <>
      {noSeller}
      {evidence.status === "ready" && evidence.summary !== null ? (
        <div className="review-evidence__summary">
          <h3 className="review-evidence__heading">
            What past customers said <span className="review-evidence__ai">AI-generated</span>
          </h3>
          <ul className="review-evidence__sentences">
            {evidence.summary.map((sentence, index) => (
              <li key={index}>
                {sentence.text}{" "}
                <span className="review-evidence__cites">({sentence.source_ids.map((id) => `Review ${id}`).join(", ")})</span>
              </li>
            ))}
          </ul>
        </div>
      ) : (
        <p role="status">{MESSAGES.unchecked}</p>
      )}
      <ul className="review-evidence__sources" aria-label="Past reviews">
        {evidence.sources.map((source) => (
          <Source key={source.review_id} source={source} />
        ))}
      </ul>
      <p className="review-evidence__limit">{MESSAGES.limit}</p>
    </>
  );
}

function Source({ source }: { source: ReviewSource }) {
  const match = source.match === "seller" ? "Same seller" : `Same region (${source.region_state ?? "—"})`;
  return (
    <li className="review-evidence__source">
      <p className="review-evidence__meta">
        Review {source.review_id} · {formatLongDate(source.answered_on)} · {source.score} of 5 · {match}
      </p>
      {/* The stored reviews were translated to English once (CLAUDE.md, Data), so the AI's
          translation is shown only where it differs from the stored text. */}
      <p className="review-evidence__label">Review (translated from Portuguese)</p>
      <p className="review-evidence__text" lang="en">
        {source.original_text}
      </p>
      {source.translation !== null && source.translation.trim() !== source.original_text.trim() && (
        <>
          <p className="review-evidence__label">AI rewording (AI-generated)</p>
          <p className="review-evidence__text" lang="en">
            {source.translation}
          </p>
        </>
      )}
    </li>
  );
}
