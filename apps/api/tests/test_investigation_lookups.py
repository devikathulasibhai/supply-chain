"""DR-07 T2–T3: the order's facts and the four lookups (spec tasks/work/OV-04/DR-07/spec.md §6.5, §7 step 2).

No test here calls OpenAI: the lookups never do.
"""

import sqlite3

import pytest

from app.modules.investigations import service as lookups
from app.modules.risks import service
from tests.test_review_evidence import build, past, review  # noqa: F401
from tests.test_risk_orders import (  # noqa: F401
    fresh_cache,
    item,
    make_db,
    open_db,
    order,
    past_route_deliveries,
    rk2_order,
)

D = service.DATA_DATE  # 2026-06-30


def carrier_order(order_id="t2", carrier="2026-06-10 10:00:00", seller="s1"):
    """Handed over on 10 June, still in transit on D: stuck when the route is quick (RK3)."""
    return (
        order(order_id, purchased="2026-06-05 10:00:00", carrier=carrier),
        [item(order_id, seller=seller)],
    )


def quick_route(n=30):
    """`n` deliveries on SP → BA, 4 days in transit each, on time."""
    return past_route_deliveries("r", n, delivered="2026-06-05 10:00:00")


def figures(found):
    return {f.key: (f.value, f.display) for f in found}


# --- T2: risks.service.order_facts --------------------------------------------------------


def test_order_facts_agree_with_the_listed_order(make_db, open_db):
    db = open_db(make_db([rk2_order("t1"), carrier_order(), *quick_route()]))
    listed = {s.order.order_id: s.order for s in service.score_orders(db).at_risk}
    for order_id in ("t1", "t2"):
        facts, history = service.order_facts(db, order_id)
        assert facts.order_id == order_id
        assert service.days_left(facts, history) == listed[order_id].days_left
        assert facts.main_seller.seller_id == listed[order_id].seller.seller_id
        assert service.evaluate_rules(facts, history) == listed[order_id].rules


def test_order_facts_and_the_scoring_share_one_load(make_db, open_db, monkeypatch):
    db = open_db(make_db([rk2_order("t1"), *quick_route()]))
    calls = []
    real = service.load_facts
    monkeypatch.setattr(service, "load_facts", lambda *a: calls.append(1) or real(*a))
    first = service.order_facts(db, "t1")
    scoring = service.score_orders(db)
    again = service.order_facts(db, "t1")
    assert len(calls) == 1
    assert again[0] is first[0] and again[1] is first[1]
    assert [s.order.order_id for s in scoring.at_risk] == ["t1"]


def test_the_scoring_is_the_same_whether_order_facts_ran_first(make_db, open_db):
    db = open_db(make_db([rk2_order("t1"), carrier_order(), *quick_route()]))
    before = service.score_orders(db)
    service.clear_cache()
    service.order_facts(db, "t2")
    after = service.score_orders(db)
    assert after == before


def test_order_facts_is_none_for_an_unknown_or_ineligible_order(make_db, open_db):
    delivered = (order("done", status="delivered", carrier="2026-06-29 10:00:00",
                       delivered="2026-06-30 10:00:00"), [item("done")])
    db = open_db(make_db([rk2_order("t1"), delivered]))
    assert service.order_facts(db, "nope")[0] is None
    assert service.order_facts(db, "done")[0] is None


def test_order_facts_follow_a_replaced_database_file(make_db, open_db):
    path = make_db([rk2_order("t1")])
    db = open_db(path)
    assert service.order_facts(db, "t1")[0] is not None
    db.close()
    path = make_db([rk2_order("t9")])
    db = open_db(path)
    assert service.order_facts(db, "t1")[0] is None
    assert service.order_facts(db, "t9")[0] is not None


def test_order_facts_raise_risk_data_unavailable_without_a_table(make_db, open_db):
    db = open_db(make_db([rk2_order("t1")], skip=("olist_sellers",)))
    with pytest.raises(service.RiskDataUnavailable):
        service.order_facts(db, "t1")


# --- T3: load_subject ------------------------------------------------------------------------


