"""Helpers for the chatbot tests: a small Olist-shaped database and a fake OpenAI client.

No test calls the real OpenAI API. Sub-agents run in parallel threads, so the fake client
answers each caller (the master's route and compose calls, each sub-agent) from its own
script, chosen by the system prompt of the call.
"""

import copy
import json
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

from openai.types.chat import ChatCompletionMessage

from app.db.importer import _create_table
from app.db.olist import TABLES
from app.db.session import connect_readonly
from tests.test_investigation_agent import completion, tools  # noqa: F401  (re-exported)


def build_db(path: Path, orders=(), inventory=()) -> Path:
    """Every imported table, with ``orders`` rows: (order_id, status, purchased, delivered,
    estimated), dates as YYYY-MM-DD or None."""
    conn = sqlite3.connect(path)
    for table in TABLES:
        _create_table(conn, table)
    conn.executemany(
        "INSERT INTO olist_orders (order_id, customer_id, order_status, order_purchase_timestamp,"
        " order_approved_at, order_delivered_carrier_date, order_delivered_customer_date,"
        " order_estimated_delivery_date) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(oid, f"c-{oid}", status, f"{bought} 10:00:00", f"{bought} 11:00:00",
          f"{delivered} 09:00:00" if delivered else None,
          f"{delivered} 15:00:00" if delivered else None,
          f"{estimated} 00:00:00" if estimated else None)
         for oid, status, bought, delivered, estimated in orders],
    )
    conn.executemany(
        "INSERT INTO retail_store_inventory (date, store_id, product_id, category, region,"
        " inventory_level, units_sold, units_ordered, demand_forecast, price, discount,"
        " weather_condition, holiday_promotion, competitor_pricing, seasonality)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 10.0, 0, 'Sunny', 0, 10.0, 'Summer')",
        list(inventory),
    )
    conn.commit()
    conn.close()
    return path


def db_factory(path: Path):
    @contextmanager
    def open_db():
        conn = connect_readonly(path)
        try:
            yield conn
        finally:
            conn.close()

    return open_db


# --- Model turns -----------------------------------------------------------------------------

def content(value) -> object:
    """A final model turn whose content is ``value`` as JSON (or as given, when a str)."""
    text = value if isinstance(value, str) else json.dumps(value)
    return completion(ChatCompletionMessage(role="assistant", content=text))


def route(action="answer", agents=(), question=""):
    return content({"action": action, "question": question,
                    "agents": [{"agent": a, "task": t} for a, t in agents]})


def answer(findings, missing="", status="answered"):
    return content({"status": status, "findings": findings, "missing": missing})


def reply(text):
    return content({"reply": text})


def call(name, **args):
    return (name, json.dumps(args))


# --- The fake client -------------------------------------------------------------------------

ROLES = {
    "route": "for an operations team",  # only the route prompt says this
    "compose": "Write the reply to the user's",
}


class _Raw:
    def __init__(self, value):
        self.value = value

    def parse(self):
        return self.value


class Fake:
    """Stands in for openai.OpenAI. ``scripts`` maps a role ("route", "compose" or a text the
    sub-agent's instructions contain) to its list of steps: a completion, an exception to
    raise, or a callable taking the request and giving one of those."""

    def __init__(self, **scripts):
        self.scripts = {role: list(steps) for role, steps in scripts.items()}
        self.calls: dict[str, list[dict]] = {role: [] for role in scripts}
        self.options: list[dict] = []
        self._lock = threading.Lock()
        self.chat = self.completions = self.with_raw_response = self

    def with_options(self, **options):
        self.options.append(options)
        return self

    def _role(self, system: str) -> str:
        for role, marker in ROLES.items():
            if marker in system and role in self.scripts:
                return role
        for role in self.scripts:
            if role not in ROLES and role in system:
                return role
        raise AssertionError(f"no script for system prompt: {system[:80]!r}")

    def parse(self, **kwargs):
        return _Raw(self.create(**kwargs))

    def create(self, **kwargs):
        role = self._role(kwargs["messages"][0]["content"])
        with self._lock:
            self.calls[role].append(copy.deepcopy(kwargs))
            if not self.scripts[role]:
                raise AssertionError(f"script for {role!r} ran out")
            step = self.scripts[role].pop(0)
        if callable(step) and not isinstance(step, Exception):
            step = step(kwargs)
        if isinstance(step, Exception):
            raise step
        return step


DELIVERY = "orders and delivery agent"  # in the delivery agent's instructions
