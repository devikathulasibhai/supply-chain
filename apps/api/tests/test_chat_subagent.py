"""A sub-agent: its tool loop, its checks and its limits. The model is a scripted fake."""

import json

import httpx
import openai
import pytest

from app.modules.chat import subagent
from app.modules.chat.agents import DELIVERY
from tests.chat_helpers import DELIVERY as ROLE
from tests.chat_helpers import Fake, answer, build_db, call, db_factory, tools
from tests.test_chat_tools import JUNE, ORDERS

_REQUEST = httpx.Request("POST", "https://example.invalid/v1")
DELIVERED = "Of orders placed from {delivery_1.period_start} to {delivery_1.period_end}, " \
            "{delivery_1.delivered} were delivered."


@pytest.fixture
def factory(tmp_path):
    return db_factory(build_db(tmp_path / "olist.db", ORDERS))


def run(factory, *steps, clock=None, deadline=1e9):
    fake = Fake(**{ROLE: steps})
    kwargs = {"clock": (lambda: clock[0])} if clock else {}
    result = subagent.run_subagent(DELIVERY, "How many June orders were delivered?",
                                   db_factory=factory, client=fake, deadline=deadline, **kwargs)
    return result, fake


def tool_replies(request):
    return [json.loads(m["content"]) for m in request["messages"] if m["role"] == "tool"]


def test_a_lookup_then_an_answer_gives_checked_findings_with_their_figures(factory):
    result, fake = run(factory, tools(call("get_delivery_performance", **JUNE)), answer(DELIVERED))
    assert result.status == "answered" and result.reason == ""
    assert result.findings == DELIVERED
    assert result.figures["delivery_1.delivered"].value == 2
    assert result.figures["delivery_1.delivered"].display == "2"
    assert result.lookups == ["get_delivery_performance"]
    # The AI is sent each figure's value, kind and label, and the tool's note.
    sent = tool_replies(fake.calls[ROLE][1])[0]
    assert sent["figures"]["delivery_1.delivered"] == {
        "value": 2, "kind": "count", "label": "Orders placed in the period and delivered"}
    assert "PLACED in the period" in sent["note"]


def test_the_instructions_and_rules_go_first_and_the_tools_include_compare(factory):
    _, fake = run(factory, answer("", "Nothing to look up.", status="no_data"))
    request = fake.calls[ROLE][0]
    assert request["messages"][0]["content"].startswith("You are the orders and delivery agent")
    assert "Write no digit at all outside the" in request["messages"][0]["content"]
    names = [t["function"]["name"] for t in request["tools"]]
    assert names == [*(t.name for t in DELIVERY.tools), "compare_figures"]
    assert request["response_format"]["json_schema"]["name"] == "sub_agent_answer"


def test_no_data_is_a_valid_answer(factory):
    result, _ = run(factory, answer("", "Delivery by seller is not available.", status="no_data"))
    assert result.status == "no_data" and result.missing == "Delivery by seller is not available."


@pytest.mark.parametrize("findings, reason", [
    ("Two orders were delivered in 2026.", "digit"),
    ("{delivery_1.nope} orders were delivered.", "unknown_key"),
    ("{delivery_1.delivered}% were delivered.", "unit"),
])
def test_findings_that_fail_the_check_twice_fail_the_agent(factory, findings, reason):
    result, fake = run(factory, tools(call("get_delivery_performance", **JUNE)), answer(findings),
                       answer(findings))
    assert result.status == "failed" and result.reason == reason and result.figures == {}
    rewrite = fake.calls[ROLE][2]
    assert rewrite["messages"][-1]["content"] == subagent.REPAIR[reason]
    assert rewrite["tool_choice"] == "none"


def test_a_failed_check_gets_one_rewrite_that_can_pass(factory):
    result, fake = run(factory, tools(call("get_delivery_performance", **JUNE)),
                       answer("2 orders were delivered in June."), answer(DELIVERED))
    assert result.status == "answered" and result.findings == DELIVERED
    assert len(fake.calls[ROLE]) == 3


def test_answered_with_no_findings_fails(factory):
    result, _ = run(factory, answer("  "), answer("  "))
    assert result.status == "failed" and result.reason == "invalid_output"


def test_output_that_is_not_the_json_answer_fails(factory):
    from tests.chat_helpers import content
    result, _ = run(factory, content("Two orders."), content("Still two."))
    assert result.status == "failed" and result.reason == "invalid_output"


def test_no_rewrite_is_asked_for_when_no_call_is_left(factory):
    june = call("get_delivery_performance", **JUNE)
    result, fake = run(factory, *[tools(june)] * 4, answer("Two in 2026."))
    assert result.status == "failed" and result.reason == "digit"
    assert len(fake.calls[ROLE]) == subagent.MAX_CALLS


def test_a_bad_input_goes_back_to_the_ai_as_an_error_and_counts(factory):
    bad = call("get_delivery_performance", start="2026-06-01", end="2026-12-31")
    result, fake = run(factory, tools(bad), answer("", "The period is after the data date.",
                                                   status="no_data"))
    assert "error" in tool_replies(fake.calls[ROLE][1])[0]
    assert result.lookups == ["get_delivery_performance"] and result.status == "no_data"


