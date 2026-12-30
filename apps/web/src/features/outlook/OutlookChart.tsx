import { useRef, useState, type KeyboardEvent } from "react";
import { formatOutlookDay, type DailyUnits } from "./api.ts";

// Plain SVG, no chart library, built like OV-07's DailyUnitsChart (spec OV-08 §6.2): one
// y-scale for both series, the recorded days as a solid line and the estimated days as a
// dashed line in a second colour, a divider after the data date, and direct labels in words,
// so the two never differ by colour alone (intent BR116). The range is not drawn (OQ-11).

const SLOT = 10; // one day, in viewBox units
const HEIGHT = 100;

type Kind = "recorded" | "estimate";

interface Column {
  day: DailyUnits;
  kind: Kind;
}

interface OutlookChartProps {
  recorded: DailyUnits[];
  /** Empty when there are too few sales: then only the recorded line is drawn. */
  expected: DailyUnits[];
  label: string;
}

function points(columns: Column[], offset: number, largest: number): string {
  return columns
    .map(({ day }, index) => {
      const x = (offset + index) * SLOT + SLOT / 2;
      const y = largest === 0 ? HEIGHT : HEIGHT - (day.units / largest) * HEIGHT;
      return `${x},${y}`;
    })
    .join(" ");
}

export default function OutlookChart({ recorded, expected, label }: OutlookChartProps) {
  const columns: Column[] = [
    ...recorded.map((day) => ({ day, kind: "recorded" as const })),
    ...expected.map((day) => ({ day, kind: "estimate" as const })),
  ];
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);
  const [activeIndex, setActiveIndex] = useState(Math.max(recorded.length - 1, 0));
  const [focusedIndex, setFocusedIndex] = useState<number | null>(null);
  const columnRefs = useRef<Array<SVGGElement | null>>([]);

  const active = Math.min(Math.max(activeIndex, 0), Math.max(columns.length - 1, 0));
  const largest = Math.max(0, ...columns.map((column) => column.day.units));
  const width = Math.max(columns.length, 1) * SLOT;
  const divider = recorded.length * SLOT;
  const shown = hoveredIndex ?? selectedIndex;
  const readout = shown === null ? undefined : columns[shown];

  // The dashed line starts on the data date's point, so the two lines meet.
  const recordedColumns = columns.slice(0, recorded.length);
  const estimateColumns = expected.length > 0 ? columns.slice(Math.max(recorded.length - 1, 0)) : [];
  const estimateOffset = Math.max(recorded.length - 1, 0);

  function moveTo(index: number) {
    const next = Math.min(Math.max(index, 0), columns.length - 1);
    setActiveIndex(next);
    columnRefs.current[next]?.focus();
  }

  function onKeyDown(event: KeyboardEvent<SVGGElement>, index: number) {
    if (event.key === "ArrowRight") {
      event.preventDefault();
      moveTo(index + 1);
    } else if (event.key === "ArrowLeft") {
      event.preventDefault();
      moveTo(index - 1);
    } else if (event.key === "Home") {
      event.preventDefault();
      moveTo(0);
    } else if (event.key === "End") {
      event.preventDefault();
      moveTo(columns.length - 1);
    } else if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      setSelectedIndex(index);
    }
  }

  return (
    <div className="chart outlook-chart">
      <div className="outlook-chart__labels" aria-hidden="true">
        <span className="outlook-chart__label" style={{ left: 0 }}>
          <span className="outlook-chart__swatch outlook-chart__swatch--recorded" />
          Recorded
        </span>
        {expected.length > 0 && (
          <span className="outlook-chart__label" style={{ left: `${(divider / width) * 100}%` }}>
            <span className="outlook-chart__swatch outlook-chart__swatch--estimate" />
            Estimate
          </span>
        )}
      </div>
      <svg
        className="chart__svg"
        role="group"
        aria-label={label}
        viewBox={`0 0 ${width} ${HEIGHT}`}
        preserveAspectRatio="none"
        width="100%"
        height="200"
        onMouseLeave={() => setHoveredIndex(null)}
      >
        <line x1={0} x2={width} y1={HEIGHT} y2={HEIGHT} className="chart__baseline" vectorEffect="non-scaling-stroke" />
        {expected.length > 0 && (
          <line
            data-divider=""
            x1={divider}
            x2={divider}
            y1={0}
            y2={HEIGHT}
            className="outlook-chart__divider"
            vectorEffect="non-scaling-stroke"
          />
        )}
        {shown !== null && (
          <line
            x1={shown * SLOT + SLOT / 2}
            x2={shown * SLOT + SLOT / 2}
            y1={0}
            y2={HEIGHT}
            className="outlook-chart__crosshair"
            vectorEffect="non-scaling-stroke"
          />
        )}
        <polyline
          data-series="recorded"
          points={points(recordedColumns, 0, largest)}
          className="outlook-chart__line outlook-chart__line--recorded"
          vectorEffect="non-scaling-stroke"
        />
        {estimateColumns.length > 0 && (
          <polyline
            data-series="estimate"
            points={points(estimateColumns, estimateOffset, largest)}
            className="outlook-chart__line outlook-chart__line--estimate"
            strokeDasharray="6 4"
            vectorEffect="non-scaling-stroke"
          />
        )}
        {columns.map((column, index) => {
          const isSelected = index === selectedIndex;
          return (
            <g
              key={column.day.date}
              ref={(element) => {
                columnRefs.current[index] = element;
              }}
              data-kind={column.kind}
              role="button"
              aria-label={formatOutlookDay(column.day, column.kind)}
              aria-pressed={isSelected}
              tabIndex={index === active ? 0 : -1}
              style={{ cursor: "pointer", outline: "none" }}
              onClick={() => {
                setActiveIndex(index);
                setSelectedIndex(index);
              }}
              onMouseEnter={() => setHoveredIndex(index)}
              onKeyDown={(event) => onKeyDown(event, index)}
              onFocus={() => {
                setActiveIndex(index);
                setFocusedIndex(index);
              }}
              onBlur={() => setFocusedIndex(null)}
            >
              {/* The whole column is the hit target, larger than the line itself. */}
              <rect x={index * SLOT} y={0} width={SLOT} height={HEIGHT} fill="transparent" />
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
        {readout ? formatOutlookDay(readout.day, readout.kind) : ""}
      </p>
    </div>
  );
}
