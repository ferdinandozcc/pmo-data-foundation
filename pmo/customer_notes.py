"""Notes to the insurers whose go-live depended on a slipping release, drafted from a forum decision.

The point is to tell them before they find out. Each note says what we found, what we decided and what it means
for their go-live, and who they'll hear from if it changes. It doesn't share internal odds or internal work names.
Every date in a note comes from the decision memo, the decision log or the customer calendar, and the note is
checked like a steering pack. The account owner approves each one in a pull request before anything is sent.

An insurer gets a note when the memo's baseline had its go-live moving. The note follows the option the forum
chose, so if that option still moves the go-live, the note says so and gives the new date.
"""
from __future__ import annotations

import re
from datetime import date

from .planning import CUSTOMERS
from .steering import check

THIN = 14   # days between the earliest go-live and the planned one; below this the insurer hears the margin is small


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def drafts(memo: dict, decision: dict) -> list[dict]:
    chosen = next(o for o in memo["options"] if o["name"] == decision["chosen"])
    after = {c["insurer"]: c for c in chosen["customers"]}
    calendar = {c[0]: {"market": c[1], "go_live": c[2].isoformat()} for c in CUSTOMERS}
    out = []
    for before in memo["baseline"]["customers"]:
        if before["weeks_late"] == 0:
            continue                               # its go-live never moved: nothing to tell
        name = before["insurer"]
        now = after[name]
        planned = calendar[name]["go_live"]
        holds = now["weeks_late"] == 0
        margin = (date.fromisoformat(planned) - date.fromisoformat(now["earliest_go_live"])).days if holds else None
        facts = {"insurer": name, "market": calendar[name]["market"], "planned_go_live": planned,
                 "earliest_go_live": now["earliest_go_live"], "weeks_late": now["weeks_late"],
                 "margin_days": margin, "decision": {k: decision[k] for k in ("id", "date", "review_date")},
                 "initiative": memo["name"]}
        out.append({"slug": _slug(name), "facts": facts, "text": render(facts)})
    return out


def render(f: dict) -> str:
    holds = f["weeks_late"] == 0
    subject = (f"Your go-live on {f['planned_go_live']} holds" if holds else
               f"Your go-live moves to {f['earliest_go_live']}")
    meaning = (f"With that change, the release you need lets you go live from {f['earliest_go_live']}, ahead of your "
               f"planned date of {f['planned_go_live']}. Your go-live holds, and nothing is needed from you now."
               if holds else
               f"Even with that change, the earliest go-live the release allows is {f['earliest_go_live']}, after your "
               f"planned date of {f['planned_go_live']}. We would like to agree the new date with you, and the options "
               f"around it, this week.")
    note = [f"**Subject:** {subject}", "",
            f"Dear {f['insurer']} team,", "",
            f"Our delivery forecast showed that the {f['initiative'].lower()} work your implementation depends on was "
            f"unlikely to be ready for its planned release. We would rather tell you now than when a date slips.", "",
            f"On {f['decision']['date']} our portfolio forum decided to move other internal work to a later quarter "
            f"and put the team on this release. {meaning}", "",
            (f"The margin is small, so we will confirm the date with you again after our review on "
             f"{f['decision']['review_date']}. " if holds and f["margin_days"] < THIN else
             f"We review the plan on {f['decision']['review_date']}, and sooner if the forecast drops. ")
            + "If anything changes, you will hear it from me first, with options.", "",
            "Kind regards,", f"Account owner, {f['insurer']}"]
    internal = ["", "---", "", "**For the account owner, not for the insurer.** "
                + (f"The margin is {f['margin_days']} days between the earliest go-live and the planned one"
                   + (", which is thin: one slipped sprint moves the go-live. " if f["margin_days"] < THIN else ". ")
                   if holds else "The go-live still moves. Agree the new date before sending. ")
                + f"Source: decision {f['decision']['id']} in the decision log and its memo."]
    return "\n".join(note + internal) + "\n"


def grounded(note: dict) -> dict:
    return check(note["text"], note["facts"], full_pack=False)
