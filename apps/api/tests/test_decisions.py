"""DR-07 T4–T5: the decision store, the pending suggestions and the decisions route.

Spec tasks/work/OV-04/DR-07/spec.md §5, §7 steps 5–6, §8. Every store is a temporary file;
no test touches data/ or calls OpenAI.
"""

import hashlib
import json
import sqlite3
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.core import config
from app.main import app
from app.modules.investigations import agent, decisions
from app.modules.investigations.agent import Pending, PendingSuggestion
from tests.test_risk_orders import fresh_cache, make_db, rk2_order  # noqa: F401

FIGURES = (
    {"key": "order.days_left", "label": "Days left", "value": 20, "display": "20"},
    {"key": "reviews.past_reviews", "label": "Past reviews of this seller", "value": 0,
     "display": "No past reviews"},
)
NOW = datetime(2026, 12, 29, 9, 15, 2, 123456, tzinfo=timezone.utc)


def suggestion(suggestion_id="sug_a", order_id="t1", action="contact_seller",
               reason="The seller has not handed the order over in time."):
    return PendingSuggestion(suggestion_id, "inv_x", order_id, "2018-06-30", action, reason, FIGURES)


@pytest.fixture
def store(tmp_path):
    conn = sqlite3.connect(tmp_path / "decisions.db")
    decisions.migrate(conn)
    yield conn
    conn.close()


@pytest.fixture
def pending():
    found = Pending()
    found.add([suggestion("sug_a"), suggestion("sug_b", action="no_action", reason="Nothing to do yet.")])
    return found


def rows(conn):
    conn.row_factory = sqlite3.Row
    found = [dict(r) for r in conn.execute("SELECT * FROM decisions ORDER BY id")]
    conn.row_factory = None
    return found


def save(conn, pending, decision="approved", final_text=None, suggestion_id="sug_a", order_id="t1"):
    return decisions.save_decision(conn, order_id, suggestion_id, decision, final_text, pending,
                                   now=lambda: NOW)


# --- T4: migrations (spec §5) -----------------------------------------------------------


def test_migrate_creates_the_table_and_a_second_run_does_nothing(tmp_path):
    conn = sqlite3.connect(tmp_path / "d.db")
    decisions.migrate(conn)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    columns = [r[1] for r in conn.execute("PRAGMA table_info(decisions)")]
    assert columns == ["id", "suggestion_id", "investigation_id", "order_id", "data_date", "action",
                       "suggested_text", "final_text", "decision", "decided_at", "figures"]
    conn.execute("INSERT INTO decisions VALUES (1, 's', 'i', 'o', 'd', 'no_action', 't', 't', "
                 "'approved', 'x', '[]')")
    conn.commit()
    decisions.migrate(conn)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM decisions").fetchone()[0] == 1
    conn.close()


def test_a_failed_migration_rolls_back_and_raises_decisions_unavailable(tmp_path):
    folder = tmp_path / "migrations"
    folder.mkdir()
    (folder / "0001_ok.sql").write_text("CREATE TABLE a (x INTEGER);", encoding="utf-8")
    (folder / "0002_bad.sql").write_text("CREATE TABLE b (x INTEGER); INSERT INTO nope VALUES (1);",
                                         encoding="utf-8")
    (folder / "notes.sql").write_text("this is not a numbered migration", encoding="utf-8")
    conn = sqlite3.connect(tmp_path / "d.db")
    with pytest.raises(decisions.DecisionsUnavailable):
        decisions.migrate(conn, folder)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
    assert tables == {"a"}
    conn.close()


def test_the_store_refuses_an_unknown_decision_or_action(store):
    with pytest.raises(sqlite3.IntegrityError):
        store.execute("INSERT INTO decisions VALUES (1, 's', 'i', 'o', 'd', 'send_email', 't', 't', "
                      "'approved', 'x', '[]')")
    with pytest.raises(sqlite3.IntegrityError):
        store.execute("INSERT INTO decisions VALUES (1, 's', 'i', 'o', 'd', 'no_action', 't', 't', "
                      "'maybe', 'x', '[]')")


# --- T4: save_decision (spec §7 step 6; AC-89, AC-90, AC-98) -----------------------------------


