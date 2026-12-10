"""PMO metrics framework. Every number is computed from the portfolio data model, never typed by hand.

Families: predictability, flow, quality, investment allocation, capacity, risk, value realisation.
"""
from collections import Counter, defaultdict
from statistics import median

from .model import WORK_STREAMS, Portfolio


def _pct(a, b):
    return round(100 * a / b, 1) if b else 0.0


def _quantile(values, q):
    if not values:
        return 0
    v = sorted(values)
    return v[min(len(v) - 1, int(q * len(v)))]


def current_sprint(p: Portfolio) -> int:
    for s in p.sprints:
        if s.start <= p.as_of <= s.end:
            return s.number
    return p.sprints[-1].number


def predictability(p: Portfolio, last_n: int = 6):
    """Planned vs delivered: share of committed points finished within their sprint."""
    cur = current_sprint(p)
    ends = {s.number: s.end for s in p.sprints}
    rows = []
    for n in range(max(1, cur - last_n), cur):
        committed = [i for i in p.items if i.sprint == n]
        planned = sum(i.points for i in committed)
        delivered = sum(i.points for i in committed if i.done and i.done <= ends[n])
        rows.append({"sprint": n, "planned": planned, "delivered": delivered, "pct": _pct(delivered, planned)})
    avg = round(sum(r["pct"] for r in rows) / len(rows), 1) if rows else 0
    return {"by_sprint": rows, "average_pct": avg}


def flow(p: Portfolio):
    """Lead time (created to done), cycle time (started to done), throughput and WIP age."""
    done = [i for i in p.items if i.done and i.started]
    cycle = [(i.done - i.started).days for i in done]
    lead = [(i.done - i.created).days for i in done]
    cur = current_sprint(p)
    ends = {s.number: s.end for s in p.sprints}
    starts = {s.number: s.start for s in p.sprints}
    throughput = []
    for n in range(max(1, cur - 6), cur):
        throughput.append(sum(1 for i in done if starts[n] <= i.done <= ends[n]))
    wip = [i for i in p.items if i.started and not i.done]
    ages = [(p.as_of - i.started).days for i in wip]
    return {
        "cycle_time_p50": median(cycle) if cycle else 0,
        "cycle_time_p85": _quantile(cycle, 0.85),
        "lead_time_p50": median(lead) if lead else 0,
        "throughput_per_sprint": throughput,
        "wip_items": len(wip),
        "wip_older_than_14d": sum(1 for a in ages if a > 14),
    }


def quality(p: Portfolio):
    done = [i for i in p.items if i.done]
    esc = sum(1 for i in done if i.escaped_defect)
    return {"items_done": len(done), "escaped_defects": esc, "escape_rate_pct": _pct(esc, len(done))}


def investment_allocation(p: Portfolio):
    """Share of delivered points by investment category (grow / run / transform)."""
    cat = {x.id: x.investment for x in p.initiatives}
    pts = Counter()
    for i in p.items:
        if i.done and i.initiative_id:
            pts[cat[i.initiative_id]] += i.points
    total = sum(pts.values())
    return {k: _pct(v, total) for k, v in sorted(pts.items())}


def capacity(p: Portfolio, sprints_back: int = 6):
    """Actual split of delivered work by work stream vs the agreed target split, per team."""
    cur = current_sprint(p)
    by_team = defaultdict(Counter)
    for i in p.items:
        if i.done and cur - sprints_back <= i.sprint < cur:
            by_team[i.team_id][i.work_stream] += i.points
    out = {}
    for t in p.teams:
        total = sum(by_team[t.id].values())
        out[t.name] = {
            "net_capacity_per_sprint": round(t.people * t.points_per_person_sprint, 1),
            "split_pct": {ws: _pct(by_team[t.id][ws], total) for ws in WORK_STREAMS},
            "strategic_gap_pts": round(100 * p.target_split["strategic"] - _pct(by_team[t.id]["strategic"], total), 1),
        }
    return out


def demand_vs_capacity(p: Portfolio, horizon_sprints: int = 6):
    """Remaining committed demand in the next sprints vs net capacity, per team."""
    cur = current_sprint(p)
    out = {}
    for t in p.teams:
        demand = sum(i.points for i in p.items
                     if i.team_id == t.id and not i.done and cur <= i.sprint < cur + horizon_sprints)
        cap = t.people * t.points_per_person_sprint * horizon_sprints
        out[t.name] = {"demand_pts": demand, "capacity_pts": round(cap), "load_pct": _pct(demand, cap)}
    return out


def raid(p: Portfolio):
    open_ = [r for r in p.risks if not r.closed]
    ranked = sorted(open_, key=lambda r: r.probability * r.impact, reverse=True)
    return [{"id": r.id, "kind": r.kind, "initiative": r.initiative_id, "owner": r.owner,
             "score": r.probability * r.impact, "age_days": max(0, (p.as_of - r.raised).days),
             "description": r.description, "plan": r.plan, "due": r.due.isoformat() if r.due else None}
            for r in ranked]


