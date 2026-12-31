import { useEffect, useId, useRef, useState, type FormEvent, type KeyboardEvent, type ReactNode } from "react";
import { ChatError, MAX_MESSAGE, sendChat, STATUS_LABELS, type ChatReply } from "./api.ts";
import { loadChat, saveChat, type Entry } from "./storage.ts";

const MESSAGES = {
  name: "ORBI",
  role: "AI supply chain assistant",
  headline: "Your operations, connected.",
  tagline: "Intelligence for every order, delivery and stock level.",
  greeting: "Hello! I'm ORBI, your supply-chain assistant. What would you like to check today?",
  online: "Online",
  offline: "Unavailable",
  label: "Your question",
  placeholder: "Ask ORBI anything…",
  hint: "Press Enter to send, Shift+Enter for a new line.",
  send: "Send",
  newChat: "New conversation",
  close: "Close the assistant",
  thinking: "Asking the agents…",
  unavailable: "The assistant is not available right now. Try again in a moment.",
  ai: "AI-generated",
  answeredBy: "Agents:",
  figures: "Figures used",
  you: "You",
};

/** The greeting's four cards: one for each agent, each asking that agent a sample question. */
export const QUICK_ACTIONS = [
  {
    key: "delivery",
    title: "Orders & delivery",
    detail: "Delivered & late orders",
    question: "How many orders were delivered this month?",
  },
  {
    key: "risk",
    title: "Delivery risk",
    detail: "Orders at risk of delay",
    question: "How many High-risk orders are there?",
  },
  {
    key: "demand",
    title: "Demand",
    detail: "Expected units & trends",
    question: "How much stock will we need next month?",
  },
  {
    key: "stock",
    title: "Inventory",
    detail: "Stock & availability",
    question: "How many units do we have in stock across all sellers?",
  },
] as const;

const TIME = new Intl.DateTimeFormat(undefined, { hour: "numeric", minute: "2-digit" });

function timeOf(iso: string | undefined): string | null {
  if (!iso) return null;
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? null : TIME.format(date);
}

interface ChatPanelProps {
  /** Shown as a close button in the header when given (the floating window, ChatWidget.tsx). */
  onClose?: () => void;
  /** ID for the "ORBI" heading, so the window can be named by it. */
  titleId?: string;
}

/**
 * ORBI, the chatbot: the user's questions and the master agent's replies, newest last. The
 * conversation lives on the server, in memory only; this keeps its ID and what is shown,
 * saved for this browser tab (storage.ts) so it carries over to the next page.
 */
