import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { ChatError, sendChat, type ChatReply } from "../src/features/chat/api.ts";
import ChatPanel, { SAMPLE_QUESTIONS } from "../src/features/chat/ChatPanel.tsx";
import AppLayout from "../src/components/AppLayout.tsx";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const REPLY: ChatReply = {
  session_id: "a".repeat(32),
  kind: "answer",
  reply: "6,096 orders placed from 1 June 2026 to 30 June 2026 were delivered.",
  agents: [{ agent: "delivery", label: "Orders & delivery", status: "answered" }],
  figures: [{ key: "delivery.delivery_1.delivered", label: "Orders placed in the period and delivered", display: "6,096" }],
  ai_generated: true,
  data_date: "2026-06-30",
};

function respond(...bodies: Array<{ status?: number; body: unknown }>) {
  const fetchMock = vi.fn();
  for (const { status = 200, body } of bodies) {
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(body), { status }));
  }
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function type(text: string) {
  fireEvent.change(screen.getByLabelText("Your question"), { target: { value: text } });
}

describe("sendChat", () => {
  test("posts the message and session ID and returns the reply", async () => {
    const fetchMock = respond({ body: REPLY });
    const reply = await sendChat("Delivered?", null);
    expect(reply).toEqual(REPLY);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/chat");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual({ session_id: null, message: "Delivered?" });
  });

  test("rejects with ChatError on a 503 or a wrong-shape body", async () => {
    respond({ status: 503, body: { detail: { code: "CHAT_UNAVAILABLE" } } });
    await expect(sendChat("x", null)).rejects.toBeInstanceOf(ChatError);
    respond({ body: { reply: 3 } });
    await expect(sendChat("x", null)).rejects.toBeInstanceOf(ChatError);
  });

  test("rejects with ChatError when the network fails", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("offline")));
    await expect(sendChat("x", null)).rejects.toBeInstanceOf(ChatError);
  });
});

describe("ChatPanel", () => {
  test("shows sample questions before the first message", () => {
    render(<ChatPanel />);
    for (const question of SAMPLE_QUESTIONS) {
      expect(screen.getByRole("button", { name: question })).toBeTruthy();
    }
  });

  test("sends a question, shows a loading state, then the reply with its agents, figures and AI label", async () => {
    let resolve: (value: Response) => void = () => {};
    vi.stubGlobal("fetch", vi.fn().mockReturnValue(new Promise<Response>((r) => (resolve = r))));
    render(<ChatPanel />);
    type("How many orders were delivered this month?");
    fireEvent.click(screen.getByRole("button", { name: "Send" }));

    expect(screen.getByRole("status").textContent).toBe("Asking the agents…");
    expect((screen.getByRole("button", { name: "Send" }) as HTMLButtonElement).disabled).toBe(true);
    const log = screen.getByRole("log");
    expect(within(log).getByText("How many orders were delivered this month?")).toBeTruthy();

    await act(async () => resolve(new Response(JSON.stringify(REPLY))));
    expect(within(log).getByText(/6,096 orders placed/)).toBeTruthy();
    expect(within(log).getByText("AI-generated")).toBeTruthy();
    expect(within(log).getByText("Orders & delivery: answered")).toBeTruthy();
    expect(within(log).getByText("Figures used (1)")).toBeTruthy();
    expect(within(log).getByText("Orders placed in the period and delivered")).toBeTruthy();
    expect(screen.queryByRole("status")).toBeNull();
  });

  test("sends the session ID it was given with the next question", async () => {
    const fetchMock = respond({ body: REPLY }, { body: { ...REPLY, reply: "In May, 6,749." } });
    render(<ChatPanel />);
    fireEvent.click(screen.getByRole("button", { name: SAMPLE_QUESTIONS[0] }));
    await screen.findByText(/6,096 orders placed/);
    type("And in May?");
    fireEvent.keyDown(screen.getByLabelText("Your question"), { key: "Enter" });
    await screen.findByText("In May, 6,749.");
    expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toEqual({ session_id: REPLY.session_id, message: "And in May?" });
  });

  test("shows a failed agent and no AI label for a fixed reply", async () => {
    respond({
      body: {
        ...REPLY,
        kind: "out_of_scope",
        reply: "I can only answer questions about this supply chain data.",
        agents: [],
        figures: [],
        ai_generated: false,
      },
    });
    render(<ChatPanel />);
    type("Write me a poem");
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    await screen.findByText("I can only answer questions about this supply chain data.");
    expect(screen.queryByText("AI-generated")).toBeNull();
  });

  test("marks an agent that could not answer", async () => {
    respond({
      body: { ...REPLY, agents: [...REPLY.agents, { agent: "stock", label: "Inventory", status: "failed" }] },
    });
    render(<ChatPanel />);
    fireEvent.click(screen.getByRole("button", { name: SAMPLE_QUESTIONS[0] }));
    expect(await screen.findByText("Inventory: could not answer")).toBeTruthy();
  });

  test("on an error, says the assistant is unavailable and keeps the question to send again", async () => {
    respond({ status: 503, body: { detail: { code: "CHAT_UNAVAILABLE" } } });
    render(<ChatPanel />);
    type("Delivered this month?");
    fireEvent.click(screen.getByRole("button", { name: "Send" }));
    expect((await screen.findByRole("alert")).textContent).toContain("The assistant is not available right now");
    expect((screen.getByLabelText("Your question") as HTMLTextAreaElement).value).toBe("Delivered this month?");
  });

  test("does not send a blank question", () => {
    const fetchMock = respond({ body: REPLY });
    render(<ChatPanel />);
    type("   ");
    expect((screen.getByRole("button", { name: "Send" }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.keyDown(screen.getByLabelText("Your question"), { key: "Enter" });
    expect(fetchMock).not.toHaveBeenCalled();
  });

  test("a new conversation clears the messages and the session", async () => {
    const fetchMock = respond({ body: REPLY }, { body: REPLY });
    render(<ChatPanel />);
    fireEvent.click(screen.getByRole("button", { name: SAMPLE_QUESTIONS[0] }));
    await screen.findByText(/6,096 orders placed/);
    fireEvent.click(screen.getByRole("button", { name: "New conversation" }));
    expect(screen.queryByText(/6,096 orders placed/)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: SAMPLE_QUESTIONS[0] }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(2));
    expect(JSON.parse(fetchMock.mock.calls[1][1].body).session_id).toBeNull();
  });
});

test("the menu links to the assistant", () => {
  render(
    <AppLayout title="Assistant">
      <p>content</p>
    </AppLayout>,
  );
  const link = screen.getByRole("link", { name: "Assistant" });
  expect(link.getAttribute("href")).toBe("/chat");
  expect(link.getAttribute("aria-current")).toBe("page");
});
