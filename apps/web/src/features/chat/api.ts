// The chatbot: the POST /api/chat contract. The browser never calls OpenAI; the API does.

export type AgentStatus = "answered" | "no_data" | "failed";

export interface AgentAnswer {
  agent: string;
  label: string;
  status: AgentStatus;
}

export interface ShownFigure {
  key: string;
  label: string;
  /** Written by the server from a tool result, never by the AI. */
  display: string;
}

export type ReplyKind = "answer" | "clarify" | "out_of_scope";

export interface ChatReply {
  session_id: string;
  kind: ReplyKind;
  reply: string;
  agents: AgentAnswer[];
  figures: ShownFigure[];
  /** True when the reply's wording was written by the AI (its numbers never are). */
  ai_generated: boolean;
  data_date: string;
}

export const MAX_MESSAGE = 1000;

/** How each agent's status is shown next to its name. */
export const STATUS_LABELS: Readonly<Record<AgentStatus, string>> = {
  answered: "answered",
  no_data: "no data",
  failed: "could not answer",
};

export class ChatError extends Error {
  constructor() {
    super("unavailable");
    this.name = "ChatError";
  }
}

const CHAT_URL = "/api/chat";

/**
 * Send one message. ``sessionId`` is null for a new conversation; the reply gives the ID to
 * send next time. Rejects with ChatError for any failure (a wrong-shape body included), and
 * rethrows an abort unchanged.
 */
export async function sendChat(message: string, sessionId: string | null, signal?: AbortSignal): Promise<ChatReply> {
  let response: Response;
  let body: unknown;
  try {
    response = await fetch(CHAT_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, message }),
      signal,
    });
    body = await response.json();
  } catch (error) {
    if (isAbort(error)) throw error;
    throw new ChatError();
  }
  if (response.ok && isChatReply(body)) return body;
  throw new ChatError();
}

function isAbort(error: unknown): boolean {
  return typeof error === "object" && error !== null && (error as { name?: unknown }).name === "AbortError";
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isAgent(value: unknown): value is AgentAnswer {
  return (
    isRecord(value) &&
    typeof value.agent === "string" &&
    typeof value.label === "string" &&
    (value.status === "answered" || value.status === "no_data" || value.status === "failed")
  );
}

function isFigure(value: unknown): value is ShownFigure {
  return isRecord(value) && typeof value.key === "string" && typeof value.label === "string" && typeof value.display === "string";
}

function isChatReply(value: unknown): value is ChatReply {
  return (
    isRecord(value) &&
    typeof value.session_id === "string" &&
    (value.kind === "answer" || value.kind === "clarify" || value.kind === "out_of_scope") &&
    typeof value.reply === "string" &&
    Array.isArray(value.agents) &&
    value.agents.every(isAgent) &&
    Array.isArray(value.figures) &&
    value.figures.every(isFigure) &&
    typeof value.ai_generated === "boolean" &&
    typeof value.data_date === "string"
  );
}