def test_ac89_approve_saves_the_decision_time_and_suggested_text(store, pending):
    saved = save(store, pending)
    assert saved == decisions.SavedDecision(
        "sug_a", "approved", "2026-12-29T09:15:02Z", "The seller has not handed the order over in time."
    )
    [row] = rows(store)
    assert row == {
        "id": 1, "suggestion_id": "sug_a", "investigation_id": "inv_x", "order_id": "t1",
        "data_date": "2018-06-30", "action": "contact_seller",
        "suggested_text": "The seller has not handed the order over in time.",
        "final_text": "The seller has not handed the order over in time.",
        "decision": "approved", "decided_at": "2026-12-29T09:15:02Z",
        "figures": json.dumps([
            {"key": "order.days_left", "label": "Days left", "value": 20},
            {"key": "reviews.past_reviews", "label": "Past reviews of this seller", "value": 0},
        ]),
    }
    assert pending.get("sug_a") is None  # removed from memory after the save
    assert pending.get("sug_b") is not None


def test_ac89_edit_saves_the_trimmed_text_and_keeps_the_suggested_one(store, pending):
    saved = save(store, pending, "edited", "  Call the seller today.  ")
    assert saved.final_text == "Call the seller today."
    [row] = rows(store)
    assert row["decision"] == "edited"
    assert row["final_text"] == "Call the seller today."
    assert row["suggested_text"] == "The seller has not handed the order over in time."


def test_ac89_reject_saves_the_decision_with_the_suggested_text(store, pending):
    saved = save(store, pending, "rejected", suggestion_id="sug_b")
    assert (saved.decision, saved.final_text) == ("rejected", "Nothing to do yet.")
    assert [(r["suggestion_id"], r["decision"], r["action"]) for r in rows(store)] == [
        ("sug_b", "rejected", "no_action")
    ]


def test_an_edit_of_five_hundred_characters_is_accepted(store, pending):
    assert save(store, pending, "edited", "x" * 500).final_text == "x" * 500


@pytest.mark.parametrize(
    "decision, final_text",
    [
        ("maybe", None),
        ("", None),
        ("APPROVED", None),
        ("edited", None),
        ("edited", ""),
        ("edited", "   "),
        ("edited", "x" * 501),
        ("approved", "some text"),
        ("rejected", ""),
    ],
)
def test_an_invalid_decision_saves_nothing(store, pending, decision, final_text):
    with pytest.raises(decisions.InvalidDecision):
        save(store, pending, decision, final_text)
    assert rows(store) == []
    assert pending.get("sug_a") is not None


@pytest.mark.parametrize("suggestion_id, order_id", [("sug_zzz", "t1"), ("sug_a", "t2")])
def test_an_unknown_suggestion_or_another_orders_is_not_found(store, pending, suggestion_id, order_id):
    with pytest.raises(decisions.SuggestionNotFound):
        save(store, pending, suggestion_id=suggestion_id, order_id=order_id)
    assert rows(store) == []


def test_an_expired_suggestion_is_not_found(store):
    clock = [0.0]
    expiring = Pending(clock=lambda: clock[0])
    expiring.add([suggestion("sug_a")])
    clock[0] = agent.PENDING_SECONDS - 1
    assert expiring.get("sug_a") is not None
    clock[0] = agent.PENDING_SECONDS
    with pytest.raises(decisions.SuggestionNotFound):
        save(store, expiring)


def test_ac98_a_second_decision_is_refused_and_the_first_stays(store, pending):
    save(store, pending, "edited", "Call the seller.")
    first = rows(store)
    for decision, text in (("approved", None), ("rejected", None), ("edited", "Other text.")):
        with pytest.raises(decisions.DecisionAlreadyMade):
            save(store, pending, decision, text)
    assert rows(store) == first


def test_ac98_two_saves_of_one_pending_suggestion_meet_the_unique_rule(store, pending):
    """The same suggestion still pending twice, as with two requests at once."""
    save(store, pending)
    pending.add([suggestion("sug_a")])
    with pytest.raises(decisions.DecisionAlreadyMade):
        save(store, pending, "rejected")
    assert [r["decision"] for r in rows(store)] == ["approved"]


