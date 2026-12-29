"""OV-04 (#55): the evaluation command (spec tasks/work/OV-04/OV-04/spec.md §6.3, §7.2; AC-39)."""

import hashlib
from datetime import date

from app.modules.risks import evaluate
from tests.test_risk_orders import item, make_db, open_db, order  # noqa: F401  (fixtures)

AS_OF = date(2017, 7, 31)


def pairs():
    return [
        # At risk (RK2, High) on 31 July 2017, then delivered late.
        (order("late", purchased="2017-07-28 10:00:00", promised="2017-08-15 00:00:00",
               delivered="2017-08-20 10:00:00", carrier="2017-08-02 10:00:00", status="delivered"),
         [item("late", limit="2017-07-30 00:00:00")]),
        # At risk (RK2, High), never delivered.
        (order("lost", purchased="2017-07-28 10:00:00", promised="2017-08-15 00:00:00"),
         [item("lost", limit="2017-07-30 00:00:00")]),
        # Eligible, matches no rule, delivered on time.
        (order("fine", purchased="2017-07-28 10:00:00", promised="2017-08-20 00:00:00",
               delivered="2017-08-10 10:00:00", carrier="2017-08-02 10:00:00", status="delivered"),
         [item("fine", limit="2017-08-03 00:00:00")]),
    ]


def test_ac39_dates_are_the_eleven_month_ends_before_d():
    dates = evaluate.evaluation_dates()

    assert len(dates) == 11
    assert (dates[0], dates[-1]) == (date(2017, 7, 31), date(2018, 5, 31))
    assert date(2018, 2, 28) in dates
    assert all(d < date(2018, 6, 30) for d in dates)


def test_ac39_late_rate_per_level_from_later_outcomes(make_db, open_db):
    result = evaluate.evaluate(open_db(make_db(pairs())), [AS_OF])

    high, other = result.pooled["High"], result.pooled[evaluate.NOT_AT_RISK]
    assert (high.scored, high.on_time, high.late, high.no_delivery) == (2, 0, 1, 1)
    assert high.late_rate == "100%"
    assert (other.scored, other.on_time, other.late) == (1, 1, 0)
    assert other.late_rate == "0%"
    assert result.pooled["Low"].late_rate == "—"


def test_ac39_the_command_prints_a_table_and_writes_nothing(make_db, monkeypatch, capsys):
    path = make_db(pairs())
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.setattr(evaluate, "evaluation_dates", lambda: [AS_OF])

    assert evaluate.main() == 0

    out = capsys.readouterr().out
    assert "Pooled over all test dates" in out
    assert "High" in out and "Not at risk" in out
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before


def test_ac39_the_command_exits_1_without_a_database(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "missing.db"))

    assert evaluate.main() == 1
    assert "not found" in capsys.readouterr().err
