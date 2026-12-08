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
    out = []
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
        sprints_needed = []
        for _ in range(TRIALS):
            left, n = len(remaining), 0
            while left > 0:
                left -= rnd.choice(hist)
                n += 1
            sprints_needed.append(n)
        sprints_needed.sort()

        def finish(k):
            # end date of the sprint in which the work completes; past the planned calendar, extend in 14-day sprints
            last = cur + k - 1
            return sprint_end.get(last, sprint_end[max(sprint_end)] + timedelta(days=14 * (last - max(sprint_end))))

        def to_date(q, sprints_needed=sprints_needed):
            return finish(sprints_needed[min(len(sprints_needed) - 1, int(q * len(sprints_needed)))])
        p50, p85 = to_date(0.50), to_date(0.85)
        on_time = sum(1 for k in sprints_needed if finish(k) <= ini.target_date)
        prob = round(100 * on_time / TRIALS)
        out.append({"initiative": ini.id, "name": ini.name, "remaining_items": len(remaining),
                    "target": ini.target_date.isoformat(), "p50": p50.isoformat(), "p85": p85.isoformat(),
                    "on_time_probability_pct": prob,
                    "status": "on track" if prob >= 70 else ("at risk" if prob >= 30 else "off track")})
    return out
