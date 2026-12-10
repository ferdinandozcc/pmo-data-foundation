import json

from pmo import intake


def r(**kw):
    base = {"id": "X", "title": "t", "from": "A", "also_asked_by": [], "touches_core": False, "needs_ai": False,
            "effort_weeks": 4}
    return {**base, **kw}


def test_routes_follow_the_three_questions():
    assert intake.route(r())["route"] == "One-off"
    assert intake.route(r(also_asked_by=["B"]))["route"] == "Reusable capability"
    assert intake.route(r(also_asked_by=["B"], needs_ai=True))["form"] == "agent"
    assert intake.route(r(also_asked_by=["B"], touches_core=True))["route"] == "Product feature"
    assert intake.route(r(touches_core=True))["route"] == "Forum decides"


def test_effort_saved_counts_each_further_insurer():
    assert intake.route(r(also_asked_by=["B", "C"], effort_weeks=8))["weeks_saved"] == 16
    assert intake.route(r(effort_weeks=8))["weeks_saved"] == 0


def test_ai_requests_go_to_the_register():
    t = intake.triage(json.loads(open("data/requests.json").read()))
    assert t["to_ai_register"] == [x["id"] for x in t["rows"] if x["needs_ai"]]


def test_customer_view_shows_the_chosen_option():
    from pmo.decisions import load
    dec = intake.customer_decisions(load())
    assert dec["Vistula Life"]["decision"] == "D1" and dec["Vistula Life"]["weeks_late"] == 0
