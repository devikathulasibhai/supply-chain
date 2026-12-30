import { useEffect, useState } from "react";
import {
  DemandError,
  fetchCategoryDemand,
  formatChange,
  formatCount,
  formatLongDate,
  formatPeriodLine,
  type CategoryDemand,
} from "../features/demand/api.ts";
import DailyUnitsChart from "../features/demand/DailyUnitsChart.tsx";
import UnitsTable from "../features/demand/UnitsTable.tsx";

// Wording from intent OV-07 §11.
const UNAVAILABLE = "Demand for this category is not available right now.";
const NOT_FOUND = "This category was not found.";
const NO_EARLIER = "No earlier units to compare";

type State =
  | { status: "loading" }
  | { status: "ready"; data: CategoryDemand }
  | { status: "unavailable" }
  | { status: "not-found" };

interface CategoryDemandPageProps {
  /** The category key from the address /demand/categories/<key>. */
  categoryKey: string;
}

function BackLink() {
  return (
    <p>
      <a href="/">Back to overview</a>
    </p>
  );
}

/** One category's demand (spec OV-07 §6.2): always the 56 days ending on the data date. */
export default function CategoryDemandPage({ categoryKey }: CategoryDemandPageProps) {
  const [state, setState] = useState<State>({ status: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    let current = true;
    setState({ status: "loading" });
    fetchCategoryDemand(categoryKey, controller.signal).then(
      (data) => {
        if (current) setState({ status: "ready", data });
      },
      (error: unknown) => {
        if (!current) return; // an abort only happens after cleanup
        const notFound = error instanceof DemandError && error.kind === "not-found";
        setState({ status: notFound ? "not-found" : "unavailable" });
      },
    );
    return () => {
      current = false;
      controller.abort();
    };
  }, [categoryKey]);

  if (state.status !== "ready") {
    const message =
      state.status === "loading" ? "Loading demand…" : state.status === "not-found" ? NOT_FOUND : UNAVAILABLE;
    return (
      <section className="card demand" aria-label="Category demand" aria-busy={state.status === "loading"}>
        <p className={state.status === "loading" ? "demand__note" : "notice--error"} role="status">
          {message}
        </p>
        <BackLink />
      </section>
    );
  }

  const data = state.data;
  return (
    <section className="card demand" aria-label="Category demand">
      <div className="demand__body">
        <h3 className="demand__title">
          {data.category.name}: units ordered, as of {formatLongDate(data.data_date)}
        </h3>
        <p className="demand__note">{formatPeriodLine(data.period, data.previous_period)}</p>
        <dl className="order-volume__figures">
          <div className="stat">
            <dt>Units ordered, last 28 days</dt>
            <dd>{formatCount(data.total)}</dd>
          </div>
          <div className="stat">
            <dt>Change from the 28 days before</dt>
            <dd>{data.change_percent === null ? NO_EARLIER : formatChange(data.change_percent)}</dd>
          </div>
        </dl>
        <DailyUnitsChart daily={data.daily} label={`Units of ${data.category.name} ordered per day`} />
        <UnitsTable
          daily={data.daily}
          period={data.period}
          previousPeriod={data.previous_period}
          total={data.total}
          previousTotal={data.previous_total}
        />
        <BackLink />
      </div>
    </section>
  );
}
