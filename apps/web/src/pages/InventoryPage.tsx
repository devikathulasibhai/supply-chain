import { useCallback, useEffect, useId, useState } from "react";
import InventoryTable from "../features/inventory/InventoryTable.tsx";
import PositionDetails from "../features/inventory/PositionDetails.tsx";
import StatusCards from "../features/inventory/StatusCards.tsx";
import {
  NO_QUERY,
  categoryLabel,
  fetchInventory,
  formatCount,
  formatLongDate,
  inventoryQuery,
  parseInventoryQuery,
  type InventoryList,
  type InventoryQuery,
  type PositionRow,
} from "../features/inventory/api.ts";

const UNAVAILABLE = "Inventory is not available right now.";
const INVALID_FILTER = "That filter value is not recognised.";
const NO_MATCH = "No products match.";
const SEARCH_DELAY_MS = 300;

type State =
  | { status: "loading"; data: InventoryList | null }
  | { status: "ready"; data: InventoryList }
  | { status: "invalid-filter" }
  | { status: "unavailable" };

/** The Inventory page at /inventory: cards by status, the stock list and a product's details. */
export default function InventoryPage() {
  const baseId = useId();
  const [query, setQuery] = useState<InventoryQuery>(() => parseInventoryQuery(window.location.search));
  const [search, setSearch] = useState(query.q);
  const [state, setState] = useState<State>({ status: "loading", data: null });
  const [opened, setOpened] = useState<PositionRow | null>(null);

  useEffect(() => {
    window.history.replaceState(window.history.state, "", `${window.location.pathname}${inventoryQuery(query)}`);
  }, [query]);

  // The search waits for a short pause in typing, so each key press does not reload the list.
  useEffect(() => {
    if (search === query.q) return;
    const timer = window.setTimeout(() => setQuery((previous) => ({ ...previous, q: search, page: 1 })), SEARCH_DELAY_MS);
    return () => window.clearTimeout(timer);
  }, [search, query.q]);

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    setState((previous) => ({ status: "loading", data: previous.status === "ready" || previous.status === "loading" ? previous.data : null }));
    fetchInventory(query, controller.signal).then(
      (data) => {
        if (!current) return;
        setState({ status: "ready", data });
      },
      (error: { kind?: string }) => {
        if (!current || controller.signal.aborted) return;
        setState({ status: error.kind === "invalid-filter" ? "invalid-filter" : "unavailable" });
      },
    );
    return () => {
      current = false;
      controller.abort();
    };
  }, [query]);

  const change = (next: Partial<InventoryQuery>) => setQuery((previous) => ({ ...previous, ...next, page: next.page ?? 1 }));
  const clear = () => {
    setSearch("");
    setQuery({ ...NO_QUERY });
  };
  const close = useCallback(() => setOpened(null), []);

  if (state.status === "unavailable") {
    return (
      <section className="card stock" aria-label="Inventory">
        <p className="notice--error" role="alert">
          {UNAVAILABLE}
        </p>
      </section>
    );
  }
  if (state.status === "invalid-filter") {
    return (
      <section className="card stock" aria-label="Inventory">
        <p className="notice--error" role="alert">
          {INVALID_FILTER}
        </p>
        <button type="button" className="button" onClick={clear}>
          Clear filters
        </button>
      </section>
    );
  }

  const data = state.data;
  const loading = state.status === "loading";
  if (data === null) {
    return (
      <section className="card stock" aria-label="Inventory" aria-busy="true">
        <p role="status">Loading the stock list…</p>
      </section>
    );
  }
  const filtering = query.status !== "" || query.category !== "" || query.location !== "" || query.q !== "";
  const first = (data.page - 1) * data.page_size + 1;
  const last = Math.min(data.page * data.page_size, data.matching);

  return (
    <section className="card stock" aria-label="Inventory" aria-busy={loading}>
      <p className="stock-note" role="note">
        <strong>Simulated data.</strong> Stock levels and stock on the way are simulated from the marketplace's real
        orders; units sold are real. Stock as at {formatLongDate(data.stock_date)}.{" "}
        {formatCount(data.coverage.products)} products at {formatCount(data.coverage.locations)} locations are tracked.
      </p>

      <StatusCards counts={data.counts} selected={query.status} onSelect={(status) => change({ status })} />

      <div className="stock-filters" role="group" aria-label="Filters">
        <div className="field">
          <label htmlFor={`${baseId}-q`}>Search</label>
          <input
            id={`${baseId}-q`}
            type="search"
            value={search}
            placeholder="Product, seller or category"
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor={`${baseId}-status`}>Status</label>
          <select id={`${baseId}-status`} value={query.status} onChange={(e) => change({ status: e.target.value as InventoryQuery["status"] })}>
            <option value="">All</option>
            {data.filters.statuses.map((s) => (
              <option key={s.status} value={s.status}>
                {s.label}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor={`${baseId}-category`}>Category</label>
          <select id={`${baseId}-category`} value={query.category} onChange={(e) => change({ category: e.target.value })}>
            <option value="">All</option>
            {data.filters.categories.map((c) => (
              <option key={c.key} value={c.key}>
                {categoryLabel(c.name)}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor={`${baseId}-location`}>Location (seller's state)</label>
          <select id={`${baseId}-location`} value={query.location} onChange={(e) => change({ location: e.target.value })}>
            <option value="">All</option>
            {data.filters.locations.map((l) => (
              <option key={l} value={l}>
                {l}
              </option>
            ))}
          </select>
        </div>
        {filtering && (
          <button type="button" className="reasons-toggle stock-filters__clear" onClick={clear}>
            Clear filters
          </button>
        )}
      </div>

      <div className={loading ? "stock__body stock__body--loading" : "stock__body"}>
        {data.matching === 0 ? (
          <p className="stock__message" role="status">
            {NO_MATCH}
          </p>
        ) : (
          <>
            <p className="stock__count" role="status">
              Showing {formatCount(first)}–{formatCount(last)} of {formatCount(data.matching)} products, most urgent first
            </p>
            <InventoryTable positions={data.positions} onOpen={setOpened} />
            <nav className="risks__paging" aria-label="Pages">
              <button type="button" className="button" disabled={loading || data.page <= 1} onClick={() => change({ page: data.page - 1 })}>
                Previous
              </button>
              <span>
                Page {formatCount(data.page)} of {formatCount(data.pages)}
              </span>
              <button
                type="button"
                className="button"
                disabled={loading || data.page >= data.pages}
                onClick={() => change({ page: data.page + 1 })}
              >
                Next
              </button>
            </nav>
          </>
        )}
      </div>

      <details className="stock-assumptions">
        <summary>How these figures are worked out</summary>
        <ul>
          <li>Available stock = stock on hand − reserved stock. Reserved stock is not recorded, so it is the stock on hand.</li>
          <li>Expected demand: the standard demand estimate (the 56-day average with the weekday pattern, as in Expected demand) on each product's own units sold at that seller.</li>
          <li>Days of stock left = available stock ÷ expected daily demand; "N/A" when demand is 0.</li>
          <li>Lead time: the seller's median days from purchase to handover to the carrier, up to the data date, rounded up and kept between 2 and 14 days.</li>
          <li>
            Safety stock = {data.limits.safety_factor} × the spread of the last 28 days' daily sales × √lead time. Reorder point = demand during the lead time + safety stock.
          </li>
          <li>
            Status, in this order: Out of stock (none available); Not enough data (no lead time or less than 28 days of sales history); Low stock (at or below the reorder point); Future risk (stock on the way arrives after stock runs out, or stock falls below the reorder point within {data.limits.lookahead_days} days); Overstocked (more than {data.limits.overstock_days} days of stock, or stock with no demand); Healthy.
          </li>
          <li>
            Suggested quantity = expected demand for the lead time + {data.limits.cover_days} days + safety stock − available stock − stock on the way, rounded up, at least 0.
          </li>
          <li>Simulated: stock levels and stock on the way (a fixed reorder rule, the same every time from the same orders). Real: units sold, categories and sellers' states.</li>
          <li>Suggestions only: nothing is ordered and no stock is changed.</li>
        </ul>
      </details>

      {opened && <PositionDetails row={opened} onClose={close} />}
    </section>
  );
}
