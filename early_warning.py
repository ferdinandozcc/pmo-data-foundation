"""Daily early-warning check on the live forecast.

  python early_warning.py --dry-run     # print what it would open or update, touch nothing
  PMO_SOURCE=jira python early_warning.py   # live Jira, opens or updates issues (needs GITHUB_TOKEN)

An initiative gets one issue for its owner when its chance of hitting the target date is below 50%, or has
fallen more than 10 points since the last check. The issue is updated in place each day, and gets a comment
when the odds move. A recovered initiative gets a comment; the owner closes the issue.
"""
from __future__ import annotations

import os
import sys
from datetime import date

from pmo.early_warning import ALERT_LABEL, WATCH_LABEL, alert_body, alert_title, evaluate, parse_odds, watch_body
from pmo.forecast import forecast
from pmo.generate import build


def run(issues, p, today: str, dry_run: bool = False) -> dict:
    fc = forecast(p)
    owners = {i.id: i.owner for i in p.initiatives}
    names = {i.id: i.name for i in p.initiatives}
    risks: dict[str, list[str]] = {}
    for r in sorted(p.risks, key=lambda r: -r.probability * r.impact):
        if not r.closed:
            risks.setdefault(r.initiative_id, []).append(f"{r.id} ({r.kind}, owner {r.owner}): {r.description}")

    watch = issues.watch() if issues else None
    previous = parse_odds(watch["body"]) if watch else {}
    alerts = evaluate(fc, previous, owners, risks)
    open_alerts = issues.alerts() if issues else {}
    log = {"opened": [], "updated": [], "recovered": [], "alerts": [a.initiative for a in alerts]}

    for a in alerts:
        title, body = alert_title(a), alert_body(a, today, names)
        existing = open_alerts.get(a.initiative)
        if dry_run or not issues:
            print(f"[dry run] {'update' if existing else 'open'}: {title}")
            continue
        if existing:
            issues.update(existing["number"], title, body)
            if a.previous is not None and a.previous != a.pct:
                issues.comment(existing["number"], f"Odds moved from {a.previous}% to {a.pct}% today.")
            log["updated"].append(a.initiative)
        else:
            issues.create(title, body, ALERT_LABEL)
            log["opened"].append(a.initiative)

    alerted = {a.initiative for a in alerts}
    for iid, issue in open_alerts.items():
        if iid in alerted:
            continue
        row = next((r for r in fc if r["initiative"] == iid), None)
        msg = (f"Back above the floor: {row['on_time_probability_pct']}% chance of {row['target']} today. "
               "The owner can close this issue if the recovery holds." if row else
               "No longer in the forecast (finished or out of scope). The owner can close this issue.")
        if dry_run:
            print(f"[dry run] recovered: {iid}")
        else:
            issues.comment(issue["number"], msg)
        log["recovered"].append(iid)

    wbody = watch_body(fc, previous, today)
    if dry_run or not issues:
        print(wbody)
    elif watch:
        issues.update(watch["number"], watch["title"], wbody)
    else:
        from connectors.issues import WATCH_TITLE
        issues.create(WATCH_TITLE, wbody, WATCH_LABEL)
    return log


def main() -> int:
    dry = "--dry-run" in sys.argv
    p = build()
    if os.getenv("PMO_SOURCE") == "jira":
        from connectors import jira
        if jira.configured():
            print("jira:", jira.pull(p))
    issues = None
    if not dry and os.getenv("GITHUB_TOKEN") and os.getenv("GITHUB_REPOSITORY"):
        from connectors.issues import Issues
        issues = Issues(os.environ["GITHUB_REPOSITORY"])
    log = run(issues, p, date.today().isoformat(), dry_run=dry or issues is None)
    print(log)
    return 0


if __name__ == "__main__":
    sys.exit(main())
