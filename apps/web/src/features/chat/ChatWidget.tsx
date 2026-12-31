import { useEffect, useId, useRef, useState } from "react";
import ChatPanel, { OrbiMark } from "./ChatPanel.tsx";
import { loadChatOpen, saveChatOpen } from "./storage.ts";

const MESSAGES = {
  toggle: "Chat with the assistant",
};

/**
 * The chatbot on every page: a round button at the bottom right that opens it in a small
 * window above the page. The panel stays mounted while closed, so a question being asked
 * still gets its reply and the conversation is kept; it is also saved for the next page.
 */
export default function ChatWidget() {
  const [open, setOpen] = useState(loadChatOpen);
  const windowId = useId();
  const titleId = useId();
  const toggleRef = useRef<HTMLButtonElement | null>(null);
  const windowRef = useRef<HTMLDivElement | null>(null);
  // Focus moves only when the user opens or closes it, not when a page loads with it open.
  const moveFocus = useRef(false);

  useEffect(() => {
    saveChatOpen(open);
    const panel = windowRef.current;
    if (open && panel) {
      const body = panel.querySelector<HTMLElement>(".orbi__body");
      const hasMessages = Boolean(panel.querySelector(".orbi__log .orbi__message"));
      if (body) body.scrollTop = hasMessages ? body.scrollHeight : 0; // newest message, or the greeting
    }
    if (!moveFocus.current) return;
    moveFocus.current = false;
    if (open) panel?.querySelector<HTMLTextAreaElement>("textarea")?.focus();
    else toggleRef.current?.focus();
  }, [open]);

  useEffect(() => {
    if (!open) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== "Escape" || event.defaultPrevented) return;
      setVisible(false);
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [open]);

  function setVisible(next: boolean) {
    moveFocus.current = true;
    setOpen(next);
  }

  return (
    <div className="chat-widget">
      <div
        id={windowId}
        ref={windowRef}
        className="chat-widget__window"
        role="dialog"
        aria-labelledby={titleId}
        hidden={!open}
      >
        <ChatPanel titleId={titleId} onClose={() => setVisible(false)} />
      </div>
      <button
        ref={toggleRef}
        type="button"
        className="chat-widget__toggle"
        aria-label={MESSAGES.toggle}
        aria-expanded={open}
        aria-controls={windowId}
        onClick={() => setVisible(!open)}
      >
        <span className="chat-widget__mark" aria-hidden="true">
          <OrbiMark />
        </span>
      </button>
    </div>
  );
}