def test_an_unknown_tool_is_answered_with_an_error(factory):
    result, fake = run(factory, tools(call("run_sql", query="DELETE FROM olist_orders")),
                       answer("", "No lookup for that.", status="no_data"))
    assert tool_replies(fake.calls[ROLE][1])[0] == {"error": "There is no such lookup."}


def test_two_periods_get_their_own_keys_and_compare_is_worked_out_by_the_server(factory):
    may = call("get_delivery_performance", start="2026-05-01", end="2026-05-31")
    june = call("get_delivery_performance", **JUNE)
    compare = call("compare_figures", first="delivery_1.delivered", second="delivery_2.delivered")
    text = "Delivered orders went from {delivery_1.delivered} to {delivery_2.delivered}, " \
           "a change of {compare_1.change}."
    result, fake = run(factory, tools(may, june), tools(compare), answer(text))
    assert result.status == "answered"
    assert result.figures["delivery_1.delivered"].value == 1
    assert result.figures["delivery_2.delivered"].value == 2
    assert result.figures["compare_1.change"].value == 1
    assert result.figures["compare_1.change_percent"].value == 100.0


def test_compare_refuses_unknown_keys_and_mixed_kinds(factory):
    june = call("get_delivery_performance", **JUNE)
    unknown = call("compare_figures", first="delivery_1.delivered", second="delivery_9.delivered")
    mixed = call("compare_figures", first="delivery_1.delivered", second="delivery_1.on_time_rate")
    _, fake = run(factory, tools(june), tools(unknown, mixed),
                  answer("", "Nothing to compare.", status="no_data"))
    errors = tool_replies(fake.calls[ROLE][2])[1:]
    assert all("error" in e for e in errors) and len(errors) == 2


def test_a_repeated_lookup_returns_the_same_keys(factory):
    june = call("get_delivery_performance", **JUNE)
    result, fake = run(factory, tools(june), tools(june), answer(DELIVERED))
    first, second = tool_replies(fake.calls[ROLE][2])
    assert first == second and result.status == "answered"
    assert "delivery_2.delivered" not in result.figures


def test_past_six_lookups_the_agent_is_told_none_are_left_and_must_answer(factory):
    june = call("get_delivery_performance", **JUNE)
    may = call("get_delivery_performance", start="2026-05-01", end="2026-05-31")
    result, fake = run(factory, tools(june, may, *[june] * 5), answer(DELIVERED))
    assert result.status == "answered"
    assert len(result.lookups) == subagent.MAX_LOOKUPS
    replies = tool_replies(fake.calls[ROLE][1])
    assert len(replies) == 7  # every call gets a reply
    assert replies[-1] == {"error": "No lookups are left: answer with the figures you have."}
    assert fake.calls[ROLE][1]["tool_choice"] == "none"  # no more lookups can be asked for


def test_the_last_model_call_allowed_cannot_ask_for_lookups(factory):
    june = call("get_delivery_performance", **JUNE)
    result, fake = run(factory, *[tools(june)] * 4, answer(DELIVERED))
    assert result.status == "answered"
    assert [c.get("tool_choice") for c in fake.calls[ROLE]] == [None, None, None, None, "none"]


def test_a_last_call_that_still_asks_for_a_lookup_fails_the_agent(factory):
    june = call("get_delivery_performance", **JUNE)
    result, fake = run(factory, *[tools(june)] * 6)
    assert result.status == "failed" and result.reason == "limit"
    assert len(fake.calls[ROLE]) == subagent.MAX_CALLS


def test_the_time_limit_stops_the_agent(factory):
    clock = [0.0]

    def slow(request):
        clock[0] += subagent.TIME_LIMIT_SECONDS + 1
        return tools(call("get_delivery_performance", **JUNE))

    result, fake = run(factory, slow, answer(DELIVERED), clock=clock)
    assert result.status == "failed" and result.reason == "limit"
    assert len(fake.calls[ROLE]) == 1


def test_a_model_error_is_retried_once_then_fails_the_agent(factory):
    timeout = openai.APITimeoutError(request=_REQUEST)
    result, fake = run(factory, timeout, timeout)
    assert result.status == "failed" and result.reason == "APITimeoutError"
    assert len(fake.calls[ROLE]) == 2


def test_a_retry_that_works_gives_the_answer(factory):
    timeout = openai.APITimeoutError(request=_REQUEST)
    result, _ = run(factory, timeout, answer("", "Not available.", status="no_data"))
    assert result.status == "no_data"


def test_an_authentication_error_is_not_retried(factory):
    error = openai.AuthenticationError("bad key", response=httpx.Response(401, request=_REQUEST),
                                       body=None)
    result, fake = run(factory, error)
    assert result.status == "failed" and len(fake.calls[ROLE]) == 1


def test_each_call_waits_at_most_fifteen_seconds(factory):
    _, fake = run(factory, answer("", "Not available.", status="no_data"))
    assert fake.options[0]["timeout"] <= 15.0 and fake.options[0]["max_retries"] == 0


def test_the_master_deadline_shortens_the_agent(factory):
    clock = [100.0]
    result, fake = run(factory, answer(DELIVERED), clock=clock, deadline=100.0)
    assert result.status == "failed" and fake.calls[ROLE] == []


def test_the_database_is_never_written(factory, tmp_path):
    import sqlite3
    with factory() as conn, pytest.raises(sqlite3.OperationalError):
        conn.execute("DELETE FROM olist_orders")
