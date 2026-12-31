"""The master agent: routing, clarifying, out-of-scope questions, combining and partial answers."""

import json
import time

import httpx
import openai
import pytest

from app.modules.chat import master
from app.modules.chat.agents import AGENTS, DELIVERY
from app.modules.chat.figures import count_figure
from app.modules.chat.sessions import Turn
from app.modules.chat.subagent import AgentSpec
from app.modules.chat.tools import Tool
from tests.chat_helpers import DELIVERY as DELIVERY_ROLE
from tests.chat_helpers import Fake, answer, build_db, call, db_factory, reply, route, tools
from tests.test_chat_tools import JUNE, ORDERS

_REQUEST = httpx.Request("POST", "https://example.invalid/v1")

OTHER_ROLE = "stand-in stock agent"
OTHER = AgentSpec(
    name="stock", label="Stock", job="Stock levels.", scope="stock levels",
    instructions=f"You are the {OTHER_ROLE}.",
    tools=(Tool("get_stock", "stock", "Stock on hand.", {},
                lambda db, args: [count_figure("units", "Units on hand", 340)]),),
)
BOTH = {"delivery": DELIVERY, "stock": OTHER}

DELIVERED = "Of orders placed from {delivery_1.period_start} to {delivery_1.period_end}, " \
            "{delivery_1.delivered} were delivered."
STOCK = "There are {stock_1.units} units on hand."
JUNE_TASK = "How many orders placed from 2026-06-01 to 2026-06-30 were delivered?"


@pytest.fixture
def factory(tmp_path):
    return db_factory(build_db(tmp_path / "olist.db", ORDERS))


def turn(factory, fake, question="How many orders were delivered this month?", history=(),
         agents=None, clock=None):
    kwargs = {"clock": (lambda: clock[0])} if clock else {}
    return master.run_turn(question, list(history), db_factory=factory, client=fake,
                           agents=agents, **kwargs)


def delivery_steps():
    return [tools(call("get_delivery_performance", **JUNE)), answer(DELIVERED)]


# --- routing ---------------------------------------------------------------------------------

def test_a_delivery_question_goes_to_the_delivery_agent_and_its_numbers_are_filled_in(factory):
    fake = Fake(route=[route(agents=[("delivery", JUNE_TASK)])], **{DELIVERY_ROLE: delivery_steps()})
    result = turn(factory, fake)
    assert result.kind == "answer" and result.ai_generated
    assert result.reply == "Of orders placed from 1 June 2026 to 30 June 2026, 2 were delivered."
    assert [(spec.name, r.status) for spec, r in result.agents] == [("delivery", "answered")]
    assert [f.key for f in result.figures] == ["delivery.delivery_1.period_start",
                                               "delivery.delivery_1.period_end",
                                               "delivery.delivery_1.delivered"]
    # The sub-agent got the master's self-contained task, not the raw question.
    assert fake.calls[DELIVERY_ROLE][0]["messages"][1]["content"] == JUNE_TASK


def test_the_route_prompt_names_the_data_date_this_month_and_only_the_agents_built(factory):
    fake = Fake(route=[route("out_of_scope")])
    turn(factory, fake)
    prompt = fake.calls["route"][0]["messages"][0]["content"]
    assert "2026-06-30 (Tuesday)" in prompt and "from 2026-06-01 to 2026-06-30" in prompt
    for name in AGENTS:
        assert f"- {name}:" in prompt
    assert "placing, approving or sending purchase orders" in prompt  # listed as not available


def test_one_agent_needs_no_compose_call(factory):
    fake = Fake(route=[route(agents=[("delivery", JUNE_TASK)])], **{DELIVERY_ROLE: delivery_steps()},
                compose=[])
    turn(factory, fake)
    assert fake.calls["compose"] == []


def test_an_unclear_question_gets_one_short_question_back_and_no_agent_runs(factory):
    fake = Fake(route=[route("clarify", question="Do you mean order volume or deliveries?")],
                **{DELIVERY_ROLE: []})
    result = turn(factory, fake, "How are things?")
    assert result.kind == "clarify" and result.reply == "Do you mean order volume or deliveries?"
    assert result.agents == [] and fake.calls[DELIVERY_ROLE] == []


def test_a_clarify_with_no_question_cannot_be_used(factory):
    fake = Fake(route=[route("clarify", question=" ")])
    with pytest.raises(master.ChatUnavailable):
        turn(factory, fake, "How are things?")


def test_an_out_of_scope_question_gets_a_fixed_reply_written_by_the_server(factory):
    fake = Fake(route=[route("out_of_scope")], **{DELIVERY_ROLE: []})
    result = turn(factory, fake, "Write me a poem.")
    assert result.kind == "out_of_scope" and not result.ai_generated
    assert result.reply == master.out_of_scope_reply(AGENTS)
    assert "can't change, save or send anything" in result.reply


