import { useRef, useState, type KeyboardEvent } from "react";
import { formatCount, formatDayLine, formatLongDate, type DailyCount } from "./api.ts";

// Plain SVG, no chart library (spec §11). Colours come from the theme (styles/theme.css)
// through the chart__ classes in styles/app.css. Axis labels, the legend and the hover note
// are HTML around the SVG, so the stretched SVG never distorts their text.

// viewBox units; the SVG stretches to the section's width.
const SLOT = 10; // one day
const GAP = 2; // surface gap between adjacent bars
const HEIGHT = 100;

const LEGEND = {
  bars: "Orders placed per day",
  selected: "Selected day (click a bar)",
};
const Y_TITLE = "Number of orders";

const monthTick = new Intl.DateTimeFormat("en-GB", { month: "short", timeZone: "UTC" });
const monthYearTick = new Intl.DateTimeFormat("en-GB", { month: "short", year: "numeric", timeZone: "UTC" });
const dayTick = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });

function utc(isoDate: string): Date {
  return new Date(`${isoDate}T00:00:00Z`);
}

/** Round gridline steps (1, 2 or 5 × a power of ten) giving about four lines up to `largest`. */
export function countTicks(largest: number): number[] {
  if (largest <= 0) return [0];
  const rough = largest / 4;
  const magnitude = 10 ** Math.floor(Math.log10(rough));
  const normalised = rough / magnitude;
  const step = Math.max(1, (normalised <= 1 ? 1 : normalised <= 2 ? 2 : normalised <= 5 ? 5 : 10) * magnitude);
  const top = Math.ceil(largest / step) * step;
  const ticks: number[] = [];
  for (let value = 0; value <= top; value += step) ticks.push(value);
  return ticks;
}

interface DateTick {
  index: number;
  label: string;
  /** Hidden on small screens, so the labels that stay do not crowd. */
  minor: boolean;
}

/** Month starts for a period over about 4 months, otherwise about 7 labels evenly apart. */
export function dateTicks(daily: DailyCount[]): DateTick[] {
  if (daily.length > 124) {
    const ticks: DateTick[] = [];
    daily.forEach((day, index) => {
      if (!day.date.endsWith("-01")) return;
      const date = utc(day.date);
      const withYear = ticks.length === 0 || date.getUTCMonth() === 0;
      ticks.push({
        index,
        label: (withYear ? monthYearTick : monthTick).format(date),
        minor: ticks.length % 3 !== 0,
      });
    });
    return ticks;
  }
  const step = Math.max(1, Math.ceil(daily.length / 7));
  const ticks: DateTick[] = [];
  for (let index = 0; index < daily.length; index += step) {
    ticks.push({ index, label: dayTick.format(utc(daily[index].date)), minor: ticks.length % 2 !== 0 });
  }
  return ticks;
}

/** True for focus from the keyboard; browsers without :focus-visible count every focus. */
function isFocusVisible(element: Element): boolean {
  try {
    return element.matches(":focus-visible");
  } catch {
    return true;
  }
}

interface DailyOrdersChartProps {
  daily: DailyCount[];
}

