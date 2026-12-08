"""Grounding check for steering packs drafted outside this repo (for example by an AI agent on a schedule).

Every file in packs/*.md is checked against data/facts.json with the same rule as the build:
no number or date that isn't in the facts, every off-track or at-risk initiative named, the top RAID item covered.
CI runs this on every pull request, so an agent-drafted pack can't be merged unless it is grounded.

  python check_packs.py            # checks every pack, exits 1 if any fails
"""
import glob
import json
import sys

from pmo.steering import check

facts = json.load(open("data/facts.json"))
failed = 0
for path in sorted(glob.glob("packs/*.md")):
    if path.endswith(("README.md", "AGENT_PROMPT.md")):
        continue
    result = check(open(path).read(), facts)
    print(f"{path}: {'PASS' if result['passed'] else 'FAIL'} {json.dumps(result)}")
    failed += not result["passed"]
sys.exit(1 if failed else 0)
