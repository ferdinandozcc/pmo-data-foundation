"""Planning and capacity: objectives into a capacity-aligned roadmap, trade-off scenarios, the skill
dimension of capacity, and the release plan with dependency sequencing.

The PMO proposes; the portfolio forum decides; Engineering Managers own the assignment of people.
"""
from collections import defaultdict
from datetime import date

from .forecast import forecast
from .metrics import capacity, current_sprint
from .model import Portfolio

HORIZON = 6   # sprints

# Share of each initiative's strategic work by skill (from discovery estimates with the lead developers)
INITIATIVE_SKILLS = {
    "I1": {"backend": 60, "frontend": 15, "qa": 25},
    "I2": {"backend": 55, "frontend": 10, "qa": 15, "data": 20},
    "I3": {"ml": 40, "data": 40, "backend": 20},
    "I4": {"data": 70, "backend": 30},
    "I5": {"backend": 80, "qa": 20},
    "I6": {"qa": 60, "backend": 40},
}

# Core platform releases: code freeze dates
RELEASES = [("2027.1", date(2027, 2, 12)), ("2027.2", date(2027, 3, 12)), ("2027.3", date(2027, 4, 9)),
            ("2027.4", date(2027, 5, 7))]


def _quarter(d):
    return f"Q{(d.month - 1) // 3 + 1} {d.year}"


def okr_roadmap(p: Portfolio, fc):
    """Each objective and key result, the initiatives serving it, and where they land at 85% confidence."""
    by_id = {x["initiative"]: x for x in fc}
    out = []
    for o in p.objectives:
        rows = []
        for ini in [i for i in p.initiatives if i.objective_id == o.id]:
            f = by_id.get(ini.id)
            p85 = date.fromisoformat(f["p85"]) if f else ini.target_date
            rows.append({"initiative": ini.name, "investment": ini.investment, "target_quarter": _quarter(ini.target_date),
                         "p85_quarter": _quarter(p85), "status": f["status"] if f else "not started",
                         "on_time_pct": f["on_time_probability_pct"] if f else None})
        worst = min((r["on_time_pct"] for r in rows if r["on_time_pct"] is not None), default=100)
        out.append({"objective": o.title, "key_result": o.key_result, "initiatives": rows,
                    "confidence": "high" if worst >= 70 else "medium" if worst >= 30 else "low"})
    return out


def _remaining_points(p, team_id, initiative_id):
    cur = current_sprint(p)
    return sum(i.points for i in p.items if i.team_id == team_id and i.initiative_id == initiative_id
               and not i.done and i.sprint <= cur + 2)


def scenarios(p: Portfolio):
    """Three trade-offs the forum could take, each recomputed with the same Monte Carlo as the baseline."""
    base = {x["initiative"]: x for x in forecast(p)}
    cap = capacity(p)
    names = {t.id: t.name for t in p.teams}
    target_support = 100 * p.target_split["support"]

    def support_cap_factor(tid):
        split = cap[names[tid]]["split_pct"]
        freed = max(0.0, split["support"] - target_support)
        return round(min(1.5, (split["strategic"] + freed) / split["strategic"]), 2) if split["strategic"] else 1.0

    billing_i6 = _remaining_points(p, "T3", "I6")
    billing_i5 = _remaining_points(p, "T3", "I5")
    defer_factor = round((billing_i5 + billing_i6) / billing_i5, 2) if billing_i5 else 1.0
    specs = [
        {"name": "A. Hold support to the agreed 15% in Claims and Billing",
         "change": "Support above 15% goes to a shared rota; the freed capacity returns to strategic work",
         "factors": {"T2": support_cap_factor("T2"), "T3": support_cap_factor("T3")},
         "cost": "Slower response on non-urgent support tickets; SLAs on urgent tickets unchanged"},
        {"name": "B. Defer release automation (I6) one quarter",
         "change": "Billing puts I6 capacity on Billing performance (I5)",
         "factors": {"I5": defer_factor, "I6": 0.0001},
         "cost": "Release automation moves to the next quarter; manual release effort stays for 3 more months"},
        {"name": "C. Lend one data engineer from Data Platform to AI Platform",
         "change": "Data Platform loses a quarter of its capacity; AI Platform gains a fifth",
         "factors": {"T5": 0.75, "T4": 1.2},
         "cost": "The lakehouse (I4) slows, and document intake (I3) depends on it"},
    ]
    out = []
    for s in specs:
        alt = {x["initiative"]: x for x in forecast(p, throughput_factor=s["factors"])}
        effects = []
        for iid, b in base.items():
            a = alt.get(iid)
            if not a:
                continue
            d = a["on_time_probability_pct"] - b["on_time_probability_pct"]
            if abs(d) >= 5:
                effects.append({"initiative": b["name"], "before": b["on_time_probability_pct"],
                                "after": a["on_time_probability_pct"], "delta": d})
        out.append({"name": s["name"], "change": s["change"], "cost": s["cost"], "effects": effects,
                    "factors": s["factors"]})
    return out


