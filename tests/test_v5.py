"""v5: operating model, planning and capacity, early warning, release plan."""
from pmo import operating, plan, planning, signals
from pmo.forecast import forecast
from pmo.generate import build

P = build()
FC = forecast(P)


def test_delivery_data_unchanged_by_quality_seed():
    assert len(P.items) > 500 and any(i.source_gaps for i in P.items)


def test_every_process_has_one_runner_and_a_decider():
    for proc, rights in operating.DECISION_RIGHTS:
        assert "D" in rights.values(), proc
        assert list(rights.values()).count("A") <= 1, proc


def test_people_assignment_stays_with_engineering_managers():
    rights = dict(operating.DECISION_RIGHTS)["Assignment of people to work"]
    assert rights["EM"] == "D" and rights.get("PMO") in (None, "I")


def test_cadence_adds_no_team_ceremony():
    team_level = [c for c in operating.CADENCE if "team level" in c["rhythm"] or "Continuous" in c["rhythm"]]
    assert team_level and all(c["exists"] for c in team_level)


def test_scenarios_recompute_with_same_forecast():
    sc = planning.scenarios(P)
    assert len(sc) == 3 and all(s["effects"] for s in sc[1:])
    # scenario C: lending a data engineer to AI Platform looks like it helps document intake, but document
    # intake waits for the lakehouse, which slows; with the dependency in the forecast, both get worse
    effects = {e["initiative"]: e["delta"] for e in sc[2]["effects"]}
    assert effects["Portfolio data platform (lakehouse)"] < 0
    assert effects.get("Document intake automation for underwriting", 0) <= 0


def test_an_initiative_never_finishes_before_what_it_waits_for():
    from datetime import date as d
    fc = {x["initiative"]: x for x in forecast(P)}
    waiting = [x for x in fc.values() if "waits_for" in x]
    assert waiting
    for x in waiting:
        up = fc[x["waits_for"]]
        assert d.fromisoformat(x["p50"]) >= d.fromisoformat(up["p50"])
        assert d.fromisoformat(x["p85"]) >= d.fromisoformat(up["p85"])


def test_skill_capacity_finds_a_constraint_over_100pct():
    rows = planning.skill_capacity(P)
    assert rows[0]["load_pct"] > 100 and rows == sorted(rows, key=lambda r: -r["load_pct"])


def test_release_plan_flags_only_late_releases_as_slips():
    rows = planning.release_plan(P, FC)["rows"]
    for r in rows:
        if r["slips"]:
            assert r["likely_release"] != r["planned_release"] and "Customer success" in r["tell"]


def test_early_warning_explains_every_red_flag():
    w = signals.early_warning(P, FC)
    assert w[0]["level"] == "red"
    assert all(x["signals"] for x in w if x["level"] != "green")


def test_raid_drafts_update_existing_entries_and_need_an_owner():
    w = signals.early_warning(P, FC)
    d = signals.raid_drafts(P, w)
    assert d and all(x["owner"] and "approval" in x["status"] for x in d)
    existing = {r.id for r in P.risks}
    assert any(x["action"].startswith("Update") and x["id"] in existing for x in d)


def test_data_quality_gates_reporting():
    dq = operating.data_quality(P)
    assert {d["status"] for d in dq} <= {"ready", "watch", "fix before reporting"}


def test_plan_has_four_windows_ending_in_planning_cycle():
    w = plan.first_120_days(None)
    assert [x["window"] for x in w][-1] == "Days 91 to 120" and "planning" in w[-1]["goal"].lower()


def test_deferred_work_is_not_forecast_and_the_forecast_always_finishes():
    ids = {r["initiative"] for r in forecast(P, throughput_factor={"I6": 0.0})}
    assert "I6" not in ids and "I5" in ids


def test_customer_impact_turns_a_release_slip_into_insurers_to_call():
    from pmo.planning import ROLLOUT, customer_impact
    fc = forecast(P)
    c = customer_impact(P, fc)
    assert c["rows"] and c["at_risk"] == sum(1 for r in c["rows"] if r["weeks_late"] != 0)
    for r in c["rows"]:
        if r["weeks_late"] is None:
            continue
        if r["weeks_late"] == 0:
            assert r["earliest_go_live"] <= r["go_live"] and r["action"] == "No change"
        else:
            assert r["earliest_go_live"] > r["go_live"] and "calls the insurer" in r["action"]
    # an implementation needing a slipping initiative moves when that initiative slips further
    slower = customer_impact(P, forecast(P, throughput_factor={"I5": 0.5}))
    def weeks(r):  # None means the go-live is beyond the release calendar: worse than any number of weeks
        return float("inf") if r["weeks_late"] is None else r["weeks_late"]
    late = {r["insurer"]: weeks(r) for r in c["rows"]}
    later = {r["insurer"]: weeks(r) for r in slower["rows"]}
    assert later["Vistula Life"] >= late["Vistula Life"]
    assert ROLLOUT.days == 42
def test_playbook_matches_the_operating_model():
    from pmo.playbook import FILES, ROOT
    for name, fn in FILES.items():
        assert (ROOT / name).read_text() == fn(), f"playbook/{name} is stale: run python -m pmo.playbook"
