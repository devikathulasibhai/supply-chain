// Sign-in: the gate, the login page and signing out (apps/api/app/modules/auth/router.py).
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import AppLayout from "../src/components/AppLayout.tsx";
import { fetchSession, login } from "../src/features/auth/api.ts";
import AuthGate from "../src/features/auth/AuthGate.tsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

type Route = (url: string, init?: RequestInit) => Response | Promise<Response>;

function stubFetch(route: Route) {
  const mock = vi.fn<typeof fetch>(async (input, init) => route(String(input), init));
  vi.stubGlobal("fetch", mock);
  return mock;
}

const SIGNED_OUT = { enabled: true, username: null };
const SIGNED_IN = { enabled: true, username: "planner" };

function renderGate() {
  return render(
    <AuthGate>
      <AppLayout title="Dashboard">
        <p>Dashboard content</p>
      </AppLayout>
    </AuthGate>,
  );
}

const field = (label: string) => screen.getByLabelText(label) as HTMLInputElement;

function fillAndSubmit(username: string, password: string) {
  fireEvent.change(field("Username"), { target: { value: username } });
  fireEvent.change(field("Password"), { target: { value: password } });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
}

describe("auth api", () => {
  test("a server without the sign-in routes is treated as open", async () => {
    stubFetch(() => json({ detail: "Not Found" }, 404));
    expect(await fetchSession()).toEqual({ enabled: false, username: null });
  });

  test("login sends the username and password as JSON and maps failures to messages", async () => {
    const mock = stubFetch(() => json(SIGNED_IN));
    expect(await login("planner", "pw")).toEqual(SIGNED_IN);
    const [url, init] = mock.mock.calls[0];
    expect(url).toBe("/api/auth/login");
    expect(init?.method).toBe("POST");
    expect(JSON.parse(String(init?.body))).toEqual({ username: "planner", password: "pw" });

    for (const [status, kind] of [[401, "invalid"], [429, "too-many"], [503, "unavailable"]] as const) {
      stubFetch(() => json({ detail: {} }, status));
      await expect(login("a", "b")).rejects.toMatchObject({ kind });
    }
  });
});

describe("AuthGate", () => {
  test("with sign-in off the app is shown straight away, without a Sign out button", async () => {
    stubFetch(() => json({ enabled: false, username: null }));
    renderGate();
    expect(await screen.findByText("Dashboard content")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Sign out" })).toBeNull();
  });

  test("signed out: only the sign-in page is shown, not the app", async () => {
    stubFetch(() => json(SIGNED_OUT));
    renderGate();
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeTruthy();
    expect(screen.queryByText("Dashboard content")).toBeNull();
    expect(field("Password").type).toBe("password");
    expect(field("Password").autocomplete).toBe("current-password");
  });

  test("a valid sign-in shows the app with the user and a Sign out button", async () => {
    stubFetch((url) => (url === "/api/auth/login" ? json(SIGNED_IN) : json(SIGNED_OUT)));
    renderGate();
    await screen.findByRole("heading", { name: "Sign in" });

    fillAndSubmit("  planner ", "correct");

    expect(await screen.findByText("Dashboard content")).toBeTruthy();
    expect(screen.getByText("Signed in as planner")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Sign out" })).toBeTruthy();
  });

  test("the username is sent trimmed", async () => {
    const mock = stubFetch((url) => (url === "/api/auth/login" ? json(SIGNED_IN) : json(SIGNED_OUT)));
    renderGate();
    await screen.findByRole("heading", { name: "Sign in" });
    fillAndSubmit("  planner ", "correct");
    await screen.findByText("Dashboard content");
    const call = mock.mock.calls.find(([url]) => String(url) === "/api/auth/login");
    expect(JSON.parse(String(call?.[1]?.body)).username).toBe("planner");
  });

  test("a wrong password shows the message, clears the password and keeps the app hidden", async () => {
    stubFetch((url) =>
      url === "/api/auth/login"
        ? json({ detail: { code: "INVALID_LOGIN", message: "x" } }, 401)
        : json(SIGNED_OUT),
    );
    renderGate();
    await screen.findByRole("heading", { name: "Sign in" });

    fillAndSubmit("planner", "wrong");

    expect((await screen.findByRole("alert")).textContent).toBe("Wrong username or password.");
    expect(field("Password").value).toBe("");
    expect(field("Username").value).toBe("planner");
    expect(screen.queryByText("Dashboard content")).toBeNull();
  });

  test("empty fields are not sent", async () => {
    const mock = stubFetch(() => json(SIGNED_OUT));
    renderGate();
    await screen.findByRole("heading", { name: "Sign in" });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(screen.getByRole("alert").textContent).toBe("Enter your username and password.");
    expect(mock.mock.calls.map(([url]) => String(url))).toEqual(["/api/auth/session"]);
  });

  test("too many failures show the wait message", async () => {
    stubFetch((url) => (url === "/api/auth/login" ? json({ detail: {} }, 429) : json(SIGNED_OUT)));
    renderGate();
    await screen.findByRole("heading", { name: "Sign in" });
    fillAndSubmit("planner", "wrong");
    expect((await screen.findByRole("alert")).textContent).toBe(
      "Too many failed sign-ins. Try again in 15 minutes.",
    );
  });

  test("signing out calls the server and returns to the sign-in page", async () => {
    const mock = stubFetch((url) => (url === "/api/auth/logout" ? new Response(null, { status: 204 }) : json(SIGNED_IN)));
    renderGate();
    fireEvent.click(await screen.findByRole("button", { name: "Sign out" }));
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeTruthy();
    expect(screen.queryByText("Dashboard content")).toBeNull();
    expect(mock.mock.calls.some(([url, init]) => String(url) === "/api/auth/logout" && init?.method === "POST")).toBe(true);
  });

  test("an unreachable server shows a message and Try again checks again", async () => {
    let calls = 0;
    stubFetch(() => {
      calls += 1;
      if (calls === 1) throw new TypeError("Failed to fetch");
      return json({ enabled: false, username: null });
    });
    renderGate();
    expect((await screen.findByRole("alert")).textContent).toBe("The app cannot reach the server right now.");
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    await waitFor(() => expect(screen.getByText("Dashboard content")).toBeTruthy());
  });
});
