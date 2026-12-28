import { useRef, useState, type KeyboardEvent } from "react";
import { formatDayLine, type DailyCount } from "./api.ts";

// Plain SVG, no chart library (spec §11). Colours from the dataviz reference palette:
// series slot 1, primary text ink for the selected bar and focus ring, hairline baseline.
const BAR = "#257de0";
const SELECTED = "#191919";
const BASELINE = "#e7e7e7";

// viewBox units; the SVG stretches to the section's width.
const SLOT = 10; // one day
const GAP = 2; // surface gap between adjacent bars
const HEIGHT = 100;

interface DailyOrdersChartProps {
  daily: DailyCount[];
}

export default function DailyOrdersChart({ daily }: DailyOrdersChartProps) {
  const [selectedDate, setSelectedDate] = useState<string | null>(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const [focusedIndex, setFocusedIndex] = useState<number | null>(null);
  const barRefs = useRef<Array<SVGGElement | null>>([]);

  const selected = daily.find((day) => day.date === selectedDate);
  // A new period may not contain the active bar; keep one bar in the Tab order.
  const active = Math.min(activeIndex, Math.max(daily.length - 1, 0));
  const largest = Math.max(0, ...daily.map((day) => day.orders));
  const width = Math.max(daily.length, 1) * SLOT;

  function moveTo(index: number) {
    const next = Math.min(Math.max(index, 0), daily.length - 1);
    setActiveIndex(next);
    barRefs.current[next]?.focus();
  }

  function onKeyDown(event: KeyboardEvent<SVGGElement>, index: number, day: DailyCount) {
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
    <div>
      <svg
        role="group"
        viewBox={`0 0 ${width} ${HEIGHT}`}
        preserveAspectRatio="none"
        width="100%"
        height="200"
        style={{ display: "block", overflow: "visible" }}
      >
        <line x1={0} x2={width} y1={HEIGHT} y2={HEIGHT} stroke={BASELINE} vectorEffect="non-scaling-stroke" />
        {daily.map((day, index) => {
          const height = largest === 0 ? 0 : (day.orders / largest) * HEIGHT;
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
              {/* The whole column is the hit target, so days with 0 orders can be selected too. */}
              <rect x={index * SLOT} y={0} width={SLOT} height={HEIGHT} fill="transparent" />
              <rect
                data-bar=""
                x={index * SLOT + GAP / 2}
                y={HEIGHT - height}
                width={SLOT - GAP}
                height={height}
                fill={isSelected ? SELECTED : BAR}
              />
              {focusedIndex === index && (
                <rect
                  x={index * SLOT + 0.5}
                  y={0.5}
                  width={SLOT - 1}
                  height={HEIGHT - 1}
                  fill="none"
                  stroke={SELECTED}
                  strokeWidth={2}
                  vectorEffect="non-scaling-stroke"
                />
              )}
            </g>
          );
        })}
      </svg>
      <p aria-live="polite">{selected ? formatDayLine(selected) : ""}</p>
    </div>
  );
}
