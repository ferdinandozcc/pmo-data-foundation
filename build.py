"""Rebuilds the whole PMO output from source data: dataset, facts, steering pack and dashboard.

  python build.py                    # recorded dataset, template narrative (no keys, no network)
  PMO_SOURCE=jira python build.py    # overlay live Jira state (needs JIRA_* variables)
  PMO_DORA=live python build.py      # DORA from GitHub Actions for the demo repos
  PMO_MODE=llm python build.py       # narrative written by Claude, then checked

Exits 1 if the narrative fails the grounding check, so CI blocks an ungrounded pack.
"""
import datetime
import hashlib
import json
import os
import sys

from pmo import ai_ledger, decisions, intake, operating, planning, signals
from pmo.dashboard import render
from pmo.generate import build, to_json
from pmo.premortem import premortem
from pmo.steering import build_pack

DORA_REPOS = os.getenv("DORA_REPOS", "ferdinandozcc/pmo-data-foundation,ferdinandozcc/product-ops-cockpit").split(",")

p = build()
sources = {"Portfolio history": "recorded dataset (fictional core-insurance software vendor)"}

if os.getenv("PMO_SOURCE") == "jira":
    from connectors import jira
    if jira.configured():
        summary = jira.pull(p)
        sources["Jira Cloud"] = (f"live: {summary['jira_issues']} issues, {summary['mirrored']} mirrored, "
                                 f"{summary['created_in_jira']} created in Jira, {summary['with_gaps']} with data gaps")
        print("jira:", summary)
    else:
        sources["Jira Cloud"] = "not configured in this run"

dora = None
if os.getenv("PMO_DORA") == "live":
    from connectors import github
    try:
        dora = github.collect(DORA_REPOS)
        sources["GitHub Actions"] = f"live: deploys of {', '.join(r.split('/')[-1] for r in DORA_REPOS)}"
    except Exception as e:  # the dashboard must still build when GitHub is unreachable
        sources["GitHub Actions"] = f"unavailable in this run ({type(e).__name__})"
elif os.path.exists("data/dora.json"):
    dora = json.load(open("data/dora.json"))
    sources["GitHub Actions"] = f"last live pull, {dora['window']['to']}"

os.makedirs("data", exist_ok=True)
os.makedirs("docs", exist_ok=True)
to_json(p, "data/portfolio.json")
pack = build_pack(p, use_llm=os.getenv("PMO_MODE") == "llm")
json.dump(pack["facts"], open("data/facts.json", "w"), indent=1, default=str)
open("docs/steering-pack.md", "w").write("# Steering pack (draft for human review)\n\n" + pack["narrative"] +
                                         "\n\nGrounding check: " + json.dumps(pack["check"]) + "\n")
if dora:
    json.dump(dora, open("data/dora.json", "w"), indent=1)
fc = pack["facts"]["forecast"]
ext = {"okr": planning.okr_roadmap(p, fc), "scenarios": planning.scenarios(p), "skills": planning.skill_capacity(p),
       "releases": planning.release_plan(p, fc), "data_quality": operating.data_quality(p),
       "customers": planning.customer_impact(p, fc)}
worst = min(fc, key=lambda x: x["on_time_probability_pct"])
ext["premortem"] = premortem(p, fc, worst["initiative"])
ext["warnings"] = signals.early_warning(p, fc)
ext["raid_drafts"] = signals.raid_drafts(p, ext["warnings"])
ext["views"] = operating.stakeholder_views(pack["facts"], ext)
log = decisions.load()
log_errors = decisions.validate(log)
for e in log_errors:
    print("decision log:", e)
ext["decisions"] = decisions.status(log, datetime.date.today())
ext["customer_decisions"] = intake.customer_decisions(log)
ext["requests"] = intake.triage(intake.load())
reg, runs = ai_ledger.load()
ext["ai_ledger"] = ai_ledger.ledger(reg, runs, pack["facts"]["ai_impact"])
ext["dora"], ext["sources"] = dora, sources
with open("packs/replay.json", encoding="utf-8") as kept:      # the kept verdicts of the check, shown on the page as they are
    ext["replay"] = json.load(kept)
json.dump({k: v for k, v in ext.items() if k not in ("dora", "sources", "replay")}, open("data/operating.json", "w"),
          indent=1, default=str)
# What the page needs and no other file holds. render.py reads it, so the page can be rendered again without this build.
json.dump({"schema": 1, "sources": sources, "target_split": p.target_split,
           "narrative_sha256": hashlib.sha256(pack["narrative"].encode("utf-8")).hexdigest()}, open("data/page.json", "w"), indent=1)
open("docs/index.html", "w").write(render(pack, p.target_split, ext))
print(pack["narrative"])
print("check:", pack["check"])
sys.exit(0 if pack["check"]["passed"] and not log_errors else 1)
