import json

from pmo import ai_ledger

REG = json.loads(open("data/ai_register.json").read())
RUNS = json.loads(open("data/ai_runs.json").read())
IMPACT = [
    {"use_case": "AI-generated regression tests", "verdict": "Gain confirmed", "cycle_change_pct": -33.3, "p_value": 0.005, "sprints_after": 4},
    {"use_case": "AI-assisted product configuration", "verdict": "Keep measuring", "cycle_change_pct": -14.3, "p_value": 0.555, "sprints_after": 3},
    {"use_case": "AI-drafted data migration scripts", "verdict": "Review with the team", "cycle_change_pct": 70.0, "p_value": 0.1, "sprints_after": 3},
]


def rows():
    return {r["id"]: r for r in ai_ledger.ledger(REG, RUNS, IMPACT)["rows"]}


def test_decisions_come_from_evidence_and_controls():
    r = rows()
    assert r["AI1"]["decision"] == "Scale"
    assert r["AI2"]["decision"] == "Keep measuring"
    assert r["AI3"]["decision"] == "Hold" and "slower" in r["AI3"]["why"]
    assert r["AI4"]["decision"] == "Extend the pilot"
    assert r["AI8"]["decision"] == "No model needed"


def test_high_risk_use_holds_until_every_control_is_in_place():
    r = rows()["AI5"]
    assert r["risk"] == "high" and r["decision"] == "Hold"
    assert "conformity_assessment" in r["controls_missing"]


def test_eu_data_is_required_only_with_personal_data():
    assert "eu_data" not in rows()["AI1"]["controls_required"]
    assert "eu_data" in rows()["AI3"]["controls_missing"]


def test_pmo_costs_are_the_real_runs():
    e = rows()["AI6"]["effect"]
    total = sum(x["cost_usd"] or 0 for x in RUNS["runs"] if x["workflow"] == "Weekly steering pack")
    assert e["cost_usd"] == round(total, 2)
    assert e["per_output_usd"] == round(total / RUNS["approved_outputs"]["Weekly steering pack"]["count"], 2)
    assert all(u.startswith("https://github.com/") for u in e["links"])


def test_a_control_completed_lifts_the_hold():
    reg = json.loads(json.dumps(REG))
    use = next(u for u in reg["uses"] if u["id"] == "AI3")
    use["controls"].append("eu_data")
    led = ai_ledger.ledger(reg, RUNS, IMPACT)
    assert next(r for r in led["rows"] if r["id"] == "AI3")["decision"] == "Stop or redesign"


def test_log_parser_reads_the_last_reported_cost():
    import io
    import zipfile

    from connectors.ai_runs import parse_log
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("1_run.txt", '... {"type":"result","num_turns":6,"total_cost_usd":0.1552} ...')
    assert parse_log(buf.getvalue()) == (0.1552, 6)


def test_refresh_keeps_runs_whose_logs_expired():
    from connectors.ai_runs import merge
    old = [{"run": 1, "date": "2026-12-08", "cost_usd": 0.29}, {"run": 2, "date": "2026-12-09", "cost_usd": 0.1}]
    new = [{"run": 3, "date": "2026-12-10", "cost_usd": 0.15}]
    assert [r["run"] for r in merge(old, new)] == [3, 2, 1]
