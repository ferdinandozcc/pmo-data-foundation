"""Rebuilds the whole PMO output from source data: dataset, facts, steering pack and dashboard.

  python build.py            # template narrative (no API key needed)
  PMO_MODE=llm python build.py   # narrative written by Claude, then checked
"""
import json, os, sys
from pmo.generate import build, to_json
from pmo.steering import build_pack
from pmo.dashboard import render

p = build()
os.makedirs("data", exist_ok=True); os.makedirs("docs", exist_ok=True)
to_json(p, "data/portfolio.json")
pack = build_pack(p, use_llm=os.getenv("PMO_MODE") == "llm")
json.dump(pack["facts"], open("data/facts.json", "w"), indent=1, default=str)
open("docs/steering-pack.md", "w").write("# Steering pack (draft for human review)\n\n" + pack["narrative"] +
                                         "\n\nGrounding check: " + json.dumps(pack["check"]) + "\n")
open("docs/index.html", "w").write(render(pack, p.target_split))
print(pack["narrative"]); print("check:", pack["check"])
sys.exit(0 if pack["check"]["passed"] else 1)
