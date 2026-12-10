"""Draft the notes to insurers whose go-live depended on a decision, and check them like a steering pack.

  python notes.py D1        # notes for the decision D1 in docs/decisions/log.json

Writes docs/customers/<decision date>-<insurer>.md with a .facts.json next to each. Exits 1 if a note quotes a
number or date that isn't in its facts. Nothing is sent: the account owner approves each note in a pull request.
"""
import json
import sys
from pathlib import Path

from pmo.customer_notes import drafts, grounded
from pmo.decisions import load


def main(decision_id: str) -> int:
    decision = next(d for d in load() if d["id"] == decision_id)
    memo = json.loads(Path(decision["memo"]).with_suffix(".facts.json").read_text())
    out = Path("docs/customers")
    out.mkdir(parents=True, exist_ok=True)
    failed = 0
    for n in drafts(memo, decision):
        stem = out / f"{decision['date']}-{n['slug']}"
        stem.with_suffix(".md").write_text(n["text"])
        stem.with_suffix(".facts.json").write_text(json.dumps(n["facts"], indent=1))
        result = grounded(n)
        print(f"{stem}.md: {'PASS' if result['passed'] else 'FAIL'} {json.dumps(result)}")
        failed += not result["passed"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "D1"))
