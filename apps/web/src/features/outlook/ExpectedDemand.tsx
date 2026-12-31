import { useEffect, useId, useState } from "react";
import {
  NO_FILTERS,
  categoryHref,
  explainExpectedDemand,
  fetchCategoryForecast,
  formatCount,
  formatLongDate,
  formatRange,
  formatShare,
  type CategoryForecast,
  type ExpectedDemandFilters,
  type ExplanationStatus,
} from "./api.ts";

// The overview's one demand section: units ordered and expected demand, in total and by
// category, with the demand agent's short explanation. Every number comes from the server
// (the standard method on each category's own sales); the AI only explains them, so when
// the explanation fails the numbers are still shown, with a message saying so.

export const MESSAGES = {
  title: "Expected demand",
  loading: "Loading expected demand…",
  unavailable: "Expected demand is not available right now.",
  retry: "Try again",
  explaining: "The demand agent is writing a short explanation…",
  explanationHeading: "Agent's explanation",
  ai: "AI-generated",
  no_explanation:
    "The demand agent could not explain these numbers this time. The numbers below are complete and do not depend on it.",
  explanationUnavailable:
    "The demand agent's explanation is not available right now. The numbers below are complete and do not depend on it.",
  too_few_sales: "There are too few sales for these filters to explain. The numbers below are still shown.",
  clear: "Clear filters",
  limit: "Estimates only. Nothing is saved and no stock is changed.",
} as const;

const noUnits = (dataDate: string) =>
  `No units were ordered in the 56 days to ${formatLongDate(dataDate)} for these filters.`;
const lowRule = (units: number, dataDate: string) =>
  `Low confidence: fewer than ${formatCount(units)} units in the 56 days to ${formatLongDate(dataDate)}, so the estimate rests on little sales history.`;
const methodNote = (label: string) =>
  `Expected demand uses the standard method (${label.toLowerCase()}: the 56-day average with the weekday pattern) on each category's own sales; the total is the sum of the categories.`;

type Numbers =
  | { status: "loading"; data: CategoryForecast | null }
  | { status: "ready"; data: CategoryForecast }
  | { status: "unavailable" };

type Explanation =
  | { status: "loading" }
  | { status: Exclude<ExplanationStatus, "ready"> }
  | { status: "ready"; text: string };

export default function ExpectedDemand() {
  const [filters, setFilters] = useState<ExpectedDemandFilters>(NO_FILTERS);
  const [attempt, setAttempt] = useState(0);
  const [numbers, setNumbers] = useState<Numbers>({ status: "loading", data: null });
  const [explanation, setExplanation] = useState<Explanation>({ status: "loading" });

  // One set of filters for the whole section: a change reloads the numbers and the explanation.
  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    setNumbers((previous) => ({ status: "loading", data: previous.status === "unavailable" ? null : previous.data }));
    setExplanation({ status: "loading" });
    fetchCategoryForecast(filters, controller.signal).then(
      (data) => {
        if (current) setNumbers({ status: "ready", data });
      },
      () => {
        if (current) setNumbers((previous) => (previous.status === "ready" ? previous : { status: "unavailable" }));
      },
    );
    explainExpectedDemand(filters, controller.signal).then(
      (result) => {
        if (!current) return;
        setExplanation(
          result.status === "ready" && result.explanation_text !== null
            ? { status: "ready", text: result.explanation_text }
            : { status: result.status === "ready" ? "no_explanation" : result.status },
        );
        // The agent answers with the same numbers; they stand in if the GET failed.
        setNumbers((previous) => (previous.status === "ready" ? previous : { status: "ready", data: result.forecast }));
      },
      () => {
        if (current) setExplanation({ status: "unavailable" });
      },
    );
    // A newer filter cancels both requests, so an older answer never replaces a newer one.
    return () => {
      current = false;
      controller.abort();
    };
  }, [filters, attempt]);

  if (numbers.status === "unavailable") {
    return (
      <div className="card outlook" role="region" aria-label={MESSAGES.title} aria-busy={false}>
        <h3 className="delivery__title">{MESSAGES.title}</h3>
        <p className="notice--error" role="status">
          {MESSAGES.unavailable}
        </p>
        <button type="button" className="button outlook__retry" onClick={() => setAttempt((n) => n + 1)}>
          {MESSAGES.retry}
        </button>
      </div>
    );
  }

  const data = numbers.data;
  const loading = numbers.status === "loading";
  const filtering = filters.customer_state !== "" || filters.category !== "";
  const clear = () => setFilters(NO_FILTERS);

  return (
    <div className="card outlook" role="region" aria-label={MESSAGES.title} aria-busy={loading}>
      <h3 className="delivery__title">{MESSAGES.title}</h3>
      {data === null ? (
        <p className="demand__note" role="status">
          {MESSAGES.loading}
        </p>
      ) : (
        <div className="demand__body" data-dimmed={loading ? "" : undefined} style={{ opacity: loading ? 0.5 : 1 }}>
          <Filters data={data} value={filters} onChange={setFilters} onClear={clear} filtering={filtering} />
          <dl className="order-volume__figures">
            <div className="stat">
              <dt>Units ordered</dt>
              <dd>{formatCount(data.units_ordered)}</dd>
              <dd className="stat__period">{formatRange(data.ordered_period)}</dd>
            </div>
            <div className="stat">
              <dt>Expected demand</dt>
              <dd>{formatCount(data.expected)}</dd>
              <dd className="stat__period">{formatRange(data.period)}</dd>
            </div>
          </dl>
          <AgentExplanation explanation={explanation} />
          {data.categories.length === 0 ? (
            <div className="outlook__empty" role="status">
              <p>{noUnits(data.data_date)}</p>
              {filtering && (
                <button type="button" className="button" onClick={clear}>
                  {MESSAGES.clear}
                </button>
              )}
            </div>
          ) : (
            <CategoryTable data={data} />
          )}
          <p className="demand__note">{lowRule(data.low_confidence_units, data.data_date)}</p>
          <p className="demand__note">{methodNote(data.method_label)}</p>
          <p className="demand__note">{MESSAGES.limit}</p>
        </div>
      )}
    </div>
  );
}

