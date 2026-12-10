"""Decision memo for the forum: three costed options for an initiative that will miss its date, and a recommendation.

Each option is rerun through the same Monte Carlo as the baseline, so its odds, its P85 date and the insurers whose
go-live moves come from the model, not from opinion. The cost of each option is stated in what it moves: weeks of
date, items of scope, or another initiative's quarter. The recommendation is a rule in code (below), so the memo can
be checked like a steering pack: no number in the text that isn't in the memo's facts.

The three options:
  1. Re-date to the P85. Nothing else changes, so the insurers move as in the baseline.
  2. Cut scope to fit the date. The fewest committed items to move to a later release so the P85 lands on the target.
  3. Free capacity. Defer the other initiative the same team is building by one quarter (trade-off scenario B).
"""
from __future__ import annotations

from datetime import date

from .forecast import forecast
from .model import Portfolio
from .planning import _remaining_points, customer_impact

ON_TRACK = 85   # an option "keeps the date" when the target is at least as likely as the P85


def _customers(p: Portfolio, fc: list[dict], name: str) -> list[dict]:
    return [{"insurer": c["insurer"], "weeks_late": c["weeks_late"], "earliest_go_live": c["earliest_go_live"]}
            for c in customer_impact(p, fc)["rows"] if name in c["needs"]]


def _weeks_late(rows: list[dict]) -> int:
    return sum(99 if r["weeks_late"] is None else r["weeks_late"] for r in rows)


def _committed(p: Portfolio, initiative_id: str) -> list:
    from .metrics import current_sprint
    cur = current_sprint(p)
    return [i for i in p.items if i.initiative_id == initiative_id and not i.done and i.sprint <= cur + 2]


def decision_memo(p: Portfolio, initiative_id: str) -> dict:
    ini = next((i for i in p.initiatives if i.id == initiative_id), None)
    if ini is None:
        raise ValueError(f"unknown initiative {initiative_id}")
    base_fc = forecast(p)
    base = next(x for x in base_fc if x["initiative"] == ini.id)
    team_id = _committed(p, ini.id)[0].team_id
    n = base["remaining_items"]
    options = []

    # 1. Re-date. Same work, same team: the new date is today's P85 and the customers move as in the baseline.
    options.append({"name": "Re-date to the P85", "change": f"Target moves from {base['target']} to {base['p85']}",
                    "on_time_pct": ON_TRACK, "p85": base["p85"],
                    "cost": f"The date moves {-(-(date.fromisoformat(base['p85']) - ini.target_date).days // 7)} weeks",
                    "customers": _customers(p, base_fc, ini.name)})

    # 2. Cut scope. Cutting k of n items is the same as finishing n items at n/(n-k) times the throughput, because
    # the forecast simulates items left over sprints; search for the smallest k whose P85 lands on the target.
    items = _committed(p, ini.id)
    for k in range(1, n):
        cut = sorted(items, key=lambda i: i.points)[:k]   # the cost shown is the smallest k items, a floor
        alt_fc = forecast(p, throughput_factor={ini.id: n / (n - k)})
        alt = next(x for x in alt_fc if x["initiative"] == ini.id)
        if alt["on_time_probability_pct"] >= ON_TRACK:
            options.append({"name": "Cut scope to keep the date",
                            "change": f"{k} of the {n} committed items move to a later release",
                            "on_time_pct": alt["on_time_probability_pct"], "p85": alt["p85"],
                            "cost": f"{k} of {n} items, {sum(i.points for i in cut)} of {sum(i.points for i in items)} "
                                    f"points, leave this release; the product owner chooses which",
                            "customers": _customers(p, alt_fc, ini.name), "items_cut": k})
            break

    # 3. Free capacity: the same team's other initiative waits one quarter (scenario B in the planning tab).
    others = sorted({i.initiative_id for i in p.items if i.team_id == team_id and not i.done
                     and i.initiative_id not in (None, ini.id)})
    if others:
        other = next(i for i in p.initiatives if i.id == others[0])
        moved = len(_committed(p, other.id))
        # the same factor as scenario B in the planning tab: the other initiative's points go to this one
        own = _remaining_points(p, team_id, ini.id)
        freed = round((own + _remaining_points(p, team_id, other.id)) / own, 2) if own else 1.0
        alt_fc = forecast(p, throughput_factor={ini.id: freed, other.id: 0.0})
        alt = next(x for x in alt_fc if x["initiative"] == ini.id)
        options.append({"name": f"Defer {other.name} one quarter",
                        "change": f"The team moves {other.name} ({other.id}) to the next quarter and puts its "
                                  f"capacity on {ini.name}",
                        "on_time_pct": alt["on_time_probability_pct"], "p85": alt["p85"],
                        "cost": f"{moved} committed items of {other.name} wait one quarter",
                        "customers": _customers(p, alt_fc, ini.name), "deferred": other.id})

    # Recommendation rule: keep customers whole first (fewest weeks of go-live lost), then keep the scope they were
    # promised (cutting it needs their agreement), then the highest chance of the date. Re-dating is listed first but
    # only wins when nothing else helps a customer.
    order = sorted(range(len(options)),
                   key=lambda i: (_weeks_late(options[i]["customers"]), options[i].get("items_cut", 0),
                                  -options[i]["on_time_pct"], i))
    rec = options[order[0]]
    return {"initiative": ini.id, "name": ini.name, "owner": ini.owner, "as_of": str(p.as_of),
            "baseline": {"target": base["target"], "on_time_pct": base["on_time_probability_pct"], "p85": base["p85"],
                         "remaining_items": n, "customers": _customers(p, base_fc, ini.name)},
            "options": options, "recommended": rec["name"], "recommended_on_time_pct": rec["on_time_pct"],
            "recommended_p85": rec["p85"],
            "rule": "Fewest customer weeks lost, then no scope cut from what customers were promised, "
                    "then the highest chance of the date"}


