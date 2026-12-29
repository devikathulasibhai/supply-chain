import { render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { cleanup } from "@testing-library/react";
import App from "../src/App.tsx";

afterEach(cleanup);

test("AC-8: App still shows Supply Chain title", () => {
  render(<App />);
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Supply Chain");
});
