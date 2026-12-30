"""Test the risk levels on past dates (spec tasks/work/OV-04/OV-04/spec.md §6.3, §7.2; intent BR36).

Run from apps/api:  python -m app.modules.risks.evaluate

For each test date, the orders are scored exactly as on the data date, using only what was
recorded by then. Each scored order's later outcome comes from the full data: delivered on
time, delivered late (OV-03 BR14, v0.5), or no delivery recorded. Late rate = late ÷ delivered
(spec §13 OQ-02). Opens the database read-only and writes nothing.
"""

import sqlite3
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta

from app.core.config import database_path
from app.modules.risks import service

NOT_AT_RISK = "Not at risk"
GROUPS = (*service.LEVEL_ORDER, NOT_AT_RISK)


EVALUATION_MONTHS = 11


def evaluation_dates() -> list[date]:
    """The 11 month ends before the data date's month, oldest first (spec §7.2, §13 OQ-03).

    With the data date 30 June 2026: 31 July 2025 to 31 May 2026 (31 July 2017 to 31 May 2018
    in the Kaggle source, before app.db.date_shift).
    """
    dates, month_end = [], service.DATA_DATE.replace(day=1) - timedelta(days=1)
    for _ in range(EVALUATION_MONTHS):
        dates.append(month_end)
        month_end = month_end.replace(day=1) - timedelta(days=1)
    return dates[::-1]


@dataclass
class Tally:
    scored: int = 0
    on_time: int = 0
    late: int = 0
    no_delivery: int = 0

    def add(self, outcome: str) -> None:
        self.scored += 1
        setattr(self, outcome, getattr(self, outcome) + 1)

    @property
    def late_rate(self) -> str:
        delivered = self.on_time + self.late
        return f"{round(self.late / delivered * 100)}%" if delivered else "—"


@dataclass
class Evaluation:
    dates: list[date]
    pooled: dict[str, Tally] = field(default_factory=lambda: {g: Tally() for g in GROUPS})
    by_date: dict[date, dict[str, Tally]] = field(default_factory=dict)


def outcomes(db: sqlite3.Connection) -> dict[str, str]:
    """Each order's recorded outcome in the full data."""
    result = {}
    rows = db.execute(
        "SELECT order_id, order_delivered_customer_date, order_estimated_delivery_date FROM olist_orders"
    ).fetchall()
    for order_id, delivered, promised in rows:
        if not delivered:
            result[order_id] = "no_delivery"
        elif promised and delivered[:10] > promised[:10]:
            result[order_id] = "late"
        else:
            result[order_id] = "on_time"
    return result


def evaluate(db: sqlite3.Connection, dates: list[date] | None = None) -> Evaluation:
    dates = dates or evaluation_dates()
    evaluation = Evaluation(dates)
    outcome = outcomes(db)
    for as_of in dates:
        eligible, history = service.load_facts(db, as_of)
        scoring = service.score(eligible, history)
        levels = {scored.order.order_id: scored.order.level for scored in scoring.at_risk}
        tallies = {g: Tally() for g in GROUPS}
        for facts in eligible:
            group = levels.get(facts.order_id, NOT_AT_RISK)
            tallies[group].add(outcome[facts.order_id])
            evaluation.pooled[group].add(outcome[facts.order_id])
        evaluation.by_date[as_of] = tallies
    return evaluation


def report(evaluation: Evaluation) -> str:
    header = f"{'Group':<12} {'Scored':>7} {'On time':>8} {'Late':>6} {'Late rate':>10} {'No delivery':>12}"
    lines = [
        f"Risk levels tested on {len(evaluation.dates)} past dates "
        f"({evaluation.dates[0]} to {evaluation.dates[-1]}). Late rate = late / delivered.",
        "",
        "Pooled over all test dates",
        header,
    ]
    for group in GROUPS:
        t = evaluation.pooled[group]
        lines.append(f"{group:<12} {t.scored:>7} {t.on_time:>8} {t.late:>6} {t.late_rate:>10} {t.no_delivery:>12}")
    lines += ["", "Late rate by date", f"{'Date':<12} " + " ".join(f"{g:>12}" for g in GROUPS)]
    for as_of, tallies in evaluation.by_date.items():
        cells = " ".join(f"{tallies[g].late_rate + ' of ' + str(tallies[g].on_time + tallies[g].late):>12}" for g in GROUPS)
        lines.append(f"{as_of.isoformat():<12} {cells}")
    return "\n".join(lines)


def main() -> int:
    path = database_path()
    if not path.is_file():
        print(f"Olist database not found at {path}. Run `npm run data:import` first.", file=sys.stderr)
        return 1
    db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    try:
        print(report(evaluate(db)))
    except (service.RiskDataUnavailable, sqlite3.Error):
        print(service.RiskDataUnavailable.message, file=sys.stderr)
        return 1
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
