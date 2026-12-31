import type { ChatReply } from "./api.ts";

/** `at` is when the message was sent or received (ISO 8601), shown next to it. */
export type Entry =
  | { id: number; role: "user"; text: string; at?: string }
  | { id: number; role: "assistant"; reply: ChatReply; at?: string };

export interface StoredChat {
  entries: Entry[];
  sessionId: string | null;
  draft: string;
  /** When the conversation was started (ISO 8601): the time shown on the greeting. */
  startedAt: string;
}

/**
 * Menu links load a whole new page, so the conversation shown is kept in this tab's
 * sessionStorage to carry it from page to page. The conversation itself stays on the
 * server, in memory only; this holds only what is on screen and the session ID.
 */
const CHAT_KEY = "supply-chain.chat";
const OPEN_KEY = "supply-chain.chat-open";

function storage(): Storage | null {
  try {
    return window.sessionStorage;
  } catch {
    return null; // storage blocked: the conversation then lasts only as long as the page
  }
}

function isEntry(value: unknown): value is Entry {
  if (typeof value !== "object" || value === null) return false;
  const entry = value as Record<string, unknown>;
  if (typeof entry.id !== "number") return false;
  if (entry.at !== undefined && typeof entry.at !== "string") return false;
  if (entry.role === "user") return typeof entry.text === "string";
  if (entry.role === "assistant") {
    const reply = entry.reply as Record<string, unknown> | null;
    return (
      typeof reply === "object" &&
      reply !== null &&
      typeof reply.reply === "string" &&
      Array.isArray(reply.agents) &&
      Array.isArray(reply.figures)
    );
  }
  return false;
}

function empty(): StoredChat {
  return { entries: [], sessionId: null, draft: "", startedAt: new Date().toISOString() };
}

/**
 * The conversation saved by the last page. A question still waiting for its reply when
 * that page was left was never answered: it is taken off the list and put back in the box.
 */
export function loadChat(): StoredChat {
  const raw = storage()?.getItem(CHAT_KEY);
  if (!raw) return empty();
  try {
    const data = JSON.parse(raw) as Record<string, unknown>;
    if (!Array.isArray(data.entries) || !data.entries.every(isEntry)) return empty();
    const entries = [...(data.entries as Entry[])];
    let draft = typeof data.draft === "string" ? data.draft : "";
    const last = entries[entries.length - 1];
    if (last?.role === "user") {
      entries.pop();
      draft = draft || last.text;
    }
    const sessionId = typeof data.sessionId === "string" ? data.sessionId : null;
    const startedAt =
      typeof data.startedAt === "string" && !Number.isNaN(Date.parse(data.startedAt))
        ? data.startedAt
        : new Date().toISOString();
    return { entries, sessionId, draft, startedAt };
  } catch {
    return empty();
  }
}

export function saveChat(chat: StoredChat): void {
  try {
    storage()?.setItem(CHAT_KEY, JSON.stringify(chat));
  } catch {
    // full or blocked: the conversation still lasts for this page
  }
}

export function loadChatOpen(): boolean {
  return storage()?.getItem(OPEN_KEY) === "true";
}

export function saveChatOpen(open: boolean): void {
  try {
    if (open) storage()?.setItem(OPEN_KEY, "true");
    else storage()?.removeItem(OPEN_KEY);
  } catch {
    // as above
  }
}

/** Forget the conversation shown, e.g. on sign-out, so the next person does not see it. */
export function clearStoredChat(): void {
  try {
    storage()?.removeItem(CHAT_KEY);
    storage()?.removeItem(OPEN_KEY);
  } catch {
    // as above
  }
}
