import AppLayout from "./components/AppLayout.tsx";
import AtRiskOrdersPage from "./pages/AtRiskOrdersPage.tsx";
import OverviewPage from "./pages/OverviewPage.tsx";
import RisksPage from "./pages/RisksPage.tsx";

export default function App() {
  const path = window.location.pathname;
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

  return (
    <AppLayout title="Dashboard">
      <OverviewPage />
    </AppLayout>
  );
}
