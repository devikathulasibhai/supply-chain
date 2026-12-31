import { createRoot } from "react-dom/client";
import App from "./App.tsx";
import AuthGate from "./features/auth/AuthGate.tsx";

const root = document.getElementById("root");
if (!root) throw new Error("Missing #root element in index.html");

createRoot(root).render(
  <AuthGate>
    <App />
  </AuthGate>,
);