def test_ac90_a_store_that_cannot_be_written_is_unavailable_and_the_suggestion_waits(tmp_path, pending):
    path = tmp_path / "decisions.db"
    conn = sqlite3.connect(path)
    decisions.migrate(conn)
    conn.close()
    read_only = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    with pytest.raises(decisions.DecisionsUnavailable):
        save(read_only, pending)
    read_only.close()
    assert pending.get("sug_a") is not None


# --- T5: the pending suggestions (spec §7 step 5) ----------------------------------------------


def test_ids_are_prefixed_and_random():
    made = {agent.new_id("sug") for _ in range(200)}
    assert len(made) == 200
    for found in made:
        assert found.startswith("sug_") and len(found) == 4 + 22
        assert all(c.isalnum() or c in "-_" for c in found[4:])


def test_at_most_the_limit_is_kept_and_the_oldest_go_first():
    small = Pending(limit=3)
    small.add([suggestion(f"sug_{n}") for n in range(5)])
    assert len(small) == 3
    assert small.get("sug_0") is None and small.get("sug_1") is None
    assert small.get("sug_4") is not None
    assert agent.MAX_PENDING == 1_000 and agent.PENDING_SECONDS == 24 * 60 * 60


# --- T5: the decisions route (spec §6.1, §8) -------------------------------------------------------


@pytest.fixture
def route(tmp_path, monkeypatch, make_db):
    """POST …/decisions with a temporary store, the imported database fixed, and two pending."""
    monkeypatch.setenv("DECISIONS_DB_PATH", str(tmp_path / "store" / "decisions.db"))
    monkeypatch.setenv("DATABASE_PATH", str(make_db([rk2_order("t1")])))
    agent.PENDING.clear()
    agent.PENDING.add([suggestion("sug_a"), suggestion("sug_b", action="no_action", reason="Nothing.")])
    client = TestClient(app)

    def post(body, order_id="t1"):
        return client.post(f"/api/risks/orders/{order_id}/decisions", json=body)

    yield post
    agent.PENDING.clear()


def stored(tmp_path):
    conn = sqlite3.connect(tmp_path / "store" / "decisions.db")
    found = rows(conn)
    conn.close()
    return found


def test_ac89_the_route_saves_each_kind_of_decision(route, tmp_path):
    approved = route({"suggestion_id": "sug_a", "decision": "approved"})
    assert approved.status_code == 200
    body = approved.json()
    assert body["suggestion_id"] == "sug_a" and body["decision"] == "approved"
    assert body["final_text"] == "The seller has not handed the order over in time."
    assert datetime.strptime(body["decided_at"], "%Y-%m-%dT%H:%M:%SZ")
    edited = route({"suggestion_id": "sug_b", "decision": "edited", "final_text": " Check again. "})
    assert edited.status_code == 200 and edited.json()["final_text"] == "Check again."
    assert [(r["suggestion_id"], r["decision"], r["final_text"]) for r in stored(tmp_path)] == [
        ("sug_a", "approved", "The seller has not handed the order over in time."),
        ("sug_b", "edited", "Check again."),
    ]


def test_the_route_creates_the_store_on_the_first_decision(route, tmp_path):
    assert not (tmp_path / "store" / "decisions.db").exists()
    assert route({"suggestion_id": "sug_a", "decision": "rejected"}).status_code == 200
    assert (tmp_path / "store" / "decisions.db").is_file()


@pytest.mark.parametrize(
    "body",
    [
        {"suggestion_id": "sug_a", "decision": "maybe"},
        {"suggestion_id": "sug_a", "decision": "edited"},
        {"suggestion_id": "sug_a", "decision": "edited", "final_text": "  "},
        {"suggestion_id": "sug_a", "decision": "edited", "final_text": "x" * 501},
        {"suggestion_id": "sug_a", "decision": "approved", "final_text": "x"},
    ],
)
def test_route_invalid_decision_is_422_with_the_error_shape(route, body):
    response = route(body)
    assert response.status_code == 422
    assert response.json() == {"detail": {"code": "INVALID_DECISION", "message": "The decision is not valid."}}


def test_route_unknown_suggestion_is_422_suggestion_not_found(route):
    for body, order_id in (({"suggestion_id": "sug_nope", "decision": "approved"}, "t1"),
                           ({"suggestion_id": "sug_a", "decision": "approved"}, "t2")):
        response = route(body, order_id)
        assert response.status_code == 422
        assert response.json() == {"detail": {"code": "SUGGESTION_NOT_FOUND",
                                              "message": "This suggestion is no longer available."}}


