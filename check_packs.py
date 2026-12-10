"""Grounding check for steering packs (drafted by Claude Code in the weekly workflow, or by hand).

Each pack is checked against the facts it was written from: packs/<name>.facts.json, a snapshot the
weekly workflow saves next to the pack. Packs without a snapshot are checked against data/facts.json.
A pack fails if it quotes a number or date that isn't in its facts, leaves out an off-track or at-risk
initiative, or misses the top RAID item.

  python check_packs.py                        # every pack in packs/
  python check_packs.py packs/2026-12-08.md    # only the packs given

Decision memos in docs/decisions/ and notes to insurers in docs/customers/ are checked too, against the facts saved next to each one (numbers only).

Exits 1 if any pack fails, so CI blocks an ungrounded pack.
"""
import glob
import json
import sys
from pathlib import Path

from pmo.steering import check


def facts_for(pack: Path) -> dict:
    snapshot = pack.with_suffix(".facts.json")
    return json.loads((snapshot if snapshot.exists() else Path("data/facts.json")).read_text())


def main(paths: list[str]) -> int:
    packs = [Path(p) for p in paths] or [Path(p) for p in sorted(glob.glob("packs/*.md"))
                                         if not p.endswith(("README.md", "AGENT_PROMPT.md"))]
    memos = [] if paths else [Path(p) for p in sorted(glob.glob("docs/decisions/*.md") + glob.glob("docs/customers/*.md"))]
    failed = 0
    for memo in memos:
        result = check(memo.read_text(), json.loads(memo.with_suffix(".facts.json").read_text()), full_pack=False)
        print(f"{memo}: {'PASS' if result['passed'] else 'FAIL'} {json.dumps(result)}")
        failed += not result["passed"]
    for pack in packs:
        result = check(pack.read_text(), facts_for(pack))
        print(f"{pack}: {'PASS' if result['passed'] else 'FAIL'} {json.dumps(result)}")
        failed += not result["passed"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