def render(memo: dict) -> str:
    """The memo as Markdown, written only from the memo's own numbers."""
    b = memo["baseline"]

    def cust(rows):
        if not rows:
            return "no customer go-live depends on it"
        return "; ".join(f"{r['insurer']} " + ("on time" if r["weeks_late"] == 0 else
                         "beyond the release calendar" if r["weeks_late"] is None else
                         f"{r['weeks_late']} weeks late, earliest go-live {r['earliest_go_live']}") for r in rows)

    lines = [f"# Decision memo: {memo['name']} ({memo['initiative']})", "",
             f"Data as of {memo['as_of']}. Written for the forum. The decision belongs to {memo['owner']}.", "",
             "## The problem", "",
             f"{memo['name']} has a {b['on_time_pct']}% chance of its target date, {b['target']}. "
             f"The date the team reaches with 85% confidence is {b['p85']}, with {b['remaining_items']} committed "
             f"items left. Today the customers waiting on it are {cust(b['customers'])}.", "",
             "## Options", "",
             "| Option | What changes | Chance of the original date | P85 date | Cost | Customers |",
             "|---|---|---|---|---|---|"]
    for o in memo["options"]:
        odds = "not applicable, the date changes" if o["name"].startswith("Re-date") else f"{o['on_time_pct']}%"
        lines.append(f"| {o['name']} | {o['change']} | {odds} | {o['p85']} | {o['cost']} | {cust(o['customers'])} |")
    lines += ["", "## Recommendation", "",
              f"**{memo['recommended']}.** The rule is the same for every memo. {memo['rule']}.", ""]
    if memo["recommended_on_time_pct"] < 85 and not memo["recommended"].startswith("Re-date"):
        lines += [f"The chance of the original date stays at {memo['recommended_on_time_pct']}%, so the target should "
                  f"move to the new P85, {memo['recommended_p85']}, in the same decision.", ""]
    lines += [
              "The forum decides. If it takes another option, the reason goes in the decision log next to this memo.", ""]
    return "\n".join(lines)
