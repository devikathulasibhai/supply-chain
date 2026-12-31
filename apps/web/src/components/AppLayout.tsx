import { useId, useState, type ReactNode } from "react";
import { useAuth } from "../features/auth/AuthContext.ts";
import ChatWidget from "../features/chat/ChatWidget.tsx";

interface NavItem {
  label: string;
  /** Only pages that exist have a link; the rest are shown but not clickable. */
  href?: string;
}

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", href: "/" },
  { label: "At-risk orders", href: "/risks/orders" },
  { label: "Orders" },
  { label: "Products" },
  { label: "Sellers" },
  { label: "Inventory" },
];

interface AppLayoutProps {
  /** The page title shown in the header bar; also marks the active menu item. */
  title: string;
  children: ReactNode;
}

/**
 * The app frame: navigation sidebar on the left, header bar and content on the right, and
 * the assistant's chat button at the bottom right of every page.
 */
export default function AppLayout({ title, children }: AppLayoutProps) {
  const navId = useId();
  // Only matters on small screens, where the menu collapses behind the button (app.css).
  const [menuOpen, setMenuOpen] = useState(false);
  // Only set while sign-in is on (features/auth/AuthGate.tsx).
  const auth = useAuth();

  return (
    <div className="app-shell">
      <aside className="sidebar" data-open={menuOpen}>
        <div className="sidebar__top">
          <div className="sidebar__brand">
            <span className="sidebar__logo" aria-hidden="true">
              SC
            </span>
            <h1 className="sidebar__title">Supply Chain</h1>
          </div>
          <button
            type="button"
            className="sidebar__menu-button"
            aria-expanded={menuOpen}
            aria-controls={navId}
            onClick={() => setMenuOpen((open) => !open)}
          >
            <span className="sidebar__menu-icon" aria-hidden="true" />
            Menu
          </button>
        </div>
        <nav id={navId} className="nav" aria-label="Main">
          <ul className="nav__list">
            {NAV_ITEMS.map((item) => (
              <li key={item.label}>
                {item.href ? (
                  <a
                    className="nav__link"
                    href={item.href}
                    aria-current={item.label === title ? "page" : undefined}
                    onClick={() => setMenuOpen(false)}
                  >
                    {item.label}
                  </a>
                ) : (
                  <span className="nav__placeholder" aria-disabled="true">
                    {item.label}
                  </span>
                )}
              </li>
            ))}
          </ul>
        </nav>
      </aside>
      <div className="main">
        <header className="page-header">
          <h2 className="page-header__title">{title}</h2>
          {auth && (
            <div className="page-header__user">
              <span>Signed in as {auth.username}</span>
              <button type="button" className="button" onClick={auth.signOut}>
                Sign out
              </button>
            </div>
          )}
        </header>
        <main className="page-content">{children}</main>
      </div>
      <ChatWidget />
    </div>
  );
}
