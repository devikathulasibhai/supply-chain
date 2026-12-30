import { categoryHref, formatChange, formatCount, type CategoryTrend, type LabelRule } from "./api.ts";

// Wording from intent OV-07 §11.
const NONE_INCREASING = "No category shows a clear increase.";
const NONE_DECREASING = "No category shows a clear decrease.";
const NEW = "New in this period";
const LABELS = { increasing: "Increasing", decreasing: "Decreasing" } as const;

interface CategoryListProps {
  increasing: CategoryTrend[];
  decreasing: CategoryTrend[];
  rule: LabelRule;
}

/** The clearest increases and decreases (intent BR101–BR103): labels in words, never colour alone. */
export default function CategoryList({ increasing, decreasing, rule }: CategoryListProps) {
  return (
    <div className="demand-lists">
      <Group title="Clearest increases" trends={increasing} empty={NONE_INCREASING} />
      <Group title="Clearest decreases" trends={decreasing} empty={NONE_DECREASING} />
      <p className="demand__note">
        Increasing or decreasing: a change of at least {rule.min_change_percent}% on at least {rule.min_units}{" "}
        units, too large to be chance.
      </p>
    </div>
  );
}

interface GroupProps {
  title: string;
  trends: CategoryTrend[];
  empty: string;
}

function Group({ title, trends, empty }: GroupProps) {
  return (
    // A labelled region, not a <section>: the overview's <section>s stay OV-01 to OV-03's (plan §18 #3).
    <div className="demand-list" role="region" aria-label={title}>
      <h4 className="demand-list__title">{title}</h4>
      {trends.length === 0 ? (
        <p className="demand__note">{empty}</p>
      ) : (
        <ul className="demand-list__items">
          {trends.map((trend) => (
            <li key={trend.category.key} className="demand-list__item">
              <a href={categoryHref(trend.category.key)}>{trend.category.name}</a>
              <span className="demand-list__label">{LABELS[trend.label]}</span>
              <span className="demand-list__figures">
                {formatCount(trend.previous_units)} → {formatCount(trend.units)} units,{" "}
                {trend.change_percent === null ? NEW : formatChange(trend.change_percent)}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