def benefits(p: Portfolio):
    out = []
    for b in p.benefits:
        if b.actual is None:
            status = "not yet measurable"
        else:
            span = b.target - b.baseline
            status = f"{_pct(b.actual - b.baseline, span)}% of the way to target"
        out.append({"initiative": b.initiative_id, "metric": b.metric, "baseline": b.baseline,
                    "target": b.target, "actual": b.actual, "status": status})
    return out


def strategic_alignment(p: Portfolio):
    """Share of delivered points that serve each objective; the rest is work not linked to any objective."""
    obj_of = {x.id: x.objective_id for x in p.initiatives}
    titles = {o.id: o.title for o in p.objectives}
    pts = Counter()
    for i in p.items:
        if i.done:
            pts[titles[obj_of[i.initiative_id]] if i.initiative_id else "Not linked to an objective"] += i.points
    total = sum(pts.values())
    return {k: _pct(v, total) for k, v in sorted(pts.items(), key=lambda kv: -kv[1])}


CAPEX_STREAMS = {"strategic"}
CAPEX_INVESTMENT = {"grow", "transform"}


def capitalisation(p: Portfolio):
    """Illustrative capitalisation policy, to be agreed with Finance: new functionality (strategic work on
    grow or transform initiatives) is capitalisable; support, tech debt, training, unplanned and run work is expensed."""
    inv = {x.id: x.investment for x in p.initiatives}
    names = {x.id: x.name for x in p.initiatives}
    by_init = defaultdict(lambda: [0, 0])
    capex = opex = 0
    for i in p.items:
        if not i.done:
            continue
        eligible = (i.work_stream in CAPEX_STREAMS and i.initiative_id is not None
                    and inv[i.initiative_id] in CAPEX_INVESTMENT)
        if eligible:
            capex += i.points
        else:
            opex += i.points
        if i.initiative_id:
            by_init[i.initiative_id][0 if eligible else 1] += i.points
    rows = [{"initiative": names[k], "capex_pct": _pct(v[0], v[0] + v[1])} for k, v in by_init.items()]
    rows.sort(key=lambda r: -r["capex_pct"])
    return {"capex_pct": _pct(capex, capex + opex), "opex_pct": _pct(opex, capex + opex), "by_initiative": rows}


def ai_impact(p: Portfolio, permutations: int = 2000, seed: int = 3):
    """Before/after view of each team's AI adoption: cycle time and throughput, with a permutation test
    so a gain is only called a gain when it is unlikely to be noise."""
    import random
    from statistics import median
    rnd = random.Random(seed)
    cur = current_sprint(p)
    names = {t.id: t.name for t in p.teams}
    out = []
    for a in p.ai_adoptions:
        done = [i for i in p.items if i.team_id == a.team_id and i.done and i.started and i.sprint < cur]
        before = [(i.done - i.started).days for i in done if i.sprint < a.from_sprint]
        after = [(i.done - i.started).days for i in done if i.sprint >= a.from_sprint]
        if not before or not after:
            continue
        nb, na = a.from_sprint - 1, cur - a.from_sprint
        mb, ma = median(before), median(after)
        diff = mb - ma
        pooled, k, extreme = before + after, len(before), 0
        for _ in range(permutations):
            rnd.shuffle(pooled)
            if abs(median(pooled[:k]) - median(pooled[k:])) >= abs(diff):
                extreme += 1
        pval = extreme / permutations
        change = round(100 * (ma - mb) / mb, 1) if mb else 0.0
        if pval < 0.05 and ma < mb:
            verdict = "Gain confirmed"
        elif pval < 0.05 and ma > mb:
            verdict = "Slower since adoption"
        else:
            verdict = "No clear change yet"
        if verdict == "Gain confirmed":
            decision = "Scale to other teams"
        elif ma > mb:
            decision = "Review with the team (slower, not yet reliable)"
        else:
            decision = "Keep measuring two more sprints"
        out.append({"decision": decision, "team": names[a.team_id], "use_case": a.use_case, "kind": a.kind, "from_sprint": a.from_sprint,
                    "sprints_before": nb, "sprints_after": na,
                    "cycle_p50_before": round(mb, 1), "cycle_p50_after": round(ma, 1), "cycle_change_pct": change,
                    "throughput_before": round(sum(1 for i in done if i.sprint < a.from_sprint) / nb, 1),
                    "throughput_after": round(sum(1 for i in done if i.sprint >= a.from_sprint) / na, 1),
                    "p_value": round(pval, 3), "verdict": verdict})
    return out
