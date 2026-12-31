import { useEffect, useState } from "react";
import RiskFilters from "../features/risks/RiskFilters.tsx";
import RiskTable from "../features/risks/RiskTable.tsx";
import {
  FILTER_KEYS,
  NO_FILTERS,
  cancellationNote,
  estimateLabel,
  fetchAtRiskOrders,
  formatCount,
  parseRiskQuery,
  riskQuery,
  type AtRiskOrders,
  type RiskFilters as RiskFiltersValue,
} from "../features/risks/api.ts";

const UNAVAILABLE = "At-risk orders are not available right now.";
const NO_ELIGIBLE = "No open orders are still within their promised date.";
const NO_MATCH = "No at-risk orders match these filters.";

type State =
  | { status: "loading"; data: AtRiskOrders | null }
  | { status: "ready"; data: AtRiskOrders }
  | { status: "unavailable" };

/** The at-risk orders list at /risks/orders (spec §6.2). Filters and page live in the address. */
export default function AtRiskOrdersPage() {
  const [query, setQuery] = useState(() => parseRiskQuery(window.location.search));
  const [state, setState] = useState<State>({ status: "loading", data: null });

  // Keep the address in step, so the filtered list can be linked to (OV-13).
  useEffect(() => {
    const url = `${window.location.pathname}${riskQuery(query.filters, query.page)}`;
    window.history.replaceState(window.history.state, "", url);
  }, [query]);

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    setState((previous) => ({ status: "loading", data: previous.status === "unavailable" ? null : previous.data }));
    fetchAtRiskOrders(query.filters, query.page, controller.signal).then(
      (data) => {
        if (!current) return;
        // A page past the last (an old link, or fewer orders now) returns no rows: show the last page.
        if (data.pages > 0 && data.page > data.pages) {
          setQuery((previous) => ({ ...previous, page: data.pages }));
          return;
        }
        setState({ status: "ready", data });
      },
      () => {
        // An abort means a newer request replaced this one: nothing to show.
        if (current && !controller.signal.aborted) setState({ status: "unavailable" });
      },
    );
    return () => {
      current = false;
      controller.abort();
    };
  }, [query]);

  const changeFilter = (key: (typeof FILTER_KEYS)[number], value: string) =>
    setQuery((previous) => ({ filters: { ...previous.filters, [key]: value }, page: 1 }));
  const clearFilters = () => setQuery({ filters: { ...NO_FILTERS }, page: 1 });
  const goToPage = (page: number) => setQuery((previous) => ({ ...previous, page }));

  if (state.status === "unavailable") {
    return (
      <section className="card risks" aria-label="At-risk orders">
        <p className="notice--error" role="alert">
          {UNAVAILABLE}
        </p>
      </section>
    );
  }

  const data = state.data;
  const loading = state.status === "loading";
  const filtering = FILTER_KEYS.some((key) => query.filters[key] !== "");

  return (
    <section className="card risks" aria-label="At-risk orders" aria-busy={loading}>
      {data === null ? (
        <p role="status">Loading at-risk orders…</p>
      ) : (
        <>
          <p className="risks__estimate">{estimateLabel(data.data_date)}</p>
          <p className="risks__note">{cancellationNote(data.data_date)}</p>
          {data.eligible_orders === 0 ? (
            <p className="risks__message" role="status">
              {NO_ELIGIBLE}
            </p>
          ) : (
            <div className={loading ? "risks__body risks__body--loading" : "risks__body"}>
              <div className="risks__filter-bar">
                <RiskFilters options={data.filters} value={query.filters} onChange={changeFilter} />
                {filtering && data.matching_orders > 0 && (
                  <button type="button" className="reasons-toggle risks__clear" onClick={clearFilters}>
                    Clear filters
                  </button>
                )}
              </div>
              {data.matching_orders > 0 && (
                <p className="risks__count" role="status">
                  Showing {formatCount((data.page - 1) * data.page_size + 1)}–
                  {formatCount(Math.min(data.page * data.page_size, data.matching_orders))} of{" "}
                  {formatCount(data.matching_orders)} at-risk orders, highest risk first
                </p>
              )}
              {data.matching_orders === 0 ? (
                <div className="risks__message" role="status">
                  <p>{NO_MATCH}</p>
                  <button type="button" className="button" onClick={clearFilters}>
                    Clear filters
                  </button>
                </div>
              ) : (
                <>
                  <RiskTable orders={data.orders} />
                  <nav className="risks__paging" aria-label="Pages">
                    <button
                      type="button"
                      className="button"
                      disabled={loading || data.page <= 1}
                      onClick={() => goToPage(data.page - 1)}
                    >
                      Previous
                    </button>
                    <span>
                      Page {formatCount(data.page)} of {formatCount(data.pages)}
                    </span>
                    <button
                      type="button"
                      className="button"
                      disabled={loading || data.page >= data.pages}
                      onClick={() => goToPage(data.page + 1)}
                    >
                      Next
                    </button>
                  </nav>
                </>
              )}
            </div>
          )}
        </>
      )}
    </section>
  );
}
