// Sign-in API (apps/api/app/modules/auth/router.py).

export interface SessionState {
  /** False when the server has no account set up: the app is open to everyone. */
  enabled: boolean;
  /** The signed-in username, or null when no one is signed in. */
  username: string | null;
}

export type LoginErrorKind = "invalid" | "too-many" | "unavailable";

export class LoginError extends Error {
  constructor(readonly kind: LoginErrorKind) {
    super(kind);
    this.name = "LoginError";
  }
}

export const LOGIN_MESSAGES: Record<LoginErrorKind, string> = {
  invalid: "Wrong username or password.",
  "too-many": "Too many failed sign-ins. Try again in 15 minutes.",
  unavailable: "Sign-in is not available right now. Try again.",
};

function isSession(value: unknown): value is SessionState {
  if (typeof value !== "object" || value === null) return false;
  const { enabled, username } = value as Record<string, unknown>;
  return typeof enabled === "boolean" && (username === null || typeof username === "string");
}

/**
 * Who is signed in. A server without the sign-in routes (404) is treated as open, as the
 * app was before sign-in existed; any other failure throws.
 */
export async function fetchSession(signal?: AbortSignal): Promise<SessionState> {
  const response = await fetch("/api/auth/session", { signal, credentials: "same-origin" });
  if (response.status === 404) return { enabled: false, username: null };
  if (!response.ok) throw new Error(`session ${response.status}`);
  const body: unknown = await response.json();
  if (!isSession(body)) throw new Error("session: unexpected answer");
  return body;
}

export async function login(username: string, password: string): Promise<SessionState> {
  let response: Response;
  try {
    response = await fetch("/api/auth/login", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
  } catch {
    throw new LoginError("unavailable");
  }
  if (response.status === 401 || response.status === 422) throw new LoginError("invalid");
  if (response.status === 429) throw new LoginError("too-many");
  if (!response.ok) throw new LoginError("unavailable");
  const body: unknown = await response.json().catch(() => null);
  if (!isSession(body)) throw new LoginError("unavailable");
  return body;
}

export async function logout(): Promise<void> {
  await fetch("/api/auth/logout", { method: "POST", credentials: "same-origin" });
}
