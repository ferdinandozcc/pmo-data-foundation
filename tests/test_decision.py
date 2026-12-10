from pmo.decision import decision_memo, render
from pmo.forecast import forecast
from pmo.generate import build
from pmo.metrics import raid
from pmo.steering import check


def test_memo_has_three_options_each_rerun_through_the_forecast():
    memo = decision_memo(build(), "I5")
    names = [o["name"] for o in memo["options"]]
    assert len(names) == 3 and names[0] == "Re-date to the P85"
    assert memo["baseline"]["on_time_pct"] == 0
    cut = next(o for o in memo["options"] if "items_cut" in o)
    assert cut["on_time_pct"] >= 85 and 0 < cut["items_cut"] < memo["baseline"]["remaining_items"]
    for o in memo["options"]:
        assert o["cost"] and o["p85"] and o["customers"]


def test_recommendation_keeps_customers_and_their_scope_before_the_odds():
    memo = decision_memo(build(), "I5")
    rec = next(o for o in memo["options"] if o["name"] == memo["recommended"])
    assert all(c["weeks_late"] == 0 for c in rec["customers"])
    assert "items_cut" not in rec
    redate = memo["options"][0]
    assert any(c["weeks_late"] for c in redate["customers"]), "re-dating alone leaves customers late"


def test_memo_text_passes_the_grounding_check():
    memo = decision_memo(build(), "I5")
    assert check(render(memo), memo, full_pack=False)["passed"]


def test_defer_option_matches_scenario_b_in_the_planning_tab():
    from pmo.planning import scenarios
    p = build()
    b = next(s for s in scenarios(p) if s["name"].startswith("B."))
    after = next(e["after"] for e in b["effects"] if e["initiative"] == "Billing performance and scale")
    memo = decision_memo(p, "I5")
    assert next(o for o in memo["options"] if "deferred" in o)["on_time_pct"] == after


def test_premortem_top_three_are_in_the_raid_log_with_owner_plan_and_date():
    p = build()
    billing = [r for r in raid(p) if r["initiative"] == "I5"]
    top3 = [r for r in billing if r["id"] in ("R8", "R9", "R3")]
    assert [r["id"] for r in top3] == ["R8", "R9", "R3"]
    assert all(r["owner"] and r["plan"] and r["due"] for r in top3)
    assert forecast(p)  # the new entries don't break the forecast


def test_unknown_initiative_is_an_error():
    import pytest
    with pytest.raises(ValueError):
        decision_memo(build(), "I99")
