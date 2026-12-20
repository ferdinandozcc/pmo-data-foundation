"""The operations ledger: one line per scheduled job run, kept on its own branch (ops-ledger) so main stays clean.

What it answers, from day one of a real client: did every job run, did it run in time for the working day, how late
was the scheduler, what failed and what it cost. Numbers about runs, never about people.

    python -m operate.ledger record --file ledger/runs.jsonl --job early-warning --status success \
        --started 2027-01-11T05:52:10Z --trigger schedule --schedule-utc 05:47
    python -m operate.ledger summary --file ledger/runs.jsonl --client example
"""
from __future__ import annotations

import argparse
import json
import statistics
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from .client import Client, load

STATUSES = ("success", "failure", "cancelled")


def _parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(UTC)


def entry(job: str, status: str, started: str, trigger: str, schedule_utc: str | None = None,
          finished: str | None = None, cost_usd: float = 0.0, run_url: str = "") -> dict:
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}, got {status!r}")
    st = _parse_ts(started)
    fin = _parse_ts(finished) if finished else datetime.now(UTC)
    row = {"job": job, "status": status, "trigger": trigger, "started": st.isoformat(timespec="seconds"),
           "seconds": max(0, round((fin - st).total_seconds())), "cost_usd": round(cost_usd, 4), "run_url": run_url}
    if trigger == "schedule" and schedule_utc:
        hh, mm = (int(x) for x in schedule_utc.split(":"))
        due = datetime.combine(st.date(), time(hh, mm), UTC)
        if due > st:                       # a run that starts after midnight belongs to the day before
            due -= timedelta(days=1)
        row["scheduled_for"] = due.isoformat(timespec="seconds")
        row["delay_minutes"] = round((st - due).total_seconds() / 60)
    return row


def append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")


def read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def weekdays(start: date, end: date) -> list[date]:
    days, d = [], start
    while d <= end:
        if d.weekday() < 5:
            days.append(d)
        d += timedelta(days=1)
    return days


def summary(rows: list[dict], job: str, client: Client, start: date, end: date) -> dict:
    """Completion and timeliness of one daily job over the weekdays from start to end, in the client's timezone."""
    hh, mm = client.day_starts.split(":")
    deadline = time(int(hh), int(mm))
    mine = [r for r in rows if r["job"] == job]
    by_day: dict[date, list[dict]] = {}
    for r in mine:
        local = _parse_ts(r["started"]).astimezone(client.tz)
        by_day.setdefault(local.date(), []).append(r)
    expected = weekdays(start, end)
    done = [d for d in expected if any(r["status"] == "success" for r in by_day.get(d, []))]
    on_time = [d for d in done if any(r["status"] == "success" and _parse_ts(r["started"]).astimezone(client.tz).time() <= deadline
                                       for r in by_day.get(d, []))]
    delays = [r["delay_minutes"] for r in mine if "delay_minutes" in r]
    return {
        "job": job, "from": start.isoformat(), "to": end.isoformat(), "weekdays": len(expected),
        "completed": len(done), "completion_pct": round(100 * len(done) / len(expected), 1) if expected else None,
        "on_time": len(on_time), "on_time_pct": round(100 * len(on_time) / len(expected), 1) if expected else None,
        "failures": sum(r["status"] == "failure" for r in mine),
        "missed_days": [d.isoformat() for d in expected if d not in done],
        "median_scheduler_delay_minutes": statistics.median(delays) if delays else None,
        "max_scheduler_delay_minutes": max(delays) if delays else None,
        "cost_usd": round(sum(r.get("cost_usd", 0.0) for r in mine), 4),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m operate.ledger")
    sub = ap.add_subparsers(dest="cmd", required=True)
    rec = sub.add_parser("record")
    rec.add_argument("--file", type=Path, required=True)
    rec.add_argument("--job", required=True)
    rec.add_argument("--status", required=True)
    rec.add_argument("--started", required=True)
    rec.add_argument("--trigger", required=True)
    rec.add_argument("--schedule-utc")
    rec.add_argument("--cost-usd", type=float, default=0.0)
    rec.add_argument("--run-url", default="")
    s = sub.add_parser("summary")
    s.add_argument("--file", type=Path, required=True)
    s.add_argument("--client", required=True)
    s.add_argument("--job", default="early-warning")
    s.add_argument("--days", type=int, default=28)
    a = ap.parse_args(argv)
    if a.cmd == "record":
        row = entry(a.job, a.status, a.started, a.trigger, a.schedule_utc, cost_usd=a.cost_usd, run_url=a.run_url)
        append(a.file, row)
        print(json.dumps(row))
        return 0
    client = load(a.client)
    end = datetime.now(client.tz).date()
    print(json.dumps(summary(read(a.file), a.job, client, end - timedelta(days=a.days - 1), end), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
