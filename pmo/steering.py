"""Steering pack: facts computed from the data, narrative written by a template or by Claude,
and a grounding check before a person reviews it.

The rule: the model may write sentences, never numbers it did not get from the facts.
"""
import json
import os
import re

from . import metrics as m
from .forecast import forecast


def facts(p, today=None):
    import datetime

    from . import ai_ledger, decisions
    from .operating import data_quality
    from .planning import customer_impact
    fc = forecast(p)
    impact = m.ai_impact(p)
    log = decisions.status(decisions.load(), today or datetime.date.today())
    reg, runs = ai_ledger.load()
    led = ai_ledger.ledger(reg, runs, impact)
    return {
        "as_of": p.as_of.isoformat(),
        "sprint": m.current_sprint(p),
        "predictability": m.predictability(p),
        "flow": m.flow(p),
        "quality": m.quality(p),
        "investment": m.investment_allocation(p),
        "capacity": m.capacity(p),
        "demand_vs_capacity": m.demand_vs_capacity(p),
        "forecast": fc,
        "raid": m.raid(p),
        "benefits": m.benefits(p),
        "alignment": m.strategic_alignment(p),
        "capitalisation": m.capitalisation(p), "ai_impact": impact,
        # what the forum already decided, so the pack reports actions instead of asking again
        "decision_log": {"decisions": [{k: d[k] for k in ("id", "question", "chosen", "decided_by", "review_date", "state",
                                                          "open_actions", "overdue_actions")} for d in log["decisions"]],
                         # every open action, so the pack reports it under its decision and never asks for it again
                         "open_actions": [{k: a[k] for k in ("id", "decision", "action", "owner", "due", "state")}
                                          for a in log["actions"] if a["state"] != "done"],
                         "overdue_actions": [{k: a[k] for k in ("id", "action", "owner", "due", "days_overdue")}
                                             for a in log["actions"] if a["state"] == "overdue"]},
        "ai_ledger": {"spend_eur_month": led["spend_eur_month"], "decisions": led["decisions"],
                      "held": [{"id": r["id"], "name": r["name"], "why": r["why"]} for r in led["rows"] if r["decision"] == "Hold"]},
        # so an answer quoting a customer's go-live or a team's data completeness can be checked too
        "customers": customer_impact(p, fc), "data_quality": data_quality(p),
    }


def template_narrative(f):
    """Deterministic draft, used offline and as the baseline the AI version must beat."""
    fc = f["forecast"]
    off = [x for x in fc if x["status"] == "off track"]
    risk = [x for x in fc if x["status"] == "at risk"]
    pred = f["predictability"]["average_pct"]
    top = f["raid"][0]
    overloaded = [t for t, v in f["demand_vs_capacity"].items() if v["load_pct"] > 110]
    lines = [
        f"Portfolio status at sprint {f['sprint']} ({f['as_of']}).",
        f"Predictability: teams delivered {pred}% of committed points over the last six sprints.",
    ]
    for x in off:
        lines.append(f"Off track: {x['name']} has a {x['on_time_probability_pct']}% chance of meeting {x['target']}; "
                     f"85% confidence date is {x['p85']}.")
    for x in risk:
        lines.append(f"At risk: {x['name']}, {x['on_time_probability_pct']}% chance of meeting {x['target']}.")
    if overloaded:
        lines.append("Demand exceeds capacity over the next six sprints for: " + ", ".join(overloaded) + ".")
    lines.append(f"Top RAID item ({top['id']}, score {top['score']}): {top['description']}. Owner: {top['owner']}.")
    log = f.get("decision_log", {})
    for d in log.get("decisions", []):
        lines.append(f"Decided ({d['id']}): {d['chosen']}. {d['open_actions']} actions open, {d['overdue_actions']} overdue; "
                     f"review on {d['review_date']}.")
        for act in log.get("open_actions", []):
            if act["decision"] == d["id"]:
                lines.append(f"  Open action {act['id']}, {act['owner']}, due {act['due']}: {act['action']}.")
    decided = " ".join(d["question"] for d in log.get("decisions", []) if d["state"] != "done")
    pending = [x["name"] for x in off if x["name"] not in decided]
    lines.append("Decisions needed: " + (f"re-scope or re-date {', '.join(pending)}, and " if pending else "")
                 + "confirm capacity trade-offs.")
    return "\n".join(lines)


PROMPT = """You write the weekly steering summary for a software product portfolio.
Use ONLY the facts in the JSON. Do not invent numbers, dates or names. Every number you write must appear in the JSON.
Lead with decisions the steering forum must take. Mention every initiative whose status is "off track" or "at risk",
and the highest-scoring RAID item. Plain English, at most 180 words.

FACTS:
{facts}"""


def llm_narrative(f):
    import anthropic
    client = anthropic.Anthropic()
    kw = dict(model=os.getenv("PMO_MODEL", "claude-haiku-5-5"), max_tokens=1500,
              messages=[{"role": "user", "content": PROMPT.format(facts=json.dumps(f))}])
    try:
        msg = client.messages.create(thinking={"type": "disabled"}, **kw)
    except Exception as e:
        if "thinking" not in str(e).lower() and not isinstance(e, TypeError):
            raise
        msg = client.messages.create(**kw)
    return "".join(getattr(b, "text", "") for b in msg.content if getattr(b, "type", "text") == "text").strip()


def _numbers_in(obj):
    s = json.dumps(obj)
    return set(re.findall(r"\d+(?:\.\d+)?", s))


def check(narrative, f, full_pack=True):
    """Grounding eval: no number that isn't in the facts. For a full steering pack (the default), every off-track or
    at-risk initiative, the top RAID item and every open decision in the log must also be covered; a short answer is only checked for its numbers."""
    fact_text = json.dumps(f)
    dates = re.findall(r"\d{4}-\d{2}-\d{2}", narrative)
    bad_dates = [d for d in dates if d not in fact_text]
    rest = re.sub(r"\d{4}-\d{2}-\d{2}", " ", narrative)
    rest = re.sub(r"\b[A-Z]{1,3}\d+\b", " ", rest)          # ids like R1, I3
    allowed = _numbers_in(f) | {"85", "6", "180"}
    found = set(re.findall(r"\d+(?:\.\d+)?", rest))
    ungrounded = sorted(set(bad_dates) | {n for n in found if n not in allowed})
    if not full_pack:
        return {"passed": not ungrounded, "ungrounded_numbers": ungrounded}
    must = [x["name"] for x in f["forecast"] if x["status"] in ("off track", "at risk")]
    missing = [n for n in must if n.lower() not in narrative.lower()]
    top_missing = f["raid"][0]["id"] not in narrative and f["raid"][0]["description"][:30].lower() not in narrative.lower()
    open_decisions = [d["id"] for d in f.get("decision_log", {}).get("decisions", []) if d["state"] != "done"]
    missing_decisions = [d for d in open_decisions if d not in narrative]
    passed = not ungrounded and not missing and not top_missing and not missing_decisions
    out = {"passed": passed, "ungrounded_numbers": ungrounded, "missing_initiatives": missing,
           "top_risk_missing": top_missing}
    if open_decisions:
        out["missing_decisions"] = missing_decisions
    return out


def build_pack(p, use_llm=False):
    f = facts(p)
    text = llm_narrative(f) if use_llm else template_narrative(f)
    return {"facts": f, "narrative": text, "check": check(text, f),
            "review": "Draft for human review. Nothing is sent until the PMO lead approves it."}
