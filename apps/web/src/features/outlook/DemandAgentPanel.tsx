import { useEffect, useId, useRef, useState } from "react";
import { formatAgentLine, OutlookError, runDemandAgent, type DemandAgentResult } from "./api.ts";

// Wording from intent OV-08 §11 and spec §6.2.
const MESSAGES = {
  run: "Run demand agent",
  running: "Running the demand agent…",
  heading: "Agent's estimate",
  ai: "AI-generated",
  checks: "Checks made:",
  noBetter: "No better estimate was found",
  noEstimate: "No agent estimate could be made",
  unavailable: "The demand agent is not available right now",
  tooFew: "There are too few sales to estimate demand.",
};

type State =
  | { kind: "idle" }
  | { kind: "running" }
  | { kind: "done"; result: DemandAgentResult }
  | { kind: "unavailable" }
  | { kind: "too_few" };

/**
 * The demand agent's control and result (spec OV-08 §6.2). Shown only when there are enough
 * sales; it runs only when asked. The standard estimate above it is never hidden or changed
 * (BR127), and every figure and check shown here comes from the server (BR124, BR125).
 */
export default function DemandAgentPanel() {
  const [state, setState] = useState<State>({ kind: "idle" });
  const controller = useRef<AbortController | null>(null);
  const checksId = useId();

  // Leaving the page aborts a pending run.
  useEffect(() => () => controller.current?.abort(), []);

  function run() {
    controller.current?.abort();
    const current = new AbortController();
    controller.current = current;
    setState({ kind: "running" });
    runDemandAgent(current.signal).then(
      (result) => {
        if (controller.current === current) setState({ kind: "done", result });
      },
      (error: unknown) => {
        if (controller.current !== current || current.signal.aborted) return;
        setState({ kind: error instanceof OutlookError && error.kind === "too_few" ? "too_few" : "unavailable" });
      },
    );
  }

  const checks = (list: string[]) => (
    <>
      <p className="outlook-agent__checks-heading" id={checksId}>
        {MESSAGES.checks}
      </p>
      <ul className="outlook-agent__checks" aria-labelledby={checksId}>
        {list.map((check) => (
          <li key={check}>{check}</li>
        ))}
      </ul>
    </>
  );

  return (
    <div className="outlook-agent" role="group" aria-label="Demand agent">
      <button type="button" className="button" onClick={run} disabled={state.kind === "running"}>
        {MESSAGES.run}
      </button>
      {state.kind === "running" && (
        <p className="demand__note" role="status">
          {MESSAGES.running}
        </p>
      )}
      {state.kind === "unavailable" && (
        <p className="notice--error" role="status">
          {MESSAGES.unavailable}
        </p>
      )}
      {state.kind === "too_few" && (
        <p className="demand__note" role="status">
          {MESSAGES.tooFew}
        </p>
      )}
      {state.kind === "done" && state.result.status === "ready" && state.result.estimate !== null && (
        <div className="outlook-agent__result">
          <h4 className="outlook-agent__heading">
            {MESSAGES.heading} <span className="outlook-agent__ai">{MESSAGES.ai}</span>
          </h4>
          <p className="outlook-agent__estimate">{formatAgentLine(state.result.estimate)}</p>
          <p className="outlook-agent__explanation">{state.result.explanation_text}</p>
          {checks(state.result.checks)}
        </div>
      )}
      {state.kind === "done" && state.result.status === "no_better_estimate" && (
        <div className="outlook-agent__result">
          <p role="status">{MESSAGES.noBetter}</p>
          {checks(state.result.checks)}
        </div>
      )}
      {state.kind === "done" && state.result.status === "no_estimate" && (
        <p className="demand__note" role="status">
          {MESSAGES.noEstimate}
        </p>
      )}
    </div>
  );
}
