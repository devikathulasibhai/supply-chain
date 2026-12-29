import { useId } from "react";
import {
  FILTER_KEYS,
  formatCount,
  shortSellerId,
  type FilterOption,
  type FilterOptions,
  type RiskFilters as RiskFiltersValue,
} from "./api.ts";

type FilterKey = (typeof FILTER_KEYS)[number];

const LABELS: Readonly<Record<FilterKey, string>> = {
  level: "Level",
  risk: "Risk",
  category: "Category",
  seller: "Seller",
  seller_state: "Seller state",
  customer_state: "Customer state",
};

interface RiskFiltersProps {
  options: FilterOptions;
  value: RiskFiltersValue;
  onChange: (key: FilterKey, value: string) => void;
  disabled?: boolean;
}

interface Choice {
  value: string;
  label: string;
}

function choices(key: FilterKey, options: FilterOptions): Choice[] {
  const withCount = (label: string, option: FilterOption) => `${label} (${formatCount(option.orders)})`;
  switch (key) {
    case "level":
      return options.levels.map((o) => ({ value: o.value, label: withCount(o.value, o) }));
    case "risk":
      return options.risks.map((o) => ({ value: o.value, label: withCount(`${o.value} ${o.name}`, o) }));
    case "category":
      return options.categories.map((o) => ({ value: o.value, label: withCount(o.value, o) }));
    case "seller":
      return options.sellers.map((o) => ({ value: o.value, label: withCount(shortSellerId(o.value), o) }));
    case "seller_state":
      return options.seller_states.map((o) => ({ value: o.value, label: withCount(o.value, o) }));
    case "customer_state":
      return options.customer_states.map((o) => ({ value: o.value, label: withCount(o.value, o) }));
  }
}

/** Six labelled filters, each "All" by default, with the at-risk count beside each value (spec §6.2). */
export default function RiskFilters({ options, value, onChange, disabled = false }: RiskFiltersProps) {
  const baseId = useId();

  return (
    <div className="risk-filters" role="group" aria-label="Filters">
      {FILTER_KEYS.map((key) => {
        const id = `${baseId}-${key}`;
        const list = choices(key, options);
        // A value from the address that the data no longer has is still shown as chosen.
        if (value[key] !== "" && !list.some((choice) => choice.value === value[key])) {
          list.unshift({ value: value[key], label: `${value[key]} (0)` });
        }
        return (
          <div className="field" key={key}>
            <label htmlFor={id}>{LABELS[key]}</label>
            <select
              id={id}
              value={value[key]}
              disabled={disabled}
              onChange={(event) => onChange(key, event.target.value)}
            >
              <option value="">All</option>
              {list.map((choice) => (
                <option key={choice.value} value={choice.value}>
                  {choice.label}
                </option>
              ))}
            </select>
          </div>
        );
      })}
    </div>
  );
}
