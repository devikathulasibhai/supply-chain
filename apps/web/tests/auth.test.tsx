// Sign-in: the gate, the login page and signing out (apps/api/app/modules/auth/router.py).
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import AppLayout from "../src/components/AppLayout.tsx";
import { fetchSession, login } from "../src/features/auth/api.ts";
import AuthGate from "../src/features/auth/AuthGate.tsx";
import UserMenu from "../src/features/auth/UserMenu.tsx";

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
  test("with sign-in off the app is shown straight away, without an account menu", async () => {
    stubFetch(() => json({ enabled: false, username: null }));
    renderGate();
    expect(await screen.findByText("Dashboard content")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Account menu/ })).toBeNull();
    expect(screen.queryByText(/Sign out/)).toBeNull();
  });

  test("signed out: only the sign-in page is shown, not the app", async () => {
    stubFetch(() => json(SIGNED_OUT));
    renderGate();
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeTruthy();
    expect(screen.queryByText("Dashboard content")).toBeNull();
    expect(field("Password").type).toBe("password");
    expect(field("Password").autocomplete).toBe("current-password");
  });

  test("a valid sign-in shows the app with the account menu", async () => {
    stubFetch((url) => (url === "/api/auth/login" ? json(SIGNED_IN) : json(SIGNED_OUT)));
    renderGate();
    await screen.findByRole("heading", { name: "Sign in" });

    fillAndSubmit("  planner ", "correct");

    expect(await screen.findByText("Dashboard content")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Account menu for planner" })).toBeTruthy();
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
    fireEvent.click(await screen.findByRole("button", { name: "Account menu for planner" }));
    fireEvent.click(screen.getByRole("menuitem", { name: "Sign out" }));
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

describe("UserMenu", () => {
  function renderMenu(signOut = vi.fn()) {
    render(
      <div>
        <p>Outside</p>
        <UserMenu auth={{ username: "planner", signOut }} />
      </div>,
    );
    return { signOut, button: screen.getByRole("button", { name: "Account menu for planner" }) };
  }

  test("a round profile button that says it opens a menu; the menu is closed at first", () => {
    const { button } = renderMenu();
    expect(button.getAttribute("aria-haspopup")).toBe("menu");
    expect(button.getAttribute("aria-expanded")).toBe("false");
    expect(screen.queryByRole("menu")).toBeNull();
  });

  test("a click opens the menu with the user, then Sign out, focused; a second click closes it", () => {
    const { button } = renderMenu();
    fireEvent.click(button);
    const menu = screen.getByRole("menu", { name: "Account" });
    expect(button.getAttribute("aria-expanded")).toBe("true");
    expect(button.getAttribute("aria-controls")).toBe(menu.id);
    expect(screen.getByText("Signed in as").nextElementSibling?.textContent).toBe("planner");
    const item = within(menu).getByRole("menuitem", { name: "Sign out" });
    expect(within(menu).getAllByRole("menuitem")).toHaveLength(1);
    expect(document.activeElement).toBe(item);
    // No email is shown: the session has none.
    expect(screen.queryByText(/@/)).toBeNull();

    fireEvent.click(button);
    expect(screen.queryByRole("menu")).toBeNull();
    expect(button.getAttribute("aria-expanded")).toBe("false");
  });

  test("Esc closes the menu and returns focus to the button", () => {
    const { button } = renderMenu();
    fireEvent.click(button);
    fireEvent.keyDown(screen.getByRole("menuitem", { name: "Sign out" }), { key: "Escape" });
    expect(screen.queryByRole("menu")).toBeNull();
    expect(document.activeElement).toBe(button);
  });

  test("a press outside closes the menu; a press inside does not", () => {
    const { button } = renderMenu();
    fireEvent.click(button);
    fireEvent.pointerDown(screen.getByText("Signed in as"));
    expect(screen.getByRole("menu")).toBeTruthy();
    fireEvent.pointerDown(screen.getByText("Outside"));
    expect(screen.queryByRole("menu")).toBeNull();
  });

  test("Arrow Down on the button opens the menu; Tab closes it", () => {
    const { button } = renderMenu();
    fireEvent.keyDown(button, { key: "ArrowDown" });
    const item = screen.getByRole("menuitem", { name: "Sign out" });
    expect(document.activeElement).toBe(item);
    fireEvent.keyDown(item, { key: "Tab" });
    expect(screen.queryByRole("menu")).toBeNull();
  });

  test("Sign out closes the menu and calls the existing sign-out once", () => {
    const { signOut, button } = renderMenu();
    fireEvent.click(button);
    fireEvent.click(screen.getByRole("menuitem", { name: "Sign out" }));
    expect(signOut).toHaveBeenCalledTimes(1);
    expect(screen.queryByRole("menu")).toBeNull();
  });

  test("there is one place to sign out: no separate Sign out button in the header", async () => {
    stubFetch(() => json(SIGNED_IN));
    renderGate();
    await screen.findByText("Dashboard content");
    expect(screen.queryByRole("button", { name: "Sign out" })).toBeNull();
    expect(screen.queryByText(/Sign out/)).toBeNull();
  });
});
