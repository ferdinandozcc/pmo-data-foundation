"""Tests for the parts leadership decisions rest on."""
from pmo import metrics as m
from pmo.forecast import forecast
from pmo.generate import build
from pmo.steering import check, facts, template_narrative

P = build()
F = facts(P)


def test_data_is_reproducible():
    assert [i.key for i in build().items] == [i.key for i in P.items]


def test_every_item_links_to_known_team_and_initiative():
    teams = {t.id for t in P.teams}
    inits = {i.id for i in P.initiatives}
    for i in P.items:
        assert i.team_id in teams
        assert i.initiative_id is None or i.initiative_id in inits
        assert i.work_stream in P.target_split


def test_delivered_never_exceeds_planned():
    for r in m.predictability(P)["by_sprint"]:
        assert 0 <= r["delivered"] <= r["planned"]


def test_capacity_split_adds_up():
    for team, v in m.capacity(P).items():
        assert abs(sum(v["split_pct"].values()) - 100) < 0.5, team


def test_forecast_p85_not_before_p50_and_status_matches_probability():
    for x in forecast(P):
        assert x["p85"] >= x["p50"]
        prob = x["on_time_probability_pct"]
        assert x["status"] == ("on track" if prob >= 70 else "at risk" if prob >= 30 else "off track")


def test_template_narrative_is_grounded():
    assert check(template_narrative(F), F)["passed"]


def test_check_catches_invented_number():
    bad = template_narrative(F).replace(f"{F['predictability']['average_pct']}%", "93.4%")
    assert "93.4" in check(bad, F)["ungrounded_numbers"]


def test_check_catches_invented_date():
    x = next(x for x in F["forecast"] if x["status"] == "off track")
    bad = template_narrative(F).replace(x["p85"], "2026-12-24")
    assert "2026-12-24" in check(bad, F)["ungrounded_numbers"]


def test_check_catches_dropped_initiative():
    x = next(x for x in F["forecast"] if x["status"] == "at risk")
    bad = template_narrative(F).replace(x["name"], "an initiative")
    assert x["name"] in check(bad, F)["missing_initiatives"]


def test_forecast_is_internally_consistent():
    from datetime import date

    from pmo.forecast import forecast
    from pmo.generate import build
    for f in forecast(build()):
        target, p50, p85 = (date.fromisoformat(f[k]) for k in ("target", "p50", "p85"))
        prob = f["on_time_probability_pct"]
        if p85 <= target:
            assert prob >= 85, f
        if p50 > target:
            assert prob <= 50, f


def test_capitalisation_sums_to_100():
    from pmo import metrics as m
    from pmo.generate import build as build_sample
    c = m.capitalisation(build_sample())
    assert abs(c["capex_pct"] + c["opex_pct"] - 100) < 0.2


def test_alignment_sums_to_100_and_shows_unlinked():
    from pmo import metrics as m
    from pmo.generate import build as build_sample
    a = m.strategic_alignment(build_sample())
    assert abs(sum(a.values()) - 100) < 0.5
    assert "Not linked to an objective" in a


def test_ai_roadmap_sorted_and_every_use_case_has_threshold_and_control():
    from pmo import plan
    r = plan.ai_roadmap()
    assert [u["score"] for u in r] == sorted((u["score"] for u in r), reverse=True)
    assert all(u["threshold"] and u["control"] and u["baseline"] for u in r)


def test_dashboard_has_three_tabs():
    h = open("docs/index.html").read()
    for t in ('id="portfolio"', 'id="ai"', 'id="plan"'):
        assert t in h


def test_ai_impact_only_confirms_significant_gains():
    from pmo import metrics as m
    from pmo.generate import build as build_sample
    rows = m.ai_impact(build_sample())
    assert rows
    for r in rows:
        if r["verdict"] == "Gain confirmed":
            assert r["p_value"] < 0.05 and r["cycle_p50_after"] < r["cycle_p50_before"]
        else:
            assert r["verdict"] != "Gain confirmed"
    assert any(r["verdict"] == "Gain confirmed" for r in rows)
    assert any(r["verdict"] == "No clear change yet" for r in rows)
    assert all(r["decision"] for r in rows)
    assert all(r["decision"] == "Scale to other teams" for r in rows if r["verdict"] == "Gain confirmed")


# answers: watch
def test_check_packs_rejects_invented_numbers():
    import json

    from pmo.steering import check
    f = json.load(open("packs/2026-11-27-example.facts.json"))   # each pack is checked against its own snapshot
    good = open("packs/2026-11-27-example.md").read()
    assert check(good, f)["passed"]
    assert not check(good + "\nPredictability will reach 97.3% next sprint.", f)["passed"]
