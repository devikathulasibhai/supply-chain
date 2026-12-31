import AppLayout from "./components/AppLayout.tsx";
import AtRiskOrdersPage from "./pages/AtRiskOrdersPage.tsx";
import CategoryDemandPage from "./pages/CategoryDemandPage.tsx";
import ChatPage from "./pages/ChatPage.tsx";
import OverviewPage from "./pages/OverviewPage.tsx";
import RisksPage from "./pages/RisksPage.tsx";

const CATEGORY_DEMAND_PREFIX = "/demand/categories/";

/** The category key in /demand/categories/<key>; a malformed escape is passed on as written. */
function categoryKey(path: string): string {
  const raw = path.slice(CATEGORY_DEMAND_PREFIX.length).replace(/\/$/, "");
  try {
    return decodeURIComponent(raw);
  } catch {
    return raw; // the API answers CATEGORY_NOT_FOUND for it
  }
}

export default function App() {
  const path = window.location.pathname;
  // OV-07: one category's demand (spec §6.2–6.3). Reached from the overview's category lists.
  if (path.startsWith(CATEGORY_DEMAND_PREFIX) && path.length > CATEGORY_DEMAND_PREFIX.length) {
    return (
      <AppLayout title="Category demand">
        <CategoryDemandPage categoryKey={categoryKey(path)} />
      </AppLayout>
    );
  }

  // OV-13: the risk breakdown (spec §6.2). No menu item (intent OQ-09).
  if (path === "/risks" || path === "/risks/") {
    return (
      <AppLayout title="Risk breakdown">
        <RisksPage />
      </AppLayout>
    );
  }

  if (path === "/chat" || path === "/chat/") {
    return (
      <AppLayout title="Assistant">
        <ChatPage />
      </AppLayout>
    );
  }

  if (path === "/risks/orders") {
    return (
      <AppLayout title="At-risk orders">
        <AtRiskOrdersPage />
      </AppLayout>
    );
  }

  return (
    <AppLayout title="Dashboard">
      <OverviewPage />
    </AppLayout>
  );
}