def test_route_second_decision_is_422_decision_already_made(route, tmp_path):
    assert route({"suggestion_id": "sug_a", "decision": "approved"}).status_code == 200
    response = route({"suggestion_id": "sug_a", "decision": "rejected"})
    assert response.status_code == 422
    assert response.json() == {"detail": {
        "code": "DECISION_ALREADY_MADE", "message": "A decision has already been saved for this suggestion."}}
    assert [r["decision"] for r in stored(tmp_path)] == ["approved"]


def test_ac90_route_store_unavailable_is_503_and_the_suggestion_waits(route, tmp_path, monkeypatch):
    blocker = tmp_path / "a-file"
    blocker.write_text("not a folder", encoding="utf-8")
    monkeypatch.setenv("DECISIONS_DB_PATH", str(blocker / "decisions.db"))
    response = route({"suggestion_id": "sug_a", "decision": "approved"})
    assert response.status_code == 503
    assert response.json() == {"detail": {"code": "DECISIONS_UNAVAILABLE",
                                          "message": "Your decision could not be saved."}}
    assert agent.PENDING.get("sug_a") is not None


def test_ac90_a_store_that_fails_to_migrate_is_503(route, tmp_path, monkeypatch):
    bad = tmp_path / "bad.db"
    bad.write_bytes(b"this is not a SQLite database at all, just bytes" * 20)
    monkeypatch.setenv("DECISIONS_DB_PATH", str(bad))
    response = route({"suggestion_id": "sug_a", "decision": "approved"})
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "DECISIONS_UNAVAILABLE"


@pytest.mark.parametrize(
    "body, order_id",
    [
        ({"decision": "approved"}, "t1"),
        ({"suggestion_id": "sug_a"}, "t1"),
        ({"suggestion_id": "sug_a", "decision": "approved"}, "x" * 65),
    ],
)
def test_route_a_body_fastapi_rejects_keeps_the_standard_422(route, body, order_id):
    response = route(body, order_id)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


def test_decisions_never_change_the_imported_database(route, tmp_path):
    path = config.database_path()
    before = hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size
    route({"suggestion_id": "sug_a", "decision": "approved"})
    route({"suggestion_id": "sug_b", "decision": "edited", "final_text": "Text."})
    route({"suggestion_id": "sug_b", "decision": "rejected"})
    assert (hashlib.sha256(path.read_bytes()).hexdigest(), path.stat().st_size) == before
    assert config.decisions_db_path() != path


def test_decisions_db_path_defaults_beside_the_imported_database(monkeypatch, tmp_path):
    monkeypatch.delenv("DECISIONS_DB_PATH", raising=False)
    assert config.decisions_db_path() == config.REPO_ROOT / "data" / "decisions.db"
    monkeypatch.setenv("DECISIONS_DB_PATH", str(tmp_path / "x.db"))
    assert config.decisions_db_path() == tmp_path / "x.db"


# --- T13 review fix: two first decisions at once (plan §18.1 #4) ------------------------------


def test_connections_migrating_a_new_store_at_once_apply_it_once(tmp_path):
    import threading

    path = tmp_path / "decisions.db"
    errors, start = [], threading.Barrier(8)

    def worker():
        conn = sqlite3.connect(path, timeout=10)
        try:
            start.wait()
            decisions.migrate(conn)
        except Exception as exc:  # recorded, then asserted below
            errors.append(exc)
        finally:
            conn.close()

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert errors == []
    conn = sqlite3.connect(path)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM decisions").fetchone()[0] == 0
    conn.close()


def test_a_migration_with_two_statements_on_a_line_applies_both(tmp_path):
    folder = tmp_path / "migrations"
    folder.mkdir()
    (folder / "0001_two.sql").write_text(
        "-- two statements; and a ';' in a string\n"
        "CREATE TABLE a (x TEXT); INSERT INTO a VALUES ('x;y');\n", encoding="utf-8")
    conn = sqlite3.connect(tmp_path / "d.db")
    decisions.migrate(conn, folder)
    assert conn.execute("SELECT x FROM a").fetchall() == [("x;y",)]
    assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    conn.close()
