import { formatCount, type StatusCount, type StatusKey } from "./api.ts";

interface StatusCardsProps {
  counts: StatusCount[];
  selected: StatusKey | "";
  onSelect: (status: StatusKey | "") => void;
  disabled?: boolean;
}

/** One card per status with its count; selecting a card filters the list, selecting it again shows all. */
export default function StatusCards({ counts, selected, onSelect, disabled = false }: StatusCardsProps) {
  return (
    <ul className="stock-cards" aria-label="Positions by status">
      {counts.map((item) => {
        const active = selected === item.status;
        return (
          <li key={item.status}>
            <button
              type="button"
              className={`stock-card stock-card--${item.status}`}
              aria-pressed={active}
              disabled={disabled}
              onClick={() => onSelect(active ? "" : item.status)}
            >
              <span className="stock-card__count">{formatCount(item.count)}</span>
              <span className="stock-card__label">
                <span className={`stock-status stock-status--${item.status}`}>{item.label}</span>
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}
