import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import LoginPage from "../../pages/LoginPage.tsx";
import { fetchSession, logout, type SessionState } from "./api.ts";
import { AuthContext } from "./AuthContext.ts";
import { clearStoredChat } from "../chat/storage.ts";

type State =
  | { status: "checking" }
  | { status: "unreachable" }
  | { status: "ready"; session: SessionState };

/**
 * Shows the sign-in page until the server has a session for this browser, then the app.
 * When the server has no account set up, the app is shown straight away, as before.
 */
export default function AuthGate({ children }: { children: ReactNode }) {
  const [state, setState] = useState<State>({ status: "checking" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    fetchSession(controller.signal).then(
      (session) => setState({ status: "ready", session }),
      (error: unknown) => {
        if (!controller.signal.aborted && !(error instanceof DOMException && error.name === "AbortError")) {
          setState({ status: "unreachable" });
        }
      },
    );
    return () => controller.abort();
  }, [attempt]);

  const signOut = useCallback(() => {
    logout()
      .catch(() => undefined) // the cookie may already be gone; show sign-in either way
      .finally(() => {
        clearStoredChat(); // the next person to sign in starts with no conversation
        setState({ status: "ready", session: { enabled: true, username: null } });
      });
  }, []);

  const session = state.status === "ready" ? state.session : null;
  const auth = useMemo(
    () => (session?.enabled && session.username ? { username: session.username, signOut } : null),
    [session, signOut],
  );

  if (state.status === "checking") {
    return <div className="login" aria-busy="true" />;
  }
  if (state.status === "unreachable") {
    return (
      <div className="login">
        <section className="card login__card">
          <p role="alert">The app cannot reach the server right now.</p>
          <button
            type="button"
            className="button"
            onClick={() => {
              setState({ status: "checking" });
              setAttempt((n) => n + 1);
            }}
          >
            Try again
          </button>
        </section>
      </div>
    );
  }
  if (state.session.enabled && state.session.username === null) {
    return <LoginPage onSignedIn={(next) => setState({ status: "ready", session: next })} />;
  }
  return <AuthContext.Provider value={auth}>{children}</AuthContext.Provider>;
}
