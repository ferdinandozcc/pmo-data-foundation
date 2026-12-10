"""Customer requests: a one-off, a reusable capability or a product feature. Standard library only.

Three questions decide the route, in code, so the same request gets the same answer whoever asks:
  1. How many insurers want it?    (the one who asked, plus those who asked for the same thing)
  2. Does it change the core platform's data or processes?
  3. Does it need AI?               (if yes, it also goes in the AI register before it is built)

  one insurer,  no core change  -> One-off: built and billed by the implementation team
  several,      no core change  -> Reusable capability: an agent if it needs AI, an accelerator if not
  several,      core change     -> Product feature: into the roadmap through the portfolio forum
  one insurer,  core change     -> Forum decides: a core change for one customer is a fork risk

The effort a reusable route saves is the effort each further insurer would otherwise have paid for again.
"""
from __future__ import annotations

import json
from pathlib import Path

REQUESTS = Path("data/requests.json")
ROUTES = {
    "One-off": "Built and billed by the implementation team for this insurer only",
    "Reusable capability": "Built once on the platform and offered to every insurer who needs it",
    "Product feature": "Into the product roadmap through the portfolio forum, planned against capacity",
    "Forum decides": "A core change for one insurer: the forum weighs the fork risk against the deal",
}


def load(path: Path = REQUESTS) -> dict:
    return json.loads(path.read_text()) if path.exists() else {"requests": []}


def route(r: dict) -> dict:
    insurers = 1 + len(r.get("also_asked_by", []))
    if r["touches_core"]:
        name = "Product feature" if insurers > 1 else "Forum decides"
    else:
        name = "Reusable capability" if insurers > 1 else "One-off"
    form = ("agent" if r["needs_ai"] else "accelerator") if name == "Reusable capability" else None
    saved = r["effort_weeks"] * (insurers - 1) if name in ("Reusable capability", "Product feature") else 0
    return {**r, "insurers": insurers, "route": name, "form": form, "what_happens": ROUTES[name],
            "ai_register": r["needs_ai"], "weeks_saved": saved}


def triage(data: dict) -> dict:
    rows = [route(r) for r in data.get("requests", [])]
    by: dict[str, int] = {}
    for r in rows:
        by[r["route"]] = by.get(r["route"], 0) + 1
    return {"rows": rows, "routes": by, "weeks_saved": sum(r["weeks_saved"] for r in rows),
            "to_ai_register": [r["id"] for r in rows if r["ai_register"]], "note": data.get("note", "")}


def customer_decisions(log: list[dict]) -> dict:
    """For each insurer, the go-live under the option the forum chose, read from that decision's memo facts.
    The forecast table shows the plan before the decision reaches Jira; this shows what the decision commits to."""
    out: dict[str, dict] = {}
    for d in log:
        if d.get("reviewed"):
            continue
        facts = Path(d["memo"]).with_suffix(".facts.json")
        if not facts.exists():
            continue
        memo = json.loads(facts.read_text())
        chosen = next((o for o in memo.get("options", []) if o.get("name") == d["chosen"]), None)
        for c in (chosen or {}).get("customers", []):
            out[c["insurer"]] = {"decision": d["id"], "date": d["date"], "earliest_go_live": c["earliest_go_live"],
                                 "weeks_late": c["weeks_late"]}
    return out
