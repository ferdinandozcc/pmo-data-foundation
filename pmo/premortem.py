"""Pre-mortem starter: "it is the target date and this initiative has failed; why?", answered first by the data.

A pre-mortem is a meeting, not a report. The team imagines the work has already failed and lists why, then turns
the top reasons into plan items with an owner and a date. This module prepares the meeting: it lists the failure
modes the delivery data already points to, each with its evidence and a suggested plan item, so the room can spend
its time on what the data can't see. The team still writes its own reasons first, in silence (playbook/07).

Every line is computed from the same model as the dashboard, so the evidence matches the forecast and the RAID log.
"""
from __future__ import annotations

from datetime import date

from .metrics import capacity, demand_vs_capacity, raid
from .model import Portfolio
from .operating import data_quality
from .planning import customer_impact


def premortem(p: Portfolio, fc: list[dict], initiative_id: str) -> dict:
    ini = next((i for i in p.initiatives if i.id == initiative_id), None)
    if ini is None:
        raise ValueError(f"unknown initiative {initiative_id}")
    by_id = {x["initiative"]: x for x in fc}
    f = by_id.get(ini.id)
    names = {i.id: i.name for i in p.initiatives}
    items = [i for i in p.items if i.initiative_id == ini.id]
    team_ids = {i.team_id for i in items}
    team_names = {t.id: t.name for t in p.teams}
    modes: list[dict] = []

    def add(category, failure, evidence, plan):
        modes.append({"category": category, "failure": failure, "evidence": evidence, "plan_item": plan})

    if f and f["on_time_probability_pct"] < 70:
        add("Schedule", "We committed to a date the team's own throughput doesn't support",
            f"{f['on_time_probability_pct']}% chance of {f['target']}; P85 {f['p85']}",
            "Re-date to the P85 or cut scope now, before the forum commits it to customers")

    if f and f.get("waits_for") in by_id:
        up = by_id[f["waits_for"]]
        add("Dependency", f"{names[f['waits_for']]} arrived late and we couldn't finish without it",
            f"{names[f['waits_for']]} lands {up['p85']} at P85",
            "Agree a need date with the providing team and review it at every portfolio review")

    ageing = [i for i in items if i.started and not i.done and (p.as_of - i.started).days > 14]
    if ageing:
        add("Flow", "Work started but stalled, and nobody noticed until the date",
            f"{len(ageing)} item{'s' if len(ageing) != 1 else ''} in progress for more than 14 days",
            "EM reviews the ageing items this sprint: finish, split or stop each one")

    load = demand_vs_capacity(p)
    cap = capacity(p)
    target_support = 100 * p.target_split["support"]
    for tid in sorted(team_ids):
        name = team_names[tid]
        if load[name]["load_pct"] > 100:
            add("Capacity", f"{name} was asked for more than it can deliver",
                f"{name} demand at {load[name]['load_pct']}% of net capacity for the next 6 sprints",
                "Bring the trade-off to the forum with options, before the sprint plan absorbs it")
        support = cap[name]["split_pct"]["support"]
        if support > target_support:
            add("Capacity", f"Support work quietly took the roadmap's capacity in {name}",
                f"Support at {support}% of delivered work against the agreed {round(target_support)}%",
                "Agree a support range per sprint and name a support owner")

    for r in raid(p):
        if r["initiative"] == ini.id:
            add("Known risk", r["description"], f"{r['id']}, score {r['score']}, open {r['age_days']} days, owner {r['owner']}",
                "Owner confirms the mitigation and its date, or escalates at the next review")

    for q in data_quality(p):
        if q["team"] in {team_names[t] for t in team_ids} and q["status"] != "ready":
            add("Data", f"Our forecast was wrong because {q['team']}'s data was incomplete",
                f"{q['complete_pct']}% of items complete; most common gap: {q['top_gap']}",
                "EM fixes the gap before the numbers go to leadership")

    for c in customer_impact(p, fc)["rows"]:
        if ini.name in c["needs"] and c["weeks_late"] != 0:
            late = "beyond the release calendar" if c["weeks_late"] is None else f"{c['weeks_late']} weeks late"
            add("Customer", f"{c['insurer']} found out from a missed go-live",
                f"Earliest go-live {c['earliest_go_live'] or 'unknown'}, {late}",
                "Account owner calls the insurer this week with a new date and options")

    return {"initiative": ini.id, "name": ini.name, "owner": ini.owner,
            "question": f"It is {ini.target_date.isoformat()} and {ini.name} has failed. Why?",
            "as_of": p.as_of.isoformat() if isinstance(p.as_of, date) else str(p.as_of),
            "from_the_data": modes,
            "for_the_room": "Write your own reasons first, in silence. The data only sees what is already measured: "
                            "vendors, morale, unclear requirements and decisions waiting on people are yours to add."}
