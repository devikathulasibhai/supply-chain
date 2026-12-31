"""Figures: every number, date or ID the chatbot shows comes from one of these.

A tool returns figures. The AI cites them as ``{key}`` placeholders and may write no digit
anywhere else; the server checks that and fills each placeholder with the figure's display
text. This is the same rule the demand agent uses (``app/modules/outlook/agent.py``).
"""

import re
from dataclasses import dataclass, replace
from datetime import date
from typing import Literal

NOT_AVAILABLE = "Not available"

PLACEHOLDER = re.compile(r"\{([A-Za-z0-9_.]+)\}")
_DIGIT = re.compile(r"\d")
# An ID such as P0001, S001 or an order ID: letters and digits, with at least one of each.
_ID = re.compile(r"(?=[A-Za-z0-9]*[A-Za-z])(?=[A-Za-z0-9]*\d)[A-Za-z0-9]{3,40}")
_FILL = re.compile(PLACEHOLDER.pattern + r"(%?)")  # a placeholder, and a "%" written after it


@dataclass(frozen=True)
class Figure:
    key: str
    label: str
    value: int | float | str | None  # None: the data has no value; it can never be cited
    display: str
    kind: Literal["count", "percent", "date", "text"] = "text"
    notice: str = ""  # a fixed sentence the reply gets whenever it cites this figure


def count(value: int) -> str:
    return f"{value:,}".replace("-", "\u2212")  # a true minus sign, as the dashboard uses


def percent(value: float | None) -> str:
    if value is None:
        return NOT_AVAILABLE
    return f"{value:.1f}%".replace("-", "\u2212")


def long_date(day: date) -> str:
    return f"{day.day} {day:%B %Y}"


def count_figure(key: str, label: str, value: int) -> Figure:
    return Figure(key, label, value, count(value), "count")


def percent_figure(key: str, label: str, value: float | None) -> Figure:
    rounded = None if value is None else round(value, 1)
    return Figure(key, label, rounded, percent(rounded), "percent")


def date_figure(key: str, label: str, day: date) -> Figure:
    return Figure(key, label, day.isoformat(), long_date(day), "date")


def decimal_figure(key: str, label: str, value: float | None, unit: str = "") -> Figure:
    """A number with one decimal and an optional unit word, such as "1.9 days"."""
    if value is None:
        return Figure(key, label, None, NOT_AVAILABLE)
    rounded = round(value, 1)
    shown = f"{rounded:,.1f}".replace("-", "\u2212")
    return Figure(key, label, rounded, f"{shown} {unit}".strip())


def units_figure(key: str, label: str, value: int, unit: str) -> Figure:
    """A whole number shown with its unit, such as "1 unit" or "9 days" ("unit" / "day")."""
    return Figure(key, label, value, f"{count(value)} {unit if value == 1 else unit + 's'}", "count")


def text_figure(key: str, label: str, value: str | None) -> Figure:
    return Figure(key, label, value, value if value is not None else NOT_AVAILABLE)


def check_text(text: str, figures: dict[str, Figure]) -> str | None:
    """The first problem with ``text``, or None: an unknown or empty placeholder, a "%" after
    a figure that is not a percentage, or a digit outside the placeholders.

    An ID a tool returned (a text figure such as P0001, or one in a list such as
    "S001, S002") may also be written as it is.
    """
    for match in _FILL.finditer(text):
        figure = figures.get(match.group(1))
        if figure is None or figure.value is None:
            return "unknown_key"
        if match.group(2) and figure.kind != "percent":
            return "unit"
    ids = {part for f in figures.values() if f.kind == "text" and isinstance(f.value, str)
           for part in re.split(r"[,\s]+", f.value) if _ID.fullmatch(part)}
    rest = PLACEHOLDER.sub("", text)
    rest = re.sub(r"\b[A-Za-z0-9]+\b", lambda m: "" if m.group(0) in ids else m.group(0), rest)
    if _DIGIT.search(rest):
        return "digit"
    return None


_REPEATED_UNIT = re.compile(r"\b(unit|day)(s?)\s+\1s?\b")
_ONE_PLURAL = re.compile(r"(?<![\d.,])1 (unit|day)s\b")


def tidy(text: str) -> str:
    """A unit word the AI wrote after a figure that already shows it is dropped ("4 days days"
    reads "4 days"), and "1 units" reads "1 unit". No number is touched."""
    return _ONE_PLURAL.sub(r"1 \1", _REPEATED_UNIT.sub(lambda m: m.group(1) + m.group(2), text))


def fill(text: str, figures: dict[str, Figure]) -> str:
    """``text`` with each placeholder replaced by its figure's display text (check first).

    A display text already holds its unit, so a "%" the AI wrote after a percentage is dropped,
    and so is a repeated unit word (``tidy``).
    """
    def display(match: re.Match[str]) -> str:
        return figures[match.group(1)].display  # it already ends in "%" for a percentage

    return tidy(_FILL.sub(display, text))


def cited(text: str, figures: dict[str, Figure]) -> list[Figure]:
    """The figures ``text`` cites, once each, in order."""
    keys = dict.fromkeys(PLACEHOLDER.findall(text))
    return [figures[key] for key in keys if key in figures]


def prefixed(text: str, prefix: str) -> str:
    """``text`` with every placeholder ``{k}`` renamed ``{prefix.k}``."""
    return PLACEHOLDER.sub(lambda m: "{" + f"{prefix}.{m.group(1)}" + "}", text)


def renamed(figure: Figure, key: str) -> Figure:
    return replace(figure, key=key)


def points(value: float) -> str:
    return f"{value:.1f} percentage points".replace("-", "\u2212")


def compare(first: Figure, second: Figure) -> list[Figure]:
    """The change from ``first`` to ``second``, worked out by the server. Both must be counts
    or both percentages (raises ValueError otherwise)."""
    if first.kind != second.kind or first.kind not in ("count", "percent") \
            or not isinstance(first.value, (int, float)) or not isinstance(second.value, (int, float)):
        raise ValueError("Only two counts or two percentages can be compared.")
    figures = [renamed(first, "first"), renamed(second, "second")]
    if first.kind == "percent":
        change = round(second.value - first.value, 1)
        return [*figures, Figure("change", "Change from first to second, in percentage points",
                                 change, points(change), "text")]
    change = int(second.value - first.value)
    change_pct = None if first.value == 0 else (second.value - first.value) / first.value * 100
    return [*figures, count_figure("change", "Change from first to second (second minus first)", change),
            percent_figure("change_percent", "Change from first to second, as a percentage of first",
                           change_pct)]