def test_load_subject_finds_at_risk_orders_only(make_db, open_db):
    calm = (order("calm", promised="2026-08-30 00:00:00"), [item("calm", limit="2026-07-10 00:00:00")])
    db = open_db(make_db([rk2_order("t1"), calm]))
    subject = lookups.load_subject(db, "t1")
    assert subject.order.level == "High" and subject.matched == frozenset({"RK2"})
    assert subject.facts.order_id == "t1"
    assert lookups.load_subject(db, "calm") is None
    assert lookups.load_subject(db, "unknown") is None


# --- T3: the four lookups ----------------------------------------------------------------------


def test_get_order_risk_for_an_order_with_the_seller(make_db, open_db):
    db = open_db(make_db([rk2_order("t1")]))
    found = lookups.get_order_risk(db, lookups.load_subject(db, "t1"))
    assert [f.key for f in found] == [
        "order.level", "order.score", "order.stage", "order.matched_rules", "order.purchase_date",
        "order.promised_date", "order.days_left", "order.days_since_purchase", "order.approval_days",
        "order.days_in_transit", "order.days_past_handover_deadline", "order.customer_state",
        "order.seller_state",
    ]
    assert figures(found) == {
        "order.level": ("High", "High"),
        "order.score": (3, "3"),
        "order.stage": ("with_seller", "With seller"),
        "order.matched_rules": (
            [{"code": "RK2", "name": "Handover deadline missed", "severity": "High"}],
            "Handover deadline missed (High)",
        ),
        "order.purchase_date": ("2026-06-28", "2026-06-28"),
        "order.promised_date": ("2026-07-20", "2026-07-20"),
        "order.days_left": (20, "20"),
        "order.days_since_purchase": (2, "2"),
        "order.approval_days": (0, "0"),
        "order.days_in_transit": (None, "Not available"),
        "order.days_past_handover_deadline": (1, "1"),
        "order.customer_state": ("BA", "BA"),
        "order.seller_state": ("SP", "SP"),
    }


def test_get_order_risk_for_an_order_with_the_carrier(make_db, open_db):
    db = open_db(make_db([carrier_order(), *quick_route()]))
    subject = lookups.load_subject(db, "t2")
    found = figures(lookups.get_order_risk(db, subject))
    assert found["order.stage"] == ("with_carrier", "With carrier")
    assert found["order.days_in_transit"] == (20, "20")
    assert found["order.days_past_handover_deadline"] == (None, "Not available")
    assert [r["code"] for r in found["order.matched_rules"][0]] == sorted(subject.matched)
    assert "RK3" in subject.matched


def test_awaiting_approval_and_pending_approval_days(make_db, open_db):
    pending = (order("t3", purchased="2026-06-25 10:00:00", approved=None),
               [item("t3", limit="2026-06-28 00:00:00")])
    db = open_db(make_db([pending]))
    found = figures(lookups.get_order_risk(db, lookups.load_subject(db, "t3")))
    assert found["order.stage"] == ("awaiting_approval", "Awaiting approval")
    assert found["order.approval_days"] == (5, "5")  # pending so far: 25 → 30 June


def test_dates_recorded_after_d_do_not_count(make_db, open_db):
    later = (order("t4", purchased="2026-06-20 10:00:00", approved="2026-07-02 10:00:00",
                   carrier="2026-07-03 10:00:00"), [item("t4", limit="2026-06-25 00:00:00")])
    db = open_db(make_db([later]))
    found = figures(lookups.get_order_risk(db, lookups.load_subject(db, "t4")))
    assert found["order.stage"] == ("awaiting_approval", "Awaiting approval")
    assert found["order.days_in_transit"] == (None, "Not available")
    assert found["order.days_past_handover_deadline"] == (5, "5")