interface FiltersProps {
  data: CategoryForecast;
  value: ExpectedDemandFilters;
  onChange: (next: ExpectedDemandFilters) => void;
  onClear: () => void;
  filtering: boolean;
}

function Filters({ data, value, onChange, onClear, filtering }: FiltersProps) {
  const baseId = useId();
  return (
    <div className="outlook-filters" role="group" aria-label="Expected demand filters">
      <div className="field">
        <label htmlFor={`${baseId}-state`}>Customer state</label>
        <select
          id={`${baseId}-state`}
          value={value.customer_state}
          onChange={(event) => onChange({ ...value, customer_state: event.target.value })}
        >
          <option value="">All</option>
          {data.customer_states.map((state) => (
            <option key={state} value={state}>
              {state}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label htmlFor={`${baseId}-category`}>Category</label>
        <select
          id={`${baseId}-category`}
          value={value.category}
          onChange={(event) => onChange({ ...value, category: event.target.value })}
        >
          <option value="">All</option>
          {data.category_options.map((option) => (
            <option key={option.key} value={option.key}>
              {option.name}
            </option>
          ))}
        </select>
      </div>
      {filtering && (
        <button type="button" className="reasons-toggle outlook-filters__clear" onClick={onClear}>
          {MESSAGES.clear}
        </button>
      )}
    </div>
  );
}

function AgentExplanation({ explanation }: { explanation: Explanation }) {
  return (
    <div className="outlook-explain" role="region" aria-label={MESSAGES.explanationHeading} aria-busy={explanation.status === "loading"}>
      <h4 className="outlook-explain__heading">
        {MESSAGES.explanationHeading} <span className="outlook-agent__ai">{MESSAGES.ai}</span>
      </h4>
      {explanation.status === "loading" && (
        <p className="demand__note" role="status">
          <span className="action-button__spinner outlook-explain__spinner" aria-hidden="true" />
          {MESSAGES.explaining}
        </p>
      )}
      {explanation.status === "ready" && <p className="outlook-explain__text">{explanation.text}</p>}
      {explanation.status === "no_explanation" && <p role="status">{MESSAGES.no_explanation}</p>}
      {explanation.status === "unavailable" && (
        <p className="outlook-explain__warning" role="status">
          {MESSAGES.explanationUnavailable}
        </p>
      )}
      {explanation.status === "too_few_sales" && <p role="status">{MESSAGES.too_few_sales}</p>}
    </div>
  );
}

function CategoryTable({ data }: { data: CategoryForecast }) {
  const shareTotal = data.expected > 0 ? 100 : 0;
  return (
    <div className="outlook-table__wrap">
      <table className="units-table__table outlook-table">
        <caption className="visually-hidden">
          Units ordered ({formatRange(data.ordered_period)}) and expected demand ({formatRange(data.period)}) by
          category, highest expected demand first
        </caption>
        <thead>
          <tr>
            <th scope="col">Category</th>
            <th scope="col" className="units-table__number">
              Units ordered
            </th>
            <th scope="col" className="units-table__number">
              Expected demand
            </th>
            <th scope="col" className="units-table__number">
              Share
            </th>
            <th scope="col">Confidence</th>
          </tr>
        </thead>
        <tbody>
          {data.categories.map((row) => (
            <tr key={row.key}>
              <th scope="row" data-label="Category">
                <a href={categoryHref(row.key)}>{row.name}</a>
              </th>
              <td className="units-table__number" data-label="Units ordered">
                {formatCount(row.units_ordered)}
              </td>
              <td className="units-table__number" data-label="Expected demand">
                {formatCount(row.expected)}
              </td>
              <td className="units-table__number" data-label="Share">
                {formatShare(row.percent)}
              </td>
              <td data-label="Confidence">
                {row.confidence === "low" ? (
                  <span className="outlook-confidence outlook-confidence--low">Low confidence</span>
                ) : (
                  <span className="outlook-confidence">Normal</span>
                )}
              </td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row" data-label="Category">
              Total ({formatCount(data.categories.length)} {data.categories.length === 1 ? "category" : "categories"})
            </th>
            <td className="units-table__number" data-label="Units ordered">
              {formatCount(data.units_ordered)}
            </td>
            <td className="units-table__number" data-label="Expected demand">
              {formatCount(data.expected)}
            </td>
            <td className="units-table__number" data-label="Share">
              {formatShare(shareTotal)}
            </td>
            <td data-label="Confidence" aria-hidden="true" />
          </tr>
        </tfoot>
      </table>
    </div>
  );
}
