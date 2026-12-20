"""The heartbeat: by the time the client's working day starts, did today's daily job succeed?

A green job that runs in the afternoon is a failed service for a morning warning. The scheduler on GitHub started
the daily jobs 6 to 20 hours late in December 2026, so this check exists. If the job hasn't succeeded by the deadline,
the heartbeat opens (or updates) one issue for the approver's team and starts the job itself.

It runs on a schedule too, so it can be late for the same reason. For a real client, point an external scheduler at
the repository_dispatch trigger (docs/production/RUNBOOK.md) and the heartbeat no longer depends on GitHub's timing.

    python -m operate.heartbeat --file ledger/runs.jsonl --client example --job early-warning
    python -m operate.heartbeat ... --drill     # any day, any time: test the alarm end to end, marked as a drill
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import UTC, datetime
from pathlib import Path

from .client import Client, load
from .ledger import _parse_ts, read

LABEL, DRILL_LABEL = "heartbeat", "heartbeat-drill"


def check(rows: list[dict], job: str, client: Client, now: datetime, drill: bool = False) -> dict:
    """drill=True ignores the weekend and the deadline, so the alarm can be tested end to end on any day."""
    local_now = now.astimezone(client.tz)
    if local_now.weekday() >= 5 and not drill:
        return {"job": job, "state": "weekend"}
    today = local_now.date()
    ok = [r for r in rows if r["job"] == job and r["status"] == "success"
          and _parse_ts(r["started"]).astimezone(client.tz).date() == today]
    deadline = client.day_starts
    hh, mm = (int(x) for x in deadline.split(":"))
    if ok:
        return {"job": job, "state": "ok", "ran_at": _parse_ts(ok[0]["started"]).astimezone(client.tz).strftime("%H:%M")}
    if (local_now.hour, local_now.minute) < (hh, mm) and not drill:
        return {"job": job, "state": "not_due", "deadline": deadline}
    return {"job": job, "state": "missing", "deadline": deadline, "date": today.isoformat(), "drill": drill}


def raise_alarm(result: dict, client: Client, repo: str, workflow: str) -> None:   # pragma: no cover - network
    from connectors.http import JsonClient
    c = JsonClient("https://api.github.com", bearer=os.environ["GITHUB_TOKEN"])
    drill = result.get("drill", False)
    label = DRILL_LABEL if drill else LABEL
    title = ("Drill: " if drill else "") + f"{result['job']} had not run by {result['deadline']} on {result['date']}"
    body = (f"The {result['job']} job had not succeeded by {result['deadline']} {client.timezone}, when {client.name}'s "
            f"working day starts. The heartbeat has started it now.{' This is a drill, started by hand to test the alarm: close it once the restarted run shows in the ledger.' if drill else ''} If this happens twice in a week, move the trigger "
            f"to the external scheduler (docs/production/RUNBOOK.md).\n\nFor: {client.approver_role}")
    open_ = [i for i in (c.get(f"/repos/{repo}/issues?state=open&labels={label}&per_page=50") or []) if "pull_request" not in i]
    if open_:
        c.post(f"/repos/{repo}/issues/{open_[0]['number']}/comments", {"body": title})
    else:
        c.post(f"/repos/{repo}/issues", {"title": title, "body": body, "labels": [label]})
    c.post(f"/repos/{repo}/actions/workflows/{workflow}/dispatches", {"ref": "main"})


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m operate.heartbeat")
    ap.add_argument("--file", type=Path, required=True)
    ap.add_argument("--client", required=True)
    ap.add_argument("--job", default="early-warning")
    ap.add_argument("--workflow", default="early-warning.yml")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--drill", action="store_true")
    a = ap.parse_args(argv)
    client = load(a.client)
    result = check(read(a.file), a.job, client, datetime.now(UTC), drill=a.drill)
    print(json.dumps(result))
    if result["state"] == "missing" and not a.dry_run and os.environ.get("GITHUB_REPOSITORY"):
        raise_alarm(result, client, os.environ["GITHUB_REPOSITORY"], a.workflow)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