def test_get_route_stats_equal_the_route_as_of_d(make_db, open_db):
    late = past_route_deliveries("l", 10, delivered="2026-06-12 10:00:00")  # 11 days, late
    db = open_db(make_db([carrier_order(), *quick_route(30), *late]))
    found = figures(lookups.get_route_stats(db, lookups.load_subject(db, "t2")))
    # 30 × 4 days + 10 × 11 days over 40 deliveries = 5.75 → 5.8; 10 of 40 late.
    assert found == {
        "route.past_deliveries": (40, "40"),
        "route.average_transit_days": (5.8, "5.8"),
        "route.late_share": (0.25, "25%"),
        "route.overall_late_share": (0.25, "25%"),
    }


def test_ac93_a_route_under_thirty_deliveries_is_not_available(make_db, open_db):
    db = open_db(make_db([rk2_order("t1"), *quick_route(29)]))
    found = figures(lookups.get_route_stats(db, lookups.load_subject(db, "t1")))
    assert found["route.past_deliveries"] == (29, "29")
    assert found["route.average_transit_days"] == (None, "Not available")
    assert found["route.late_share"] == (None, "Not available")
    assert found["route.overall_late_share"] == (0.0, "0%")


def test_get_seller_history_counts_handovers_as_rk6(make_db, open_db):
    on_time = [
        (order(f"h{k}", purchased="2026-05-01 10:00:00", status="delivered", carrier="2026-05-02 10:00:00",
               delivered="2026-05-06 10:00:00", promised="2026-05-20 00:00:00"),
         [item(f"h{k}", limit="2026-05-03 00:00:00")])
        for k in range(15)
    ]
    late = [
        (order(f"g{k}", purchased="2026-05-01 10:00:00", status="delivered", carrier="2026-05-05 10:00:00",
               delivered="2026-05-08 10:00:00", promised="2026-05-20 00:00:00"),
         [item(f"g{k}", limit="2026-05-03 00:00:00")])
        for k in range(5)
    ]
    db = open_db(make_db([rk2_order("t1"), *on_time, *late]))
    found = figures(lookups.get_seller_history(db, lookups.load_subject(db, "t1")))
    assert found == {
        "seller.recent_orders": (20, "20"),
        "seller.late_handovers": (5, "5"),
        "seller.late_handover_share": (0.25, "25%"),
    }


def test_ac93_a_seller_under_twenty_orders_has_no_share(make_db, open_db):
    db = open_db(make_db([rk2_order("t1")]))
    found = figures(lookups.get_seller_history(db, lookups.load_subject(db, "t1")))
    assert found == {
        "seller.recent_orders": (0, "0"),
        "seller.late_handovers": (0, "0"),
        "seller.late_handover_share": (None, "Not available"),
    }


def test_get_review_scores_counts_each_past_review_once(build, open_db):
    pairs = [rk2_order("t1"), past("p1"), past("p2"), past("p3"), past("p4"), past("x1", seller="s2")]
    reviews = [
        review("r1", "p1", score=5),
        review("r2", "p2", score=2),
        review("r2", "p3", score=2, answered="2026-04-02 10:00:00"),  # shared review: one review
        review("r3", "p3", score=1, answered="2026-07-02 10:00:00"),  # answered after D
        review("r4", "p4", score=1),  # also a review of t1 itself: never counted
        review("r4", "t1", score=1),
        review("r5", "x1", score=1),  # another seller
        review("r6", "p4", score=None),  # no score
    ]
    db = open_db(build(pairs, reviews))
    found = lookups.get_review_scores(db, lookups.load_subject(db, "t1"))
    assert [(f.key, f.label, f.value, f.display) for f in found] == [
        ("reviews.past_reviews", "Past reviews of this seller", 2, "2"),
        ("reviews.average_score", "Average review score of this seller", 3.5, "3.5"),
    ]


def test_ac94_a_seller_with_no_past_reviews_reads_no_past_reviews(build, open_db):
    db = open_db(build([rk2_order("t1"), past("x1", seller="s2")], [review("r5", "x1", score=4)]))
    found = figures(lookups.get_review_scores(db, lookups.load_subject(db, "t1")))
    assert found == {
        "reviews.past_reviews": (0, "No past reviews"),
        "reviews.average_score": (None, "Not available"),
    }