def skill_capacity(p: Portfolio):
    """Demand vs net capacity by skill over the next six sprints. Strategic work uses the initiative's
    skill profile; support, tech debt and the rest use the team's own skill mix."""
    cur = current_sprint(p)
    demand = defaultdict(float)
    supply = defaultdict(float)
    for t in p.teams:
        total_people = sum(t.skills.values()) or 1
        for sk, n in t.skills.items():
            supply[sk] += n * t.points_per_person_sprint * HORIZON
        for i in p.items:
            if i.team_id != t.id or i.done or not (cur <= i.sprint < cur + HORIZON):
                continue
            prof = INITIATIVE_SKILLS.get(i.initiative_id) if i.work_stream == "strategic" else None
            if prof:
                for sk, share in prof.items():
                    demand[sk] += i.points * share / 100
            else:
                for sk, n in t.skills.items():
                    demand[sk] += i.points * n / total_people
    rows = []
    for sk in sorted(set(demand) | set(supply)):
        load = round(100 * demand[sk] / supply[sk], 1) if supply[sk] else 0.0
        rows.append({"skill": sk, "demand_pts": round(demand[sk]), "capacity_pts": round(supply[sk]), "load_pct": load})
    rows.sort(key=lambda r: -r["load_pct"])
    return rows


def release_plan(p: Portfolio, fc):
    """Which release each initiative is planned for, which one it makes at 85% confidence, dependency
    sequencing, and who must hear about a change."""
    by_id = {x["initiative"]: x for x in fc}

    def release_for(d):
        for name, freeze in RELEASES:
            if d <= freeze:
                return name
        return "later than " + RELEASES[-1][0]

    deps = {r.initiative_id: r.depends_on for r in p.risks if r.kind == "dependency" and r.depends_on and not r.closed}
    names = {i.id: i.name for i in p.initiatives}
    rows = []
    for ini in p.initiatives:
        f = by_id.get(ini.id)
        if not f:
            continue
        planned = release_for(ini.target_date)
        likely = release_for(date.fromisoformat(f["p85"]))
        seq = ""
        if ini.id in deps:
            up = by_id.get(deps[ini.id])
            if up and date.fromisoformat(up["p85"]) > date.fromisoformat(f["p50"]):
                seq = f"Needs {names[deps[ini.id]]} first; it lands {up['p85']} at P85, after this one needs it"
            else:
                seq = f"Needs {names[deps[ini.id]]} first; sequencing holds"
        order = [n for n, _ in RELEASES]
        def idx(r, order=order):
            return order.index(r) if r in order else len(order)
        slips = idx(likely) > idx(planned)
        early = idx(likely) < idx(planned)
        rows.append({"initiative": ini.name, "planned_release": planned, "likely_release": likely,
                     "slips": slips, "sequencing": seq,
                     "tell": "Customer success and implementation partners, the same week" if slips
                     else "Option: pull into the earlier release" if early else "No change to communicate"})
    return {"releases": [{"name": n, "code_freeze": d.isoformat()} for n, d in RELEASES], "rows": rows}