export default function ChatPanel({ onClose, titleId }: ChatPanelProps) {
  const [saved] = useState(loadChat);
  const [entries, setEntries] = useState<Entry[]>(saved.entries);
  const [sessionId, setSessionId] = useState<string | null>(saved.sessionId);
  const [draft, setDraft] = useState(saved.draft);
  const [startedAt, setStartedAt] = useState(saved.startedAt);
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const nextId = useRef(Math.max(0, ...saved.entries.map((entry) => entry.id)) + 1);
  const endRef = useRef<HTMLDivElement | null>(null);
  const inputId = useId();
  const hintId = useId();

  // Leaving the page aborts a pending question.
  useEffect(() => () => controller.current?.abort(), []);

  useEffect(
    () => saveChat({ entries, sessionId, draft, startedAt }),
    [entries, sessionId, draft, startedAt],
  );

  // Newest message in view; with no messages yet the greeting stays at the top.
  useEffect(() => {
    if (entries.length > 0 || sending) endRef.current?.scrollIntoView?.({ block: "nearest" });
  }, [entries, sending]);

  function ask(question: string) {
    const text = question.trim();
    if (!text || sending) return;
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    const at = new Date().toISOString();
    setEntries((list) => [...list, { id: nextId.current++, role: "user", text, at }]);
    setDraft("");
    setFailed(false);
    setSending(true);
    sendChat(text, sessionId, current.signal).then(
      (reply) => {
        if (controller.current !== current) return;
        setSessionId(reply.session_id);
        const received = new Date().toISOString();
        setEntries((list) => [...list, { id: nextId.current++, role: "assistant", reply, at: received }]);
        setSending(false);
      },
      (error: unknown) => {
        if (controller.current !== current || current.signal.aborted) return;
        if (error instanceof ChatError) setFailed(true);
        setDraft(text); // kept, so the question can be sent again
        setSending(false);
      },
    );
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    ask(draft);
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      ask(draft);
    }
  }

  function startOver() {
    controller.current?.abort();
    setEntries([]);
    setSessionId(null);
    setStartedAt(new Date().toISOString());
    setFailed(false);
    setSending(false);
  }

  const started = entries.length > 0;
  // Green from the start; red once a question has failed, until the next one is answered.
  const status = failed ? "offline" : "online";
  const statusLabel = status === "online" ? MESSAGES.online : MESSAGES.offline;

  return (
    <div className="orbi">
      <header className="orbi__header">
        <div className="orbi__brand">
          <span className="orbi__logo" aria-hidden="true">
            <OrbiMark />
          </span>
          <div className="orbi__name-block">
            <h2 className="orbi__name" id={titleId}>
              {MESSAGES.name}
            </h2>
            <p className="orbi__role">{MESSAGES.role}</p>
          </div>
          <div className="orbi__header-actions">
            <span
              className={`orbi__status orbi__status--${status}`}
              role="img"
              aria-label={statusLabel}
              title={statusLabel}
            />
            {started && (
              <button
                type="button"
                className="orbi__icon-button"
                aria-label={MESSAGES.newChat}
                title={MESSAGES.newChat}
                onClick={startOver}
              >
                <HeaderIcon d="M12 5v14M5 12h14" />
              </button>
            )}
            {onClose && (
              <button type="button" className="orbi__icon-button" aria-label={MESSAGES.close} onClick={onClose}>
                <HeaderIcon d="M6.5 6.5l11 11M17.5 6.5l-11 11" />
              </button>
            )}
          </div>
        </div>
        {!started && (
          <>
            <p className="orbi__headline">{MESSAGES.headline}</p>
            <p className="orbi__tagline">{MESSAGES.tagline}</p>
          </>
        )}
      </header>

      <div className="orbi__body">
        <div className="orbi__message orbi__message--assistant">
          <MessageMeta name={MESSAGES.name} time={timeOf(startedAt)} />
          <p className="orbi__text">{MESSAGES.greeting}</p>
        </div>

        {!started && (
          <ul className="orbi__actions">
            {QUICK_ACTIONS.map((action) => (
              <li key={action.key}>
                <button type="button" className="orbi__action" onClick={() => ask(action.question)}>
                  <ActionIcon kind={action.key} />
                  <span className="orbi__action-title">{action.title}</span>
                  {" "}
                  <span className="orbi__action-detail">{action.detail}</span>
                </button>
              </li>
            ))}
          </ul>
        )}

        <div className="orbi__log" role="log" aria-live="polite" aria-label="Conversation">
          {entries.map((entry) =>
            entry.role === "user" ? (
              <div key={entry.id} className="orbi__message orbi__message--user">
                <p className="orbi__bubble">{entry.text}</p>
                {timeOf(entry.at) && <span className="orbi__time">{timeOf(entry.at)}</span>}
              </div>
            ) : (
              <AssistantMessage key={entry.id} reply={entry.reply} time={timeOf(entry.at)} />
            ),
          )}
          {sending && (
            <p className="orbi__thinking" role="status">
              {MESSAGES.thinking}
            </p>
          )}
          <div ref={endRef} />
        </div>

        {failed && (
          <p className="orbi__error" role="alert">
            {MESSAGES.unavailable}
          </p>
        )}
      </div>

      <form className="orbi__form" onSubmit={submit}>
        <label className="visually-hidden" htmlFor={inputId}>
          {MESSAGES.label}
        </label>
        <div className="orbi__input-pill">
          <textarea
            id={inputId}
            className="orbi__input"
            rows={1}
            maxLength={MAX_MESSAGE}
            placeholder={MESSAGES.placeholder}
            aria-describedby={hintId}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={onKeyDown}
          />
          <button type="submit" className="orbi__send" aria-label={MESSAGES.send} disabled={sending || !draft.trim()}>
            <svg viewBox="0 0 24 24" width="28" height="28" aria-hidden="true" focusable="false">
              <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" strokeWidth="2" />
              <path d="M12 17V8m-4 4 4-4 4 4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </button>
        </div>
        <p className="visually-hidden" id={hintId}>
          {MESSAGES.hint}
        </p>
      </form>

    </div>
  );
}