def test_the_review_query_binds_its_values(build, open_db):
    """A seller ID with SQL in it is only a value (constitution.md §3.2.4)."""
    odd = "s1' OR '1'='1"
    sellers = [("s1", "SP"), (odd, "SP")]
    pairs = [
        (order("t1"), [item("t1", seller=odd, limit="2026-06-29 00:00:00")]),
        past("p1"),
    ]
    path = build(pairs, [review("r1", "p1", score=5)])
    conn = sqlite3.connect(path)
    conn.execute("DELETE FROM olist_sellers")
    conn.executemany("INSERT INTO olist_sellers (seller_id, seller_state) VALUES (?, ?)", sellers)
    conn.commit()
    conn.close()
    db = open_db(path)
    found = figures(lookups.get_review_scores(db, lookups.load_subject(db, "t1")))
    assert found["reviews.past_reviews"] == (0, "No past reviews")


def test_without_the_reviews_table_the_review_lookup_is_unavailable(make_db, open_db):
    db = open_db(make_db([rk2_order("t1")]))
    subject = lookups.load_subject(db, "t1")
    with pytest.raises(service.RiskDataUnavailable):
        lookups.get_review_scores(db, subject)


def test_every_lookup_is_registered_and_none_writes(make_db, open_db, tmp_path):
    path = make_db([rk2_order("t1"), *quick_route()])
    before = path.read_bytes()
    db = open_db(path)
    subject = lookups.load_subject(db, "t1")
    assert list(lookups.LOOKUPS) == ["get_order_risk", "get_seller_history", "get_route_stats",
                                     "get_review_scores"]
    for name, lookup in lookups.LOOKUPS.items():
        if name != "get_review_scores":
            assert all(isinstance(f, lookups.Figure) for f in lookup(db, subject))
    db.close()
    assert path.read_bytes() == before


# --- T13 review fix: rounding agrees with the exact counts (plan §18.1 #1) ---------------------


def test_shares_and_averages_round_the_exact_ratio_half_up():
    assert lookups._share(0.175) == "18%"  # 7 of 40; the float is just below 17.5%
    assert lookups._share(7 / 40) == "18%"
    assert lookups._share(0.125) == "13%"
    assert lookups._one_decimal(0.35) == 0.4  # 7 of 20 days; the float is just below 0.35


def test_a_seller_with_seventeen_late_of_forty_reads_as_the_reason_does(make_db, open_db):
    def handed(prefix, n, carrier):
        return [
            (order(f"{prefix}{k}", purchased="2026-05-01 10:00:00", status="delivered", carrier=carrier,
                   delivered="2026-05-08 10:00:00", promised="2026-05-20 00:00:00"),
             [item(f"{prefix}{k}", limit="2026-05-03 00:00:00")])
            for k in range(n)
        ]
    db = open_db(make_db([rk2_order("t1"), *handed("h", 23, "2026-05-02 10:00:00"),
                          *handed("g", 17, "2026-05-05 10:00:00")]))
    subject = lookups.load_subject(db, "t1")
    found = figures(lookups.get_seller_history(db, subject))
    assert found["seller.late_handover_share"] == (0.425, "43%")  # the float 0.425 is just below
    assert any("43%" in reason.text for reason in subject.order.reasons)  # RK6's reason (DR-04)


def test_a_route_late_share_of_seven_in_forty_reads_eighteen_percent(make_db, open_db):
    late = past_route_deliveries("l", 7, delivered="2026-06-12 10:00:00")
    db = open_db(make_db([carrier_order(), *quick_route(33), *late]))
    found = figures(lookups.get_route_stats(db, lookups.load_subject(db, "t2")))
    assert found["route.late_share"][1] == "18%"
    assert found["route.overall_late_share"][1] == "18%"


# --- T21 (v0.15): complaint candidates and the complaints.found figure (spec §6.4, §7 step 3a) ----