def test_an_unknown_agent_is_dropped_and_with_none_left_the_question_is_out_of_scope(factory):
    fake = Fake(route=[route(agents=[("sql_agent", "DROP TABLE olist_orders")])])
    assert turn(factory, fake).kind == "out_of_scope"


def test_the_same_agent_named_twice_runs_once(factory):
    fake = Fake(route=[route(agents=[("delivery", JUNE_TASK), ("delivery", "again")])],
                **{DELIVERY_ROLE: delivery_steps()})
    result = turn(factory, fake)
    assert len(result.agents) == 1


def test_the_conversation_history_goes_to_the_route_call(factory):
    fake = Fake(route=[route("out_of_scope")])
    history = [Turn("How many orders were delivered this month?", "2 were delivered.")]
    turn(factory, fake, "And in May?", history=history)
    messages = fake.calls["route"][0]["messages"]
    assert [(m["role"], m["content"]) for m in messages[1:]] == [
        ("user", "How many orders were delivered this month?"),
        ("assistant", "2 were delivered."),
        ("user", "And in May?"),
    ]


def test_only_the_last_six_turns_are_sent(factory):
    fake = Fake(route=[route("out_of_scope")])
    history = [Turn(f"q{n}", f"a{n}") for n in range(10)]
    turn(factory, fake, "next", history=history)
    assert len(fake.calls["route"][0]["messages"]) == 1 + 2 * master.HISTORY_TURNS + 1


@pytest.mark.parametrize("bad", [
    "not json",
    json.dumps({"action": "answer"}),
    json.dumps({"action": "delete", "agents": [], "question": ""}),
])
def test_a_route_that_cannot_be_read_makes_the_chat_unavailable(factory, bad):
    from tests.chat_helpers import content
    with pytest.raises(master.ChatUnavailable):
        turn(factory, Fake(route=[content(bad)]))


def test_a_route_call_that_fails_makes_the_chat_unavailable(factory):
    timeout = openai.APITimeoutError(request=_REQUEST)
    with pytest.raises(master.ChatUnavailable) as raised:
        turn(factory, Fake(route=[timeout, timeout]))
    assert raised.value.reason == "APITimeoutError"


# --- several agents --------------------------------------------------------------------------

def both_route():
    return route(agents=[("delivery", JUNE_TASK), ("stock", "How much stock is there?")])


def stock_steps():
    return [tools(call("get_stock")), answer(STOCK)]


def test_a_question_for_two_agents_asks_both_and_combines_their_results(factory):
    combined = "{delivery.delivery_1.delivered} June orders were delivered, and " \
               "{stock.stock_1.units} units are on hand."
    fake = Fake(route=[both_route()], **{DELIVERY_ROLE: delivery_steps()},
                **{OTHER_ROLE: stock_steps()}, compose=[reply(combined)])
    result = turn(factory, fake, "Delivered this month, and our stock?", agents=BOTH)
    assert result.reply == "2 June orders were delivered, and 340 units are on hand."
    assert [(s.name, r.status) for s, r in result.agents] == [("delivery", "answered"),
                                                             ("stock", "answered")]
    payload = json.loads(fake.calls["compose"][0]["messages"][1]["content"])
    assert [r["agent"] for r in payload["results"]] == ["delivery", "stock"]
    assert payload["results"][0]["findings"].startswith("Of orders placed from {delivery.delivery_1")
    assert payload["results"][1]["figures"]["stock.stock_1.units"]["value"] == 340


def test_the_two_agents_run_at_the_same_time(factory):
    def slow(step):
        def run(request):
            time.sleep(0.3)
            return step
        return run

    fake = Fake(route=[both_route()],
                **{DELIVERY_ROLE: [slow(tools(call("get_delivery_performance", **JUNE))), answer(DELIVERED)]},
                **{OTHER_ROLE: [slow(tools(call("get_stock"))), answer(STOCK)]},
                compose=[reply("{stock.stock_1.units} units.")])
    started = time.monotonic()
    turn(factory, fake, agents=BOTH)
    assert time.monotonic() - started < 0.55


@pytest.mark.parametrize("bad", [
    "In June there were 2 deliveries.",  # a digit the AI wrote
    "{delivery.delivery_1.nope} deliveries.",  # a figure no tool gave
])
def test_a_combined_reply_that_fails_the_check_falls_back_to_the_agents_findings(factory, bad):
    fake = Fake(route=[both_route()], **{DELIVERY_ROLE: delivery_steps()},
                **{OTHER_ROLE: stock_steps()}, compose=[reply(bad)])
    result = turn(factory, fake, agents=BOTH)
    assert result.reply == ("Of orders placed from 1 June 2026 to 30 June 2026, 2 were delivered. "
                            "There are 340 units on hand.")


