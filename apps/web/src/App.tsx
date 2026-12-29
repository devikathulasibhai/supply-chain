import AppLayout from "./components/AppLayout.tsx";
import AtRiskOrdersPage from "./pages/AtRiskOrdersPage.tsx";
import OverviewPage from "./pages/OverviewPage.tsx";

export default function App() {
  if (window.location.pathname === "/risks/orders") {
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
