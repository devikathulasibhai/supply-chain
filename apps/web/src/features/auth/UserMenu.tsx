import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import type { Auth } from "./AuthContext.ts";

interface UserMenuProps {
  /** The signed-in user. The session holds only a username, so no email is shown. */
  auth: Auth;
}

/**
 * The header's profile button and its menu: the signed-in user, then "Sign out" (the app's
 * one place to sign out). A menu button (WAI-ARIA APG): Enter, Space or Arrow Down opens it
 * with focus on its first item; Esc, Tab, a click outside or the button again close it.
 */
export default function UserMenu({ auth }: UserMenuProps) {
  const menuId = useId();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const itemsRef = useRef<HTMLButtonElement[]>([]);

  function close(returnFocus: boolean) {
    setOpen(false);
    if (returnFocus) buttonRef.current?.focus();
  }

  // Focus the first item when the menu opens.
  useEffect(() => {
    if (open) itemsRef.current[0]?.focus();
  }, [open]);

  // A press anywhere outside closes the menu (focus stays where the press put it).
  useEffect(() => {
    if (!open) return;
    function onPointerDown(event: PointerEvent) {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener("pointerdown", onPointerDown);
    return () => document.removeEventListener("pointerdown", onPointerDown);
  }, [open]);

  function onButtonKeyDown(event: KeyboardEvent<HTMLButtonElement>) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      setOpen(true);
    }
  }

  function onMenuKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    const items = itemsRef.current.filter(Boolean);
    const index = items.indexOf(document.activeElement as HTMLButtonElement);
    switch (event.key) {
      case "Escape":
        event.preventDefault();
        close(true);
        break;
      case "Tab":
        // Leave the menu in the page's normal order, as a menu is not a tab stop.
        close(false);
        break;
      case "ArrowDown":
        event.preventDefault();
        items[(index + 1) % items.length]?.focus();
        break;
      case "ArrowUp":
        event.preventDefault();
        items[(index - 1 + items.length) % items.length]?.focus();
        break;
      case "Home":
        event.preventDefault();
        items[0]?.focus();
        break;
      case "End":
        event.preventDefault();
        items[items.length - 1]?.focus();
        break;
    }
  }

  return (
    <div className="user-menu" ref={rootRef}>
      <button
        ref={buttonRef}
        type="button"
        className="user-menu__button"
        aria-label={`Account menu for ${auth.username}`}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={open ? menuId : undefined}
        onClick={() => setOpen((now) => !now)}
        onKeyDown={onButtonKeyDown}
      >
        <svg className="user-menu__avatar" viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="8.5" r="3.75" />
          <path d="M4.75 19.5c.9-3.4 3.8-5.5 7.25-5.5s6.35 2.1 7.25 5.5" />
        </svg>
      </button>
      {open && (
        <div className="user-menu__panel" onKeyDown={onMenuKeyDown}>
          <p className="user-menu__who">
            <span className="user-menu__label">Signed in as</span>
            <span className="user-menu__name">{auth.username}</span>
          </p>
          <div id={menuId} className="user-menu__menu" role="menu" aria-label="Account">
            <button
              ref={(node) => {
                if (node) itemsRef.current[0] = node;
              }}
              type="button"
              role="menuitem"
              className="user-menu__item"
              onClick={() => {
                setOpen(false);
                auth.signOut();
              }}
            >
              <svg className="user-menu__item-icon" viewBox="0 0 24 24" aria-hidden="true">
                <path d="M9.5 20.5H5.75A1.75 1.75 0 0 1 4 18.75V5.25A1.75 1.75 0 0 1 5.75 3.5H9.5" />
                <path d="M15.5 16.5 20 12l-4.5-4.5M20 12H9.5" />
              </svg>
              Sign out
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
