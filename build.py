"""Rebuilds the whole PMO output from source data: dataset, facts, steering pack and dashboard.

  python build.py            # template narrative (no API key needed)
  PMO_MODE=llm python build.py   # narrative written by Claude, then checked
"""
import json, os, sys
from pmo.generate import build, to_json
from pmo.steering import build_pack
from pmo.dashboard import render
from pmo import planning, signals, operating

p = build()
os.makedirs("data", exist_ok=True); os.makedirs("docs", exist_ok=True)
to_json(p, "data/portfolio.json")
pack = build_pack(p, use_llm=os.getenv("PMO_MODE") == "llm")
json.dump(pack["facts"], open("data/facts.json", "w"), indent=1, default=str)
open("docs/steering-pack.md", "w").write("# Steering pack (draft for human review)\n\n" + pack["narrative"] +
                                         "\n\nGrounding check: " + json.dumps(pack["check"]) + "\n")
fc = pack["facts"]["forecast"]
ext = {"okr": planning.okr_roadmap(p, fc), "scenarios": planning.scenarios(p), "skills": planning.skill_capacity(p),
       "releases": planning.release_plan(p, fc), "data_quality": operating.data_quality(p)}
ext["warnings"] = signals.early_warning(p, fc)
ext["raid_drafts"] = signals.raid_drafts(p, ext["warnings"])
ext["views"] = operating.stakeholder_views(pack["facts"], ext)
json.dump(ext, open("data/operating.json", "w"), indent=1, default=str)
open("docs/index.html", "w").write(render(pack, p.target_split, ext))
print(pack["narrative"]); print("check:", pack["check"])
sys.exit(0 if pack["check"]["passed"] else 1)
