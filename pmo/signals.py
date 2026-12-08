"""Early warning on schedule and dependency risk, and RAID drafts for owners to approve.

Rules first, computed from delivery data, so every signal can be explained in one line. A model can replace
the rules once there are enough past slips to learn from. Alerts go to the initiative owner before leadership,
and no draft enters the RAID log without its owner.
"""
from datetime import date

from .metrics import current_sprint
from .model import Portfolio


def early_warning(p: Portfolio, fc):
    cur = current_sprint(p)
    starts = {s.number: s.start for s in p.sprints}
    ends = {s.number: s.end for s in p.sprints}
    by_id = {x["initiative"]: x for x in fc}
    names = {i.id: i.name for i in p.initiatives}
    owners = {i.id: i.owner for i in p.initiatives}
    out = []
    for ini in p.initiatives:
        f = by_id.get(ini.id)
        if not f:
            continue
        sig, weight = [], 0
        if f["on_time_probability_pct"] < 70:
            sig.append(f"Forecast: {f['on_time_probability_pct']}% chance of the target date {f['target']}")
            weight += 3 if f["on_time_probability_pct"] < 30 else 1
        items = [i for i in p.items if i.initiative_id == ini.id]
        ageing = [i for i in items if i.started and not i.done and (p.as_of - i.started).days > 14]
        if len(ageing) >= 3:
            sig.append(f"Ageing work: {len(ageing)} items in progress for more than 14 days")
            weight += 1

        def done_in(a, b, items=items):
            return sum(1 for i in items if i.done and starts[a] <= i.done <= ends[b - 1])
        recent, prior = done_in(cur - 3, cur), done_in(cur - 6, cur - 3)
        if prior and recent < 0.75 * prior:
            sig.append(f"Throughput falling: {recent} items done in the last 3 sprints vs {prior} in the 3 before")
            weight += 1
        for r in p.risks:
            if r.initiative_id == ini.id and r.kind == "dependency" and r.depends_on and not r.closed:
                up = by_id.get(r.depends_on)
                if up and date.fromisoformat(up["p85"]) > date.fromisoformat(f["p50"]):
                    sig.append(f"Dependency: {names[r.depends_on]} lands {up['p85']} at P85, after this needs it ({f['p50']})")
                    weight += 2
        level = "red" if weight >= 3 else "amber" if weight == 2 else "watch" if weight == 1 else "green"
        out.append({"initiative": ini.id, "name": ini.name, "owner": owners[ini.id], "signals": sig, "weight": weight, "level": level,
                    "route": "Owner today; forum at next review if not resolved" if level in ("red", "amber") else "No action"})
    order = {"red": 0, "amber": 1, "watch": 2, "green": 3}
    return sorted(out, key=lambda x: order[x["level"]])


def raid_drafts(p: Portfolio, warnings):
    """Draft RAID entries for red and amber initiatives whose signals are not already in the log."""
    logged = {}
    for r in p.risks:
        if not r.closed:
            logged.setdefault((r.initiative_id, r.kind), r.id)
    drafts = []
    n = len(p.risks)
    for w in warnings:
        if w["level"] not in ("red", "amber"):
            continue
        for s in w["signals"]:
            if s.startswith("Ageing"):
                continue   # ageing work goes to the team's EM, not the RAID log
            kind = "dependency" if s.startswith("Dependency") else "risk"
            existing = logged.get((w["initiative"], kind))
            if existing:
                rid, action = existing, f"Update {existing}"
            else:
                n += 1
                rid, action = f"R{n}", "New entry"
            drafts.append({"id": rid, "action": action, "kind": kind, "initiative": w["name"], "owner": w["owner"],
                           "description": s, "status": "Draft, awaiting owner approval"})
    return drafts
