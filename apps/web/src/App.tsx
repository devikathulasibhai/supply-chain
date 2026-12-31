import AppLayout from "./components/AppLayout.tsx";
import AtRiskOrdersPage from "./pages/AtRiskOrdersPage.tsx";
import CategoryDemandPage from "./pages/CategoryDemandPage.tsx";
import InventoryPage from "./pages/InventoryPage.tsx";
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

  if (path === "/risks/orders") {
    return (
      <AppLayout title="At-risk orders">
        <AtRiskOrdersPage />
      </AppLayout>
    );
  }

  // Feature 3.3: stock by product and location, its statuses and reorder suggestions.
  if (path === "/inventory" || path === "/inventory/") {
    return (
      <AppLayout title="Inventory">
        <InventoryPage />
      </AppLayout>
    );
  }

  // The assistant used to be its own page; it is now the chat button on every page.
  if (path === "/chat" || path === "/chat/") {
    window.history.replaceState(null, "", "/");
  }

  return (
    <AppLayout title="Dashboard">
      <OverviewPage />
    </AppLayout>
  );
}