export default function DailyOrdersChart({ daily }: DailyOrdersChartProps) {
  const [selectedDate, setSelectedDate] = useState<string | null>(null);
  const [activeIndex, setActiveIndex] = useState(0);
  const [focusedIndex, setFocusedIndex] = useState<number | null>(null);
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);
  // Focus from the keyboard shows the note; a click shows the day below the chart instead.
  const [keyboardFocus, setKeyboardFocus] = useState(false);
  const barRefs = useRef<Array<SVGGElement | null>>([]);

  const selected = daily.find((day) => day.date === selectedDate);
  // A new period may not contain the active bar; keep one bar in the Tab order.
  const active = Math.min(activeIndex, Math.max(daily.length - 1, 0));
  const largest = Math.max(0, ...daily.map((day) => day.orders));
  const yTicks = countTicks(largest);
  const top = Math.max(yTicks[yTicks.length - 1], 1);
  const xTicks = dateTicks(daily);
  const width = Math.max(daily.length, 1) * SLOT;
  const slots = Math.max(daily.length, 1);

  const first = daily[0];
  const last = daily[daily.length - 1];
  const xTitle =
    first && last ? `Order date, ${formatLongDate(first.date)} to ${formatLongDate(last.date)}` : "Order date";

  // The note follows the pointer; with no pointer over the chart, the bar focused by keyboard.
  const noteIndex = hoveredIndex ?? (keyboardFocus ? focusedIndex : null);
  const noteDay = noteIndex === null ? undefined : daily[noteIndex];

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
    <div className="chart">
      <ul className="chart__legend" aria-label="Legend">
        <li>
          <span className="chart__swatch chart__swatch--bar" aria-hidden="true" />
          {LEGEND.bars}
        </li>
        <li>
          <span className="chart__swatch chart__swatch--selected" aria-hidden="true" />
          {LEGEND.selected}
        </li>
      </ul>

      <div className="chart__frame">
        <div className="chart__y-title" aria-hidden="true">
          {Y_TITLE}
        </div>
        <div className="chart__y-ticks" aria-hidden="true">
          {/* Invisible widest label: gives the column its width. */}
          <span className="chart__y-spacer">{formatCount(top)}</span>
          {yTicks.map((value) => (
            <span key={value} className="chart__y-tick" style={{ bottom: `${(value / top) * 100}%` }}>
              {formatCount(value)}
            </span>
          ))}
        </div>

        <div className="chart__plot" onMouseLeave={() => setHoveredIndex(null)}>
          <svg
            className="chart__svg"
            role="group"
            aria-label={`${LEGEND.bars}. Y axis: ${Y_TITLE}. X axis: ${xTitle}.`}
            viewBox={`0 0 ${width} ${HEIGHT}`}
            preserveAspectRatio="none"
            width="100%"
            height="200"
          >
            {yTicks.slice(1).map((value) => {
              const y = HEIGHT - (value / top) * HEIGHT;
              return (
                <line key={value} x1={0} x2={width} y1={y} y2={y} className="chart__grid" vectorEffect="non-scaling-stroke" />
              );
            })}
            <line x1={0} x2={width} y1={HEIGHT} y2={HEIGHT} className="chart__baseline" vectorEffect="non-scaling-stroke" />
            {daily.map((day, index) => {
              const height = (day.orders / top) * HEIGHT;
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
                  onFocus={(event) => {
                    setActiveIndex(index);
                    setFocusedIndex(index);
                    setKeyboardFocus(isFocusVisible(event.currentTarget));
                  }}
                  onBlur={() => setFocusedIndex(null)}
                  onMouseEnter={() => setHoveredIndex(index)}
                >
                  {/* The whole column is the hit target, so days with 0 orders can be selected too. */}
                  <rect x={index * SLOT} y={0} width={SLOT} height={HEIGHT} fill="transparent" />
                  <rect
                    data-bar=""
                    x={index * SLOT + GAP / 2}
                    y={HEIGHT - height}
                    width={SLOT - GAP}
                    height={height}
                    className={isSelected ? "chart__bar chart__bar--selected" : "chart__bar"}
                  />
                  {/* Keyboard only: around a clicked day, at a year's width it would look like a bar. */}
                  {focusedIndex === index && keyboardFocus && (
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
          {noteDay && noteIndex !== null && (
            // The bar's own label already says this to screen readers.
            <div
              className="chart__tooltip"
              data-align={noteIndex / slots < 0.15 ? "start" : noteIndex / slots > 0.85 ? "end" : "middle"}
              style={{
                left: `${((noteIndex + 0.5) / slots) * 100}%`,
                bottom: `${(noteDay.orders / top) * 100}%`,
              }}
              aria-hidden="true"
            >
              {formatDayLine(noteDay)}
            </div>
          )}
        </div>

        <div className="chart__x-ticks" aria-hidden="true">
          {xTicks.map((tick) => (
            <span
              key={tick.index}
              className="chart__x-tick"
              data-minor={tick.minor ? "" : undefined}
              style={{ left: `${((tick.index + 0.5) / slots) * 100}%` }}
            >
              {tick.label}
            </span>
          ))}
        </div>
        <div className="chart__x-title">{xTitle}</div>
      </div>

      <p className="chart__selection" aria-live="polite">{selected ? formatDayLine(selected) : ""}</p>
    </div>
  );
}