def test_complaint_candidates_are_the_sellers_past_low_score_screened_reviews(build, open_db):
    pairs = [rk2_order("t1"), past("p1"), past("p2"), past("p3"), past("p4"), past("x1", seller="s2")]
    reviews = [
        review("r1", "p1", text="Atraso na entrega, chegou depois do prazo", score=1),
        review("r2", "p2", text="Produto veio errado", score=3),
        review("r3", "p3", text="Ótimo, chegou antes", score=4),  # scored 4: not a candidate
        review("r4", "p3", text="Excelente", score=5),  # scored 5
        review("r5", "p4", text="Nunca chegou", score=2, answered="2026-07-02 10:00:00"),  # after D
        review("r6", "p4", text="Demorou muito", score=1),  # also a review of t1 itself
        review("r6", "t1", text="Demorou muito", score=1),
        review("r7", "x1", text="Não recebi o pedido", score=1),  # another seller
        review("r8", "p1", text="Falei com Maria Silva e nada", score=1),  # may name a person
        review("r9", "p2", text="   ", score=1),  # blank
    ]
    db = open_db(build(pairs, reviews))
    found = lookups.complaint_candidates(db, lookups.load_subject(db, "t1"))
    assert [(c.review_id, c.score, c.comment) for c in found] == [
        ("r1", 1, "Atraso na entrega, chegou depois do prazo"),
        ("r2", 3, "Produto veio errado"),
    ]
    assert all(c.answered_on <= D for c in found)


def test_complaint_candidates_use_the_screened_comment(build, open_db):
    pairs = [rk2_order("t1"), past("p1")]
    reviews = [review("r1", "p1", text="Não chegou, liguei para 11 98765-4321", score=1)]
    db = open_db(build(pairs, reviews))
    (found,) = lookups.complaint_candidates(db, lookups.load_subject(db, "t1"))
    assert "98765" not in found.comment and "[removed]" in found.comment


def test_complaint_candidates_query_binds_the_seller_id(build, open_db):
    """A seller ID with SQL in it is only a value (constitution.md §3.2.4)."""
    odd = "s1' OR '1'='1"
    pairs = [
        (order("t1"), [item("t1", seller=odd, limit="2026-06-29 00:00:00")]),
        past("p1"),
        past("p2", seller=odd),
    ]
    path = build(pairs, [review("r1", "p1", text="Atrasou", score=1),
                         review("r2", "p2", text="Atrasou", score=1)])
    conn = sqlite3.connect(path)
    conn.execute("DELETE FROM olist_sellers")
    conn.executemany("INSERT INTO olist_sellers (seller_id, seller_state) VALUES (?, ?)",
                     [("s1", "SP"), (odd, "SP")])
    conn.commit()
    conn.close()
    db = open_db(path)
    found = lookups.complaint_candidates(db, lookups.load_subject(db, "t1"))
    assert [c.review_id for c in found] == ["r2"]


@pytest.mark.parametrize("found, candidates, display", [
    (None, 0, "Not available"),
    (None, 4, "Not available"),
    (0, 0, "No past reviews"),
    (0, 3, "0"),
    (2, 3, "2"),
    (5, 9, "5"),
])
def test_complaints_figure_reads_as_the_spec_says(found, candidates, display):
    figure = lookups.complaints_figure(found, candidates=candidates)
    assert (figure.key, figure.label, figure.value, figure.display) == (
        "complaints.found", "Past reviews about delivery problems", found, display)


def test_the_four_lookups_are_unchanged_by_the_complaint_lookup():
    assert list(lookups.LOOKUPS) == ["get_order_risk", "get_seller_history", "get_route_stats",
                                     "get_review_scores"]
    assert lookups.COMPLAINT_LOOKUP == "get_delivery_complaints"


def test_complaint_candidates_with_no_main_seller_are_not_available(build, open_db):
    import dataclasses

    db = open_db(build([rk2_order("t1"), past("p1")], [review("r1", "p1", text="Atrasou", score=1)]))
    subject = lookups.load_subject(db, "t1")
    no_seller = dataclasses.replace(subject, facts=dataclasses.replace(subject.facts, main_seller=None))
    assert lookups.complaint_candidates(db, no_seller) is None
