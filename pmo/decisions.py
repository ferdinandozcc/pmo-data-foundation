"""Decision log: what the forum decided, why, who decided, when to look again, and the actions that follow.

A decision isn't finished when it's made; it's finished when its actions close. The log is a reviewed file
(docs/decisions/log.json), changed only through pull requests, so every entry has an approver and a history.
Code checks each entry: the choice is one of the memo's options, the reasons quote no number the memo doesn't
contain, and every action has an owner and a due date. The dashboard flags overdue actions and decisions due
for review, so the forum starts with what it already decided and hasn't finished.

Owners are roles, not people (docs/adr/0004).
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .steering import check

LOG = Path("docs/decisions/log.json")
REQUIRED = ("id", "date", "forum", "decided_by", "question", "options", "chosen", "why", "review_date", "actions")


def load(path: Path = LOG) -> list[dict]:
    return json.loads(path.read_text()) if path.exists() else []


def validate(entries: list[dict], root: Path = Path(".")) -> list[str]:
    """Every problem with the log, as one line each. An empty list means the log can be trusted."""
    errors, ids = [], set()
    for d in entries:
        did = d.get("id", "?")
        errors += [f"{did}: missing {k}" for k in REQUIRED if not d.get(k)]
        if did in ids:
            errors.append(f"{did}: duplicate id")
        ids.add(did)
        if d.get("chosen") and d.get("options") and d["chosen"] not in d["options"]:
            errors.append(f"{did}: chosen option is not one of the options")
        if d.get("review_date") and d.get("date") and d["review_date"] <= d["date"]:
            errors.append(f"{did}: review date must come after the decision")
        if d.get("memo"):
            facts = (root / d["memo"]).with_suffix(".facts.json")
            if not facts.exists():
                errors.append(f"{did}: memo facts not found at {facts}")
            else:
                memo = json.loads(facts.read_text())
                names = [o["name"] for o in memo["options"]]
                if d.get("options") and d["options"] != names:
                    errors.append(f"{did}: options differ from the memo's")
                result = check(d.get("why", ""), memo, full_pack=False)
                if not result["passed"]:
                    errors.append(f"{did}: the reasons quote numbers not in the memo {result['ungrounded_numbers']}")
        for a in d.get("actions", []):
            for k in ("id", "action", "owner", "due"):
                if not a.get(k):
                    errors.append(f"{did}: action {a.get('id', '?')} missing {k}")
    return errors


def status(entries: list[dict], today: date) -> dict:
    """Open and overdue actions, and decisions due for review, as of today."""
    t = today.isoformat()
    rows, actions = [], []
    for d in entries:
        open_ = [a for a in d["actions"] if not a.get("done")]
        overdue = [a for a in open_ if a["due"] < t]
        review_due = not d.get("reviewed") and d["review_date"] <= t
        state = ("review due" if review_due else "actions overdue" if overdue else
                 "in progress" if open_ else "done")
        rows.append({"id": d["id"], "date": d["date"], "question": d["question"], "chosen": d["chosen"],
                     "why": d["why"], "decided_by": d["decided_by"], "memo": d.get("memo"),
                     "review_date": d["review_date"], "review_trigger": d.get("review_trigger"),
                     "state": state, "open_actions": len(open_), "overdue_actions": len(overdue)})
        for a in d["actions"]:
            st = "done" if a.get("done") else "overdue" if a["due"] < t else "open"
            actions.append({**a, "decision": d["id"], "state": st,
                            "days_overdue": (today - date.fromisoformat(a["due"])).days if st == "overdue" else 0})
    actions.sort(key=lambda a: ({"overdue": 0, "open": 1, "done": 2}[a["state"]], a["due"]))
    return {"as_of": t, "decisions": rows, "actions": actions,
            "open": sum(1 for a in actions if a["state"] != "done"),
            "overdue": sum(1 for a in actions if a["state"] == "overdue"),
            "reviews_due": sum(1 for r in rows if r["state"] == "review due")}
