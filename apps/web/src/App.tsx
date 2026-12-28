import AppLayout from "./components/AppLayout.tsx";
import OverviewPage from "./pages/OverviewPage.tsx";

export default function App() {
  return (
    <AppLayout title="Dashboard">
      <OverviewPage />
    </AppLayout>
  );
}
