"""Monte Carlo delivery forecast per initiative, from each team's own throughput history.

Instead of asking teams for a date, sample past throughput (items per sprint) to simulate how many
sprints the remaining items need. Report P50 and P85 dates and the chance of meeting the target date.
"""
import random
from datetime import timedelta

from .metrics import current_sprint
from .model import Portfolio

TRIALS = 5000


def _team_throughput(p: Portfolio, team_id: str, initiative_id: str, sprints_back: int = 8):
    cur = current_sprint(p)
    starts = {s.number: s.start for s in p.sprints}
    ends = {s.number: s.end for s in p.sprints}
    hist = []
    for n in range(max(1, cur - sprints_back), cur):
        hist.append(sum(1 for i in p.items if i.team_id == team_id and i.initiative_id == initiative_id
                        and i.done and starts[n] <= i.done <= ends[n]))
    return [h for h in hist if h > 0] or [1]


def forecast(p: Portfolio, seed: int = 11, throughput_factor: dict = None):
    """throughput_factor: optional {team_id: multiplier} for trade-off scenarios (1.0 = as today)."""
    throughput_factor = throughput_factor or {}
    rnd = random.Random(seed)
    cur = current_sprint(p)
    sprint_end = {s.number: s.end for s in p.sprints}
    samples: dict = {}
    meta: dict = {}
    for ini in p.initiatives:
        # committed release scope: everything planned for this initiative up to two sprints ahead
        remaining = [i for i in p.items if i.initiative_id == ini.id and not i.done and i.sprint <= cur + 2]
        if not remaining:
            continue
        team_id = remaining[0].team_id
        hist = _team_throughput(p, team_id, ini.id)
        fct = throughput_factor.get(ini.id, throughput_factor.get(team_id, 1.0))
        if fct <= 0:
            continue                                  # deferred in this scenario: nothing to forecast
        hist = [h * fct for h in hist]
        if not any(hist):
            continue                                  # no throughput history: a forecast would never finish
        runs = []
        for _ in range(TRIALS):
            left, n = len(remaining), 0
            while left > 0:
                left -= rnd.choice(hist)
                n += 1
            runs.append(n)
        samples[ini.id] = runs
        meta[ini.id] = (ini, len(remaining))

    # An open dependency means the work can't finish before what it waits for: in each simulated future the
    # initiative ends no earlier than its dependency, so a slower dependency moves the dependent's dates too.
    waits_for = {r.initiative_id: r.depends_on for r in p.risks
                 if r.kind == "dependency" and r.depends_on and not r.closed}
    for iid, up in waits_for.items():
        if iid in samples and up in samples:
            samples[iid] = [max(a, b) for a, b in zip(samples[iid], samples[up], strict=True)]

    def finish(k):
        # end date of the sprint in which the work completes; past the planned calendar, extend in 14-day sprints
        last = cur + k - 1
        return sprint_end.get(last, sprint_end[max(sprint_end)] + timedelta(days=14 * (last - max(sprint_end))))

    out = []
    for iid, runs in samples.items():
        ini, n_left = meta[iid]
        ranked = sorted(runs)
        p50 = finish(ranked[min(len(ranked) - 1, int(0.50 * len(ranked)))])
        p85 = finish(ranked[min(len(ranked) - 1, int(0.85 * len(ranked)))])
        prob = round(100 * sum(1 for k in runs if finish(k) <= ini.target_date) / TRIALS)
        row = {"initiative": iid, "name": ini.name, "remaining_items": n_left,
               "target": ini.target_date.isoformat(), "p50": p50.isoformat(), "p85": p85.isoformat(),
               "on_time_probability_pct": prob,
               "status": "on track" if prob >= 70 else ("at risk" if prob >= 30 else "off track")}
        if waits_for.get(iid) in samples:
            row["waits_for"] = waits_for[iid]
        out.append(row)
    return out