function MessageMeta({ name, time }: { name: string; time: string | null }) {
  return (
    <div className="orbi__meta">
      <span className="orbi__avatar" aria-hidden="true">
        <OrbiMark />
      </span>
      <span className="orbi__meta-name">{name}</span>
      {time && <span className="orbi__time">{time}</span>}
    </div>
  );
}

function AssistantMessage({ reply, time }: { reply: ChatReply; time: string | null }) {
  return (
    <div className="orbi__message orbi__message--assistant">
      <MessageMeta name={MESSAGES.name} time={time} />
      <p className="orbi__text">
        {reply.reply}
        {reply.ai_generated && <span className="orbi__ai">{MESSAGES.ai}</span>}
      </p>
      {reply.agents.length > 0 && (
        <p className="orbi__agents">
          {MESSAGES.answeredBy}{" "}
          {reply.agents.map((agent) => (
            <span key={agent.agent} className={`orbi__agent orbi__agent--${agent.status}`}>
              {agent.label}: {STATUS_LABELS[agent.status]}
            </span>
          ))}
        </p>
      )}
      {reply.figures.length > 0 && (
        <details className="orbi__figures">
          <summary>
            {MESSAGES.figures} ({reply.figures.length})
          </summary>
          <dl>
            {reply.figures.map((figure) => (
              <div key={figure.key} className="orbi__figure">
                <dt>{figure.label}</dt>
                <dd>{figure.display}</dd>
              </div>
            ))}
          </dl>
        </details>
      )}
    </div>
  );
}

/** The header's + and × icons: the same size and stroke, so they match. */
function HeaderIcon({ d }: { d: string }) {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true" focusable="false">
      <path d={d} fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
    </svg>
  );
}

/** ORBI's mark: a core with a broken orbit and a satellite. */
export function OrbiMark() {
  return (
    <svg viewBox="0 0 24 24" width="100%" height="100%" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" focusable="false">
      <circle cx="12" cy="12" r="2.6" />
      <path d="M19.4 10.2A7.6 7.6 0 1 1 13.8 4.6" />
      <circle cx="18.2" cy="5.8" r="1.4" />
    </svg>
  );
}

function ActionIcon({ kind }: { kind: (typeof QUICK_ACTIONS)[number]["key"] }) {
  const paths: Record<typeof kind, ReactNode> = {
    delivery: (
      <>
        <path d="M3 6h11v10H3z" />
        <path d="M14 10h4l3 3v3h-7" />
        <circle cx="7" cy="17.5" r="1.6" />
        <circle cx="17" cy="17.5" r="1.6" />
      </>
    ),
    risk: (
      <>
        <path d="M12 4 21 19H3Z" />
        <path d="M12 10v4" />
        <path d="M12 16.8v.2" />
      </>
    ),
    demand: (
      <>
        <path d="M4 4v16h16" />
        <path d="m7 15 4-4 3 3 5-6" />
      </>
    ),
    stock: (
      <>
        <path d="M3 9.5 12 4l9 5.5V20H3Z" />
        <path d="M7 20v-7h10v7" />
        <path d="M7 16.5h10" />
      </>
    ),
  };
  return (
    <svg
      className="orbi__action-icon"
      viewBox="0 0 24 24"
      width="26"
      height="26"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      {paths[kind]}
    </svg>
  );
}
