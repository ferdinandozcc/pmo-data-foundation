"""Jira Cloud connector: current state from Jira, history from the recorded dataset.

Jira is the system of record for what is true *now*: status, estimate, team, work stream, epic.
A sandbox Jira can't hold the 20 sprints of history the forecasts need (Jira sets created and
resolved dates itself), so history before the sandbox existed comes from the recorded dataset,
and every issue's live state is overlaid on it. See docs/adr/0006-live-and-recorded-sources.md.

Labels carry the fields a free Jira site doesn't have:
  src-POL-12      the recorded item this issue mirrors (absent for issues created by hand in Jira)
  team-T1         the delivery team
  stream-support  the work stream (strategic | support | tech_debt | training | unplanned)
  sprint-14       the sprint it was committed to
  release-R3      the release
Points come from JIRA_POINTS_FIELD (default customfield_10016, "Story point estimate") or a points-N label.
The epic (parent) carries an initiative-I1 label.

    python -m connectors.jira            # pull and print a summary (needs JIRA_* environment variables)
"""
from __future__ import annotations

import os
from dataclasses import replace
from datetime import date
from typing import Any

from pmo.model import WORK_STREAMS, Item, Portfolio

from .http import JsonClient

FIELDS = ["summary", "status", "labels", "parent", "created", "resolutiondate", "issuetype", "statuscategorychangedate"]


def configured() -> bool:
    return all(os.environ.get(k) for k in ("JIRA_BASE_URL", "JIRA_EMAIL", "JIRA_API_TOKEN"))


def client() -> JsonClient:
    return JsonClient(os.environ["JIRA_BASE_URL"], basic=(os.environ["JIRA_EMAIL"], os.environ["JIRA_API_TOKEN"]))


def points_field() -> str:
    return os.environ.get("JIRA_POINTS_FIELD", "customfield_10016")


def search(c: JsonClient, jql: str, fields: list[str]) -> list[dict]:
    """All issues for a JQL query, following nextPageToken pagination (POST /rest/api/3/search/jql)."""
    issues, token = [], None
    while True:
        body: dict[str, Any] = {"jql": jql, "fields": fields, "maxResults": 100}
        if token:
            body["nextPageToken"] = token
        page = c.post("/rest/api/3/search/jql", body)
        issues += page.get("issues", [])
        token = page.get("nextPageToken")
        if page.get("isLast", True) or not token:
            return issues


def _label(labels: list[str], prefix: str) -> str | None:
    for lab in labels:
        if lab.startswith(prefix):
            return lab[len(prefix):]
    return None


def _day(ts: str | None) -> date | None:
    return date.fromisoformat(ts[:10]) if ts else None


def to_item(issue: dict, epic_initiative: dict[str, str], recorded: dict[str, Item], today: date) -> Item:
    """Map one Jira issue to an Item, overlaying its live state on the recorded item it mirrors."""
    f = issue["fields"]
    labels = f.get("labels") or []
    category = (f.get("status") or {}).get("statusCategory", {}).get("key", "new")   # new | indeterminate | done
    src = _label(labels, "src-")
    base = recorded.get(src) if src else None

    pts = f.get(points_field())
    if pts is None and _label(labels, "points-"):
        pts = int(_label(labels, "points-") or 0)
    stream = _label(labels, "stream-")
    parent = (f.get("parent") or {}).get("key")
    initiative = epic_initiative.get(parent) if parent else None

    gaps = []                                   # the same rules a Jira Automation rule set would enforce
    if pts is None:
        gaps.append("no estimate")
    if stream not in WORK_STREAMS:
        gaps.append("work stream label missing")
    if initiative is None and stream == "strategic":
        gaps.append("epic link missing")

    changed = _day(f.get("statuscategorychangedate")) or today
    started = base.started if base else None
    done = base.done if base else None
    if category == "indeterminate" and not started:
        started = changed
    if category == "done":
        done = done or _day(f.get("resolutiondate")) or changed
        started = started or changed
    if category != "done":
        done = None                              # reopened in Jira: Jira wins
    if done and not started:
        gaps.append("resolved without a start date")

    common: dict[str, Any] = dict(points=int(pts or 0), work_stream=stream if stream in WORK_STREAMS else "unplanned",
                  initiative_id=initiative, started=started, done=done, source_gaps=gaps)
    if base:
        return replace(base, **common)
    return Item(key=issue["key"], team_id=_label(labels, "team-") or "T1",
                sprint=int(_label(labels, "sprint-") or 0), created=_day(f.get("created")) or today,
                release=_label(labels, "release-"), **common)


def overlay(p: Portfolio, issues: list[dict], epics: list[dict], today: date) -> dict:
    """Replace the recorded state of every mirrored item with Jira's, and add items created in Jira."""
    epic_initiative: dict[str, str] = {}
    for e in epics:
        ini = _label(e["fields"].get("labels") or [], "initiative-")
        if ini:
            epic_initiative[e["key"]] = ini
    recorded = {i.key: i for i in p.items}
    updated: dict[str, Item] = {}
    added = []
    for issue in issues:
        item = to_item(issue, epic_initiative, recorded, today)
        if item.key in recorded:
            updated[item.key] = item
        else:
            added.append(item)
    p.items = [updated.get(i.key, i) for i in p.items] + added
    return {"jira_issues": len(issues), "mirrored": len(updated), "created_in_jira": len(added),
            "with_gaps": sum(1 for i in list(updated.values()) + added if i.source_gaps)}


def pull(p: Portfolio, project: str | None = None, today: date | None = None) -> dict:
    project = project or os.environ.get("JIRA_PROJECT", "PMO")
    c = client()
    fields = FIELDS + [points_field()]
    epics = search(c, f"project = {project} AND issuetype = Epic", ["labels", "summary"])
    issues = search(c, f"project = {project} AND issuetype != Epic ORDER BY key", fields)
    return overlay(p, issues, epics, today or date.today())


if __name__ == "__main__":
    from pmo.generate import build
    portfolio = build()
    print(pull(portfolio))
