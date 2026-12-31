import { useId, useState, type FormEvent } from "react";
import { LOGIN_MESSAGES, LoginError, login, type SessionState } from "../features/auth/api.ts";

interface LoginPageProps {
  onSignedIn: (session: SessionState) => void;
}

/** The sign-in form shown before any page while sign-in is on. */
export default function LoginPage({ onSignedIn }: LoginPageProps) {
  const headingId = useId();
  const errorId = useId();
  const usernameId = useId();
  const passwordId = useId();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    if (!username.trim() || !password) {
      setError("Enter your username and password.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      onSignedIn(await login(username.trim(), password));
    } catch (caught) {
      setError(LOGIN_MESSAGES[caught instanceof LoginError ? caught.kind : "unavailable"]);
      setPassword("");
      setBusy(false);
    }
  }

  return (
    <div className="login">
      <section className="card login__card" aria-labelledby={headingId}>
        <div className="login__brand">
          <span className="sidebar__logo" aria-hidden="true">
            SC
          </span>
          <span className="login__product">Supply Chain</span>
        </div>
        <h1 id={headingId} className="login__title">
          Sign in
        </h1>
        <form className="login__form" onSubmit={submit} noValidate>
          <div className="field">
            <label htmlFor={usernameId}>Username</label>
            <input
              id={usernameId}
              name="username"
              autoComplete="username"
              value={username}
              maxLength={200}
              autoFocus
              aria-describedby={error ? errorId : undefined}
              onChange={(event) => setUsername(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor={passwordId}>Password</label>
            <input
              id={passwordId}
              name="password"
              type="password"
              autoComplete="current-password"
              value={password}
              maxLength={200}
              aria-describedby={error ? errorId : undefined}
              onChange={(event) => setPassword(event.target.value)}
            />
          </div>
          {error && (
            <p id={errorId} className="login__error" role="alert">
              {error}
            </p>
          )}
          <button type="submit" className="button button--primary login__submit" disabled={busy}>
            {busy ? "Signing in…" : "Sign in"}
          </button>
        </form>
      </section>
    </div>
  );
}
