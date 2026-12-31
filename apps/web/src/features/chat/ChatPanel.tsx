import { useEffect, useId, useRef, useState, type FormEvent, type KeyboardEvent } from "react";
import { ChatError, MAX_MESSAGE, sendChat, STATUS_LABELS, type ChatReply } from "./api.ts";

const MESSAGES = {
  intro:
    "Ask about orders, deliveries, delivery risk, demand and stock. Answers use the data as of 30 June 2026. Every number comes from the data; the wording is written by AI. Stock comes from a separate inventory sample.",
  label: "Your question",
  placeholder: "For example: How many orders were delivered this month?",
  send: "Send",
  newChat: "New conversation",
  thinking: "Asking the agents…",
  unavailable: "The assistant is not available right now. Try again in a moment.",
  ai: "AI-generated",
  answeredBy: "Agents:",
  figures: "Figures used",
  try: "Try asking:",
};

/** Sample questions: one for each agent, and one that needs two of them. */
export const SAMPLE_QUESTIONS = [
  "How many orders were delivered this month?",
  "How many High-risk orders are there?",
  "How much stock will we need next month?",
  "What is the stock balance of product P0001?",
  "Is our stock enough for next month?",
];

type Entry = { id: number; role: "user"; text: string } | { id: number; role: "assistant"; reply: ChatReply };

/**
 * The chatbot: the user's questions and the master agent's replies, newest last. The
 * conversation lives on the server, in memory only; this keeps its ID and what is shown.
 */
export default function ChatPanel() {
  const [entries, setEntries] = useState<Entry[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState(false);
  const controller = useRef<AbortController | null>(null);
  const nextId = useRef(1);
  const endRef = useRef<HTMLDivElement | null>(null);
  const inputId = useId();
  const hintId = useId();

  // Leaving the page aborts a pending question.
  useEffect(() => () => controller.current?.abort(), []);

  useEffect(() => {
    endRef.current?.scrollIntoView?.({ block: "nearest" });
  }, [entries, sending]);

  function ask(question: string) {
    const text = question.trim();
    if (!text || sending) return;
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    setEntries((list) => [...list, { id: nextId.current++, role: "user", text }]);
    setDraft("");
    setFailed(false);
    setSending(true);
    sendChat(text, sessionId, current.signal).then(
      (reply) => {
        if (controller.current !== current) return;
        setSessionId(reply.session_id);
        setEntries((list) => [...list, { id: nextId.current++, role: "assistant", reply }]);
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
    setFailed(false);
    setSending(false);
  }

  return (
    <section className="card chat" aria-label="Assistant">
      <div className="chat__top">
        <p className="demand__note">{MESSAGES.intro}</p>
        {entries.length > 0 && (
          <button type="button" className="button" onClick={startOver}>
            {MESSAGES.newChat}
          </button>
        )}
      </div>

      {entries.length === 0 && (
        <div className="chat__samples">
          <p className="chat__samples-heading">{MESSAGES.try}</p>
          <ul className="chat__sample-list">
            {SAMPLE_QUESTIONS.map((question) => (
              <li key={question}>
                <button type="button" className="chat__sample" onClick={() => ask(question)}>
                  {question}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="chat__log" role="log" aria-live="polite" aria-label="Conversation">
        {entries.map((entry) =>
          entry.role === "user" ? (
            <div key={entry.id} className="chat__message chat__message--user">
              <p className="chat__text">{entry.text}</p>
            </div>
          ) : (
            <AssistantMessage key={entry.id} reply={entry.reply} />
          ),
        )}
        {sending && (
          <p className="chat__thinking" role="status">
            {MESSAGES.thinking}
          </p>
        )}
        <div ref={endRef} />
      </div>

      {failed && (
        <p className="notice--error" role="alert">
          {MESSAGES.unavailable}
        </p>
      )}

      <form className="chat__form" onSubmit={submit}>
        <label className="chat__label" htmlFor={inputId}>
          {MESSAGES.label}
        </label>
        <div className="chat__row">
          <textarea
            id={inputId}
            className="chat__input"
            rows={2}
            maxLength={MAX_MESSAGE}
            placeholder={MESSAGES.placeholder}
            aria-describedby={hintId}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            onKeyDown={onKeyDown}
          />
          <button type="submit" className="button button--primary" disabled={sending || !draft.trim()}>
            {MESSAGES.send}
          </button>
        </div>
        <p className="chat__hint" id={hintId}>
          Press Enter to send, Shift+Enter for a new line.
        </p>
      </form>
    </section>
  );
}

function AssistantMessage({ reply }: { reply: ChatReply }) {
  return (
    <div className="chat__message chat__message--assistant">
      <p className="chat__text">
        {reply.reply}
        {reply.ai_generated && <span className="outlook-agent__ai">{MESSAGES.ai}</span>}
      </p>
      {reply.agents.length > 0 && (
        <p className="chat__agents">
          {MESSAGES.answeredBy}{" "}
          {reply.agents.map((agent) => (
            <span key={agent.agent} className={`chat__agent chat__agent--${agent.status}`}>
              {agent.label}: {STATUS_LABELS[agent.status]}
            </span>
          ))}
        </p>
      )}
      {reply.figures.length > 0 && (
        <details className="chat__figures">
          <summary>
            {MESSAGES.figures} ({reply.figures.length})
          </summary>
          <dl>
            {reply.figures.map((figure) => (
              <div key={figure.key} className="chat__figure">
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