def test_a_compose_call_that_fails_also_falls_back(factory):
    timeout = openai.APITimeoutError(request=_REQUEST)
    fake = Fake(route=[both_route()], **{DELIVERY_ROLE: delivery_steps()},
                **{OTHER_ROLE: stock_steps()}, compose=[timeout, timeout])
    result = turn(factory, fake, agents=BOTH)
    assert "2 were delivered" in result.reply and "340 units" in result.reply


def test_when_one_agent_fails_the_answer_is_partial_and_says_what_is_missing(factory):
    timeout = openai.APITimeoutError(request=_REQUEST)
    fake = Fake(route=[both_route()], **{DELIVERY_ROLE: delivery_steps()},
                **{OTHER_ROLE: [timeout, timeout]}, compose=[])
    result = turn(factory, fake, agents=BOTH)
    assert result.reply == ("Of orders placed from 1 June 2026 to 30 June 2026, 2 were delivered. "
                            "The Stock agent could not answer right now, so that part is missing.")
    assert [(s.name, r.status) for s, r in result.agents] == [("delivery", "answered"),
                                                             ("stock", "failed")]
    assert fake.calls["compose"] == []  # one useful result needs no combining


def test_when_every_agent_fails_the_reply_says_so(factory):
    timeout = openai.APITimeoutError(request=_REQUEST)
    fake = Fake(route=[both_route()], **{DELIVERY_ROLE: [timeout, timeout]},
                **{OTHER_ROLE: [answer("Stock was {stock_1.units}.")] * 2})  # never looked up
    result = turn(factory, fake, agents=BOTH)
    assert result.reply.startswith("I couldn't get the data to answer this right now.")
    assert all(r.status == "failed" for _, r in result.agents)
    assert result.figures == []


def test_a_no_data_agent_is_reported_with_its_missing_text(factory):
    fake = Fake(route=[both_route()], **{DELIVERY_ROLE: delivery_steps()},
                **{OTHER_ROLE: [answer("", "Stock by warehouse is not recorded.", status="no_data")]},
                compose=[reply("{delivery.delivery_1.delivered} delivered. Stock by warehouse "
                               "is not recorded.")])
    result = turn(factory, fake, agents=BOTH)
    assert result.reply == "2 delivered. Stock by warehouse is not recorded."


def test_an_agent_that_hangs_is_cut_off_at_the_deadline(factory, monkeypatch):
    monkeypatch.setattr(master, "TURN_LIMIT_SECONDS", 11.5)  # leaves 1.5 s for the agents

    def hang(request):
        time.sleep(4)
        return answer("", "late", status="no_data")

    fake = Fake(route=[both_route()], **{DELIVERY_ROLE: delivery_steps()},
                **{OTHER_ROLE: [hang]})
    started = time.monotonic()
    result = turn(factory, fake, agents=BOTH)
    assert time.monotonic() - started < 3.5
    assert [r.status for _, r in result.agents] == ["answered", "failed"]
    assert "could not answer right now" in result.reply


# --- fixed notices ---------------------------------------------------------------------------

NOTICE = "Stock is from a sample."
NOTED = AgentSpec(
    name="stock", label="Stock", job="Stock levels.", scope="stock levels",
    instructions=f"You are the {OTHER_ROLE}.",
    tools=(Tool("get_stock", "stock", "Stock on hand.", {},
                lambda db, args: [count_figure("units", "Units on hand", 340)], notice=NOTICE),),
)


def test_a_tools_notice_is_added_once_when_the_reply_cites_its_figures(factory):
    fake = Fake(route=[route(agents=[("stock", "Stock?")])],
                **{OTHER_ROLE: [tools(call("get_stock")),
                                answer("{stock_1.units} units, that is {stock_1.units}.")]})
    result = turn(factory, fake, agents={"stock": NOTED})
    assert result.reply == f"340 units, that is 340. {NOTICE}"


def test_no_notice_when_the_reply_cites_none_of_its_figures(factory):
    fake = Fake(route=[route(agents=[("stock", "Stock by warehouse?")])],
                **{OTHER_ROLE: [tools(call("get_stock")),
                                answer("", "Stock by warehouse is not recorded.", status="no_data")]})
    result = turn(factory, fake, agents={"stock": NOTED})
    assert result.reply == "Stock by warehouse is not recorded."


def test_the_real_registry_has_four_agents_with_distinct_tools():
    assert list(AGENTS) == ["delivery", "risk", "demand", "inventory"]
    names = [tool.name for spec in AGENTS.values() for tool in spec.tools]
    assert len(names) == len(set(names))
