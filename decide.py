"""Write the decision memo for one initiative to docs/decisions/, and check it like a steering pack.

  python decide.py I5                      # recorded dataset
  PMO_SOURCE=jira python decide.py I5      # live Jira overlay (the Decision memo workflow runs this)

Exits 1 if the memo quotes a number or date that isn't in the memo's own facts.
"""
import json
import os
import sys
from datetime import date
from pathlib import Path

from pmo.decision import decision_memo, render
from pmo.generate import build
from pmo.steering import check


def main(initiative: str) -> int:
    p = build()
    if os.getenv("PMO_SOURCE") == "jira":
        from connectors import jira
        if jira.configured():
            print("jira:", jira.pull(p))
    memo = decision_memo(p, initiative)
    text = render(memo)
    result = check(text, memo, full_pack=False)
    out = Path("docs/decisions")
    out.mkdir(parents=True, exist_ok=True)
    stem = out / f"{date.today().isoformat()}-{memo['initiative']}"
    stem.with_suffix(".md").write_text(text + f"\nGrounding check: {json.dumps(result)}\n")
    stem.with_suffix(".facts.json").write_text(json.dumps(memo, indent=1, default=str))
    print(text)
    print("check:", result)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "I5"))
