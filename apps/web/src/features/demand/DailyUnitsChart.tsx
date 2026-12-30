import { useRef, useState, type KeyboardEvent } from "react";
import { formatDayLine, type DailyUnits } from "./api.ts";

// Plain SVG, no chart library, built like OV-01's DailyOrdersChart (spec OV-07 §6.2, §13 OQ-07).
// Colours come from the theme through the chart__ classes in styles/app.css.

const SLOT = 10; // one day, in viewBox units
const GAP = 2;
const HEIGHT = 100;

interface DailyUnitsChartProps {
  daily: DailyUnits[];
  /** The chart's accessible name, e.g. "Units ordered per day". */
  label: string;
}

export default function DailyUnitsChart({ daily, label }: DailyUnitsChartProps) {
  const [selectedDate, setSelectedDate] = useState<string | null>(null);
  const [activeIndex, setActiveIndex] = useState(daily.length - 1);
  const [focusedIndex, setFocusedIndex] = useState<number | null>(null);
  const barRefs = useRef<Array<SVGGElement | null>>([]);

  const selected = daily.find((day) => day.date === selectedDate);
  // A new range may not contain the active bar; keep one bar in the Tab order.
  const active = Math.min(Math.max(activeIndex, 0), Math.max(daily.length - 1, 0));
  const largest = Math.max(0, ...daily.map((day) => day.units));
  const width = Math.max(daily.length, 1) * SLOT;

  function moveTo(index: number) {
    const next = Math.min(Math.max(index, 0), daily.length - 1);
    setActiveIndex(next);
    barRefs.current[next]?.focus();
  }

  function onKeyDown(event: KeyboardEvent<SVGGElement>, index: number, day: DailyUnits) {
    if (event.key === "ArrowRight") {
      event.preventDefault();
      moveTo(index + 1);
    } else if (event.key === "ArrowLeft") {
      event.preventDefault();
      moveTo(index - 1);
    } else if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      setSelectedDate(day.date);
    }
  }

  return (
    <div className="chart">
      <svg
        className="chart__svg"
        role="group"
        aria-label={label}
        viewBox={`0 0 ${width} ${HEIGHT}`}
        preserveAspectRatio="none"
        width="100%"
        height="200"
      >
        <line x1={0} x2={width} y1={HEIGHT} y2={HEIGHT} className="chart__baseline" vectorEffect="non-scaling-stroke" />
        {daily.map((day, index) => {
          const height = largest === 0 ? 0 : (day.units / largest) * HEIGHT;
          const isSelected = day.date === selected?.date;
          return (
            <g
              key={day.date}
              ref={(element) => {
                barRefs.current[index] = element;
              }}
              role="button"
              aria-label={formatDayLine(day)}
              aria-pressed={isSelected}
              tabIndex={index === active ? 0 : -1}
              style={{ cursor: "pointer", outline: "none" }}
              onClick={() => {
                setActiveIndex(index);
                setSelectedDate(day.date);
              }}
              onKeyDown={(event) => onKeyDown(event, index, day)}
              onFocus={() => {
                setActiveIndex(index);
                setFocusedIndex(index);
              }}
              onBlur={() => setFocusedIndex(null)}
            >
              {/* The whole column is the hit target, so days with 0 units can be selected too. */}
              <rect x={index * SLOT} y={0} width={SLOT} height={HEIGHT} fill="transparent" />
              <rect
                data-bar=""
                x={index * SLOT + GAP / 2}
                y={HEIGHT - height}
                width={SLOT - GAP}
                height={height}
                className={isSelected ? "chart__bar chart__bar--selected" : "chart__bar"}
              />
              {focusedIndex === index && (
                <rect
                  x={index * SLOT + 0.5}
                  y={0.5}
                  width={SLOT - 1}
                  height={HEIGHT - 1}
                  className="chart__focus"
                  strokeWidth={2}
                  vectorEffect="non-scaling-stroke"
                />
              )}
            </g>
          );
        })}
      </svg>
      <p className="chart__selection" aria-live="polite">
        {selected ? formatDayLine(selected) : ""}
      </p>
    </div>
  );
}
