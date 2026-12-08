"""Seed a Jira Cloud sandbox with the portfolio's open work, so the live pipeline has something real to read.

    python -m connectors.seed_jira --dry-run     # print what would be created
    python -m connectors.seed_jira               # create it (needs JIRA_* environment variables)

Creates one epic per initiative and one story per open item (labels as described in connectors/jira.py),
moves in-progress items to In Progress, and leaves a few deliberate data-quality gaps so the checks have
something to find. Idempotent: issues that already exist (by src- label) are skipped.
"""
from __future__ import annotations

import argparse
import os

from pmo.generate import build

from . import jira
from .http import HttpError, JsonClient

BATCH = 25          # Jira allows 50 per bulk call; 25 keeps each call well inside the timeout
BULK_TIMEOUT = 120  # seconds; bulk creates are slow on a new site. A timed-out call may still have
                    # succeeded server-side, which is why reruns skip issues that already exist.


def plan(project: str) -> tuple[list[dict], list[dict]]:
    p = build()
    names = {t.id: t.name for t in p.teams}
    epics = [{"initiative": ini.id, "fields": {
        "project": {"key": project}, "issuetype": {"name": "Epic"},
        "summary": f"{ini.id} · {ini.name}", "labels": [f"initiative-{ini.id}", f"stage-{ini.stage}"]}}
        for ini in p.initiatives]
    stories = []
    for it in p.items:
        if it.done:
            continue
        labels = [f"src-{it.key}", f"team-{it.team_id}", f"sprint-{it.sprint}"]
        if "work stream label missing" not in it.source_gaps:
            labels.append(f"stream-{it.work_stream}")
        if it.release:
            labels.append(f"release-{it.release}")
        stories.append({"item": it, "fields": {
            "project": {"key": project}, "issuetype": {"name": "Story"},
            "summary": f"{it.key} · {names.get(it.team_id, it.team_id)} · {it.work_stream.replace('_', ' ')} work",
            "labels": labels}})
    return epics, stories


def _bulk(c: JsonClient, updates: list[dict]) -> list[str]:
    keys: list[str] = []
    for i in range(0, len(updates), BATCH):
        try:
            res = c.post("/rest/api/3/issue/bulk", {"issueUpdates": updates[i:i + BATCH]}, timeout=BULK_TIMEOUT)
        except TimeoutError:
            raise SystemExit(f"Jira timed out after {len(keys)} issues. Run the workflow again: it skips what exists.") from None
        keys += [x["key"] for x in res.get("issues", [])]
        print(f"  {len(keys)} of {len(updates)} created", flush=True)
        for err in res.get("errors", []):
            print("create error:", err)
    return keys


def _transition(c: JsonClient, key: str, to: str) -> None:
    options = c.get(f"/rest/api/3/issue/{key}/transitions")["transitions"]
    match = next((t for t in options if t["to"]["statusCategory"]["key"] == to), None)
    if match:
        c.post(f"/rest/api/3/issue/{key}/transitions", {"transition": {"id": match["id"]}})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    project = os.environ.get("JIRA_PROJECT", "PMO")
    epics, stories = plan(project)
    print(f"plan: {len(epics)} epics, {len(stories)} stories, "
          f"{sum(1 for s in stories if s['item'].started)} to move to In Progress")
    if args.dry_run:
        return
    c = jira.client()
    existing = jira.search(c, f"project = {project}", ["labels"])
    have = {lab for i in existing for lab in i["fields"].get("labels") or []}

    epic_keys = {}
    for e in epics:
        if f"initiative-{e['initiative']}" in have:
            continue
        epic_keys[e["initiative"]] = _bulk(c, [{"fields": e["fields"]}])[0]
    for i in existing:
        ini = jira._label(i["fields"].get("labels") or [], "initiative-")
        if ini:
            epic_keys[ini] = i["key"]

    todo = [s for s in stories if f"src-{s['item'].key}" not in have]
    pf = jira.points_field()
    updates = []
    for s in todo:
        f = dict(s["fields"])
        it = s["item"]
        if it.initiative_id in epic_keys and "epic link missing" not in it.source_gaps:
            f["parent"] = {"key": epic_keys[it.initiative_id]}
        if "no estimate" not in it.source_gaps:
            f[pf] = it.points
        updates.append({"fields": f})
    try:
        keys = _bulk(c, updates)
    except HttpError as e:                      # points field not on the create screen: fall back to labels
        if pf not in str(e):
            raise
        for u in updates:
            pts = u["fields"].pop(pf, None)
            if pts is not None:
                u["fields"]["labels"] = u["fields"]["labels"] + [f"points-{pts}"]
        keys = _bulk(c, updates)
    for key, s in zip(keys, todo, strict=False):
        if s["item"].started:
            _transition(c, key, "indeterminate")
    print(f"created {len(epic_keys)} epics and {len(keys)} stories in {project}")


if __name__ == "__main__":
    main()
