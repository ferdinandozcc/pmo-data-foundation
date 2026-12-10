"""AI value ledger: every AI use in the portfolio, what it costs, what it measurably changed, which controls it
meets, and what the forum should do with it. Standard library only.

Three groups, the way an insurer-facing AI platform is usually judged: AI in delivery (faster implementation),
AI in the product and in the PMO's own operations (AI in daily use), and the controls every use must meet.
The controls depend on the risk class: a high-risk use under the EU AI Act (for example, risk assessment and
pricing for people in life and health insurance) needs the full set before anything scales.

The decision is computed, never typed:
  - controls missing           -> hold until they are in place
  - measured effect is worse   -> stop or redesign
  - gain confirmed             -> scale
  - no clear change yet        -> keep measuring
  - PMO runs with approved output and a human gate -> keep, at the measured cost
  - no model                   -> no model needed: the rule is code
Costs of the PMO's own runs are real, read from this repository's GitHub Actions logs (data/ai_runs.json).
"""
from __future__ import annotations

import json
from pathlib import Path

REGISTER = Path("data/ai_register.json")
RUNS = Path("data/ai_runs.json")
USD_TO_EUR = 0.92  # stated assumption for adding run costs to monthly euros


def load(register: Path = REGISTER, runs: Path = RUNS) -> tuple[dict, dict]:
    return json.loads(register.read_text()), json.loads(runs.read_text()) if runs.exists() else {"runs": []}


def required(use: dict, reg: dict) -> list[str]:
    if use["risk"] == "none":
        return []
    need = list(reg["controls_by_risk"][use["risk"]])
    if not use.get("personal_data") and "eu_data" in need:
        need.remove("eu_data")
    return need


def _runs(workflow: str, runs: dict) -> dict:
    rs = [r for r in runs["runs"] if r["workflow"] == workflow]
    cost = sum(r["cost_usd"] or 0 for r in rs)
    ok = [r for r in rs if r["conclusion"] == "success"]
    approved = runs.get("approved_outputs", {}).get(workflow, {})
    n_ok = approved.get("count", len(ok))
    return {"runs": len(rs), "succeeded": len(ok), "failed": len(rs) - len(ok), "cost_usd": round(cost, 2),
            "per_output_usd": round(cost / n_ok, 2) if n_ok else None, "outputs": n_ok,
            "output_evidence": approved.get("evidence"),
            "first": min((r["date"] for r in rs), default=None), "last": max((r["date"] for r in rs), default=None),
            "links": [r["url"] for r in rs][:3]}


def ledger(reg: dict, runs: dict, impact: list[dict]) -> dict:
    rows = []
    for u in reg["uses"]:
        need = required(u, reg)
        missing = [c for c in need if c not in u.get("controls", [])]
        ev = u["evidence"]
        effect, cost_month = None, u.get("cost_eur_month")
        if ev["type"] == "impact":
            hit = next((x for x in impact if x["use_case"] == ev["use_case"]), None)
            if hit:
                effect = {"kind": "impact", "verdict": hit["verdict"], "cycle_change_pct": hit["cycle_change_pct"],
                          "p_value": hit["p_value"], "sprints_after": hit["sprints_after"]}
        elif ev["type"] == "pilot":
            effect = {"kind": "pilot", **{k: v for k, v in ev.items() if k != "type"},
                      "change_pts": ev["after_pct"] - ev["before_pct"]}
        elif ev["type"] == "runs":
            effect = {"kind": "runs", **_runs(ev["workflow"], runs)}
            cost_month = round((effect["per_output_usd"] or 0) * u.get("per_month", 0) * USD_TO_EUR, 2)
        if ev["type"] == "no_model":
            effect = {"kind": "none"}
        worse = bool(effect and effect["kind"] == "impact" and effect["cycle_change_pct"] > 0
                     and effect["verdict"] != "Gain confirmed")
        if missing:
            names = [reg["control_names"][c] for c in missing]
            decision = "Hold"
            why = (f"until {len(names)} missing control{'s are' if len(names) > 1 else ' is'} in place"
                   + ("; also slower than before so far" if worse else ""))
        elif ev["type"] == "no_model":
            decision, why = "No model needed", "the rule is code, so there is nothing to govern or pay for"
        elif ev["type"] == "proposal":
            decision, why = "Not started", "needs its controls designed before a pilot"
        elif worse:
            decision, why = "Stop or redesign", "slower than before so far"
        elif effect and effect["kind"] == "impact" and effect["verdict"] == "Gain confirmed":
            decision, why = "Scale", "gain confirmed against the baseline"
        elif effect and effect["kind"] == "impact":
            decision, why = "Keep measuring", "no clear change yet"
        elif effect and effect["kind"] == "pilot":
            decision, why = ("Extend the pilot", "one insurer is not enough evidence to scale") if ev.get("insurers", 0) < 3 \
                else ("Scale", "gain seen across insurers")
        elif effect and effect["kind"] == "runs":
            decision, why = "Keep", u.get("gate", "a person reviews every output")
        else:
            decision, why = "Keep measuring", "no evidence yet"
        rows.append({"id": u["id"], "name": u["name"], "where": u["where"], "team": u["team"], "owner": u["owner"],
                     "risk": u["risk"], "risk_reason": u.get("risk_reason"), "personal_data": u.get("personal_data", False),
                     "cost_eur_month": cost_month, "cost_basis": u["cost_basis"], "effect": effect,
                     "controls_required": need, "controls_met": [c for c in need if c not in missing],
                     "controls_missing": missing, "decision": decision, "why": why})
    by: dict[str, int] = {}
    for r in rows:
        by[r["decision"]] = by.get(r["decision"], 0) + 1
    spend = round(sum(r["cost_eur_month"] or 0 for r in rows), 2)
    return {"rows": rows, "decisions": by, "spend_eur_month": spend,
            "held": [r["id"] for r in rows if r["decision"] == "Hold"],
            "control_names": reg["control_names"], "usd_to_eur": USD_TO_EUR, "note": reg["note"],
            "runs_source": runs.get("source"), "runs_refreshed": runs.get("refreshed")}
