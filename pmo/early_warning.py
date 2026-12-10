"""Early warning: tell an initiative's owner when its odds drop, before the forum has to ask.

Runs daily on the live forecast. An initiative raises a warning when its chance of hitting the target date
is below a floor (50% by default) or has fallen by more than a set number of points since the last run
(10 by default). The owner gets one issue per initiative, with the evidence, updated in place each day.
The forum only hears about it if the issue is still open at the next steering pack.

Yesterday's odds are kept in a single "forecast watch" issue, as JSON inside an HTML comment, so the
check needs no database and the history is readable by anyone in the repo.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field

FLOOR_PCT = 50
DROP_PTS = 10

WATCH_LABEL = "forecast-watch"
ALERT_LABEL = "early-warning"
_ODDS = re.compile(r"<!-- odds: (\{.*?\}) -->", re.S)
_INI = re.compile(r"<!-- initiative: (\S+) -->")


@dataclass
class Alert:
    initiative: str
    name: str
    owner: str
    pct: int
    previous: int | None
    target: str
    p50: str
    p85: str
    remaining: int
    waits_for: str | None = None
    reasons: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)


def evaluate(forecast: list[dict], previous: dict[str, int], owners: dict[str, str],
             risks: dict[str, list[str]] | None = None, floor: int = FLOOR_PCT, drop: int = DROP_PTS) -> list[Alert]:
    """Return one alert per initiative that is below the floor or dropped more than `drop` points."""
    risks = risks or {}
    out = []
    for row in forecast:
        iid, pct = row["initiative"], int(row["on_time_probability_pct"])
        prev = previous.get(iid)
        reasons = []
        if pct < floor:
            reasons.append(f"chance of hitting the target date is {pct}%, below the {floor}% floor")
        if prev is not None and prev - pct > drop:
            reasons.append(f"chance fell {prev - pct} points since the last check, from {prev}% to {pct}%")
        if not reasons:
            continue
        out.append(Alert(initiative=iid, name=row["name"], owner=owners.get(iid, "unassigned"), pct=pct,
                         previous=prev, target=row["target"], p50=row["p50"], p85=row["p85"],
                         remaining=int(row["remaining_items"]), waits_for=row.get("waits_for"),
                         reasons=reasons, risks=risks.get(iid, [])))
    return sorted(out, key=lambda a: a.pct)


def alert_title(a: Alert) -> str:
    return f"Early warning: {a.name} has a {a.pct}% chance of {a.target}"


def alert_body(a: Alert, today: str, names: dict[str, str] | None = None) -> str:
    names = names or {}
    change = "" if a.previous is None else f" (last check: {a.previous}%)"
    lines = [
        f"**For {a.owner}.** This is a heads-up for the initiative owner, not a report to the forum.",
        "",
        "**Why this was raised**",
        *[f"- The {r}." for r in a.reasons],
        "",
        "**The evidence** (Monte Carlo forecast on the live data, 5,000 runs)",
        f"- Chance of hitting the target date of {a.target}: **{a.pct}%**{change}",
        f"- Likely finish (P50): {a.p50}. Safe date to promise (P85): {a.p85}.",
        f"- Items left in the committed scope: {a.remaining}.",
    ]
    if a.waits_for:
        lines.append(f"- Waiting on an open dependency: {names.get(a.waits_for, a.waits_for)}. "
                     "The forecast can't finish before it does.")
    if a.risks:
        lines += ["", "**Open RAID items on this initiative**", *[f"- {r}" for r in a.risks]]
    lines += [
        "",
        "**What happens next**",
        "- The owner replies here with a recovery plan, or a decision the forum needs to take.",
        "- If this is still open when Monday's steering pack is drafted, it goes to the forum with the options.",
        "",
        f"Updated {today} by the daily early-warning check. Thresholds: below {FLOOR_PCT}%, or a drop of more "
        f"than {DROP_PTS} points in a day.",
        f"<!-- initiative: {a.initiative} -->",
    ]
    return "\n".join(lines)


def watch_body(forecast: list[dict], previous: dict[str, int], today: str) -> str:
    rows = []
    for r in sorted(forecast, key=lambda x: x["on_time_probability_pct"]):
        pct, prev = r["on_time_probability_pct"], previous.get(r["initiative"])
        delta = "" if prev is None else f"{pct - prev:+d}"
        rows.append(f"| {r['name']} | {r['target']} | {pct}% | {delta} | {r['p85']} |")
    odds = {r["initiative"]: r["on_time_probability_pct"] for r in forecast}
    return "\n".join([
        f"Daily forecast for every initiative, as of {today}. Kept up to date by the early-warning check.",
        "",
        "| Initiative | Target | Chance of target | Change since last check | Safe date (P85) |",
        "|---|---|---|---|---|",
        *rows,
        "",
        f"<!-- odds: {json.dumps(odds, sort_keys=True)} -->",
    ])


def parse_odds(body: str | None) -> dict[str, int]:
    m = _ODDS.search(body or "")
    return {k: int(v) for k, v in json.loads(m.group(1)).items()} if m else {}


def initiative_of(body: str | None) -> str | None:
    m = _INI.search(body or "")
    return m.group(1) if m else None
