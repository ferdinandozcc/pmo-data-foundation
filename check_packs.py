"""Grounding check for steering packs (drafted by Claude Code in the weekly workflow, or by hand).

Each pack is checked against the facts it was written from: packs/<name>.facts.json, a snapshot the
weekly workflow saves next to the pack. Packs without a snapshot are checked against data/facts.json.
A pack fails if it quotes a number, a date or an identifier that isn't in its facts, leaves out an off-track or at-risk
initiative, or misses the top RAID item.

  python check_packs.py                        # every pack in packs/
  python check_packs.py packs/2026-12-08.md    # only the packs given

Decision memos in docs/decisions/ and notes to insurers in docs/customers/ are checked too, against the facts saved next to each one (what they state only, not what they cover).

Exits 1 if any pack fails, so CI blocks an ungrounded pack.
"""
import glob
import hashlib
import json
import sys
from pathlib import Path

from pmo import deciders
from pmo.steering import check


def facts_for(pack: Path, require_snapshot: bool = False) -> dict | None:
    """The facts a pack was written from. While a pack is being drafted its snapshot does not exist yet, so the newest
    facts stand in. With `--require-snapshots`, as CI runs it, a pack with no snapshot of its own is a failure: the
    newest facts are another week's and would pass or fail it for the wrong reason."""
    snapshot = pack.with_suffix(".facts.json")
    if not snapshot.exists() and require_snapshot:
        return None
    return json.loads((snapshot if snapshot.exists() else Path("data/facts.json")).read_text())


def to_read(result: dict) -> None:
    """What the pack says of one initiative that the forecast does not. It does not fail the pack. A person reads it."""
    entries = result.get("to_read", [])
    if entries:
        print(f"  WARN: {len(entries)} to read before merging. The check passed and these stop nothing.")
    for e in entries:
        if e["kind"] == "not read":
            print(f"  WARN line {e['line']}: not checked, {e['why']}: \"{e['sentence']}\"")
        else:
            print(f"  WARN line {e['line']}: {e['initiative']}, {e['kind']} written as {e['said']}, the forecast says {e['facts']}: \"{e['sentence']}\"")


def who_decides(pack: Path, facts: dict) -> None:
    """Who decides what the pack asks to have decided, as the copy of the map in map/owners.json has it. With no copy
    it says nothing. It does not fail the pack. A person reads it."""
    copy = Path("map/owners.json")
    if not copy.exists():
        return
    record = copy.with_name("owners.source.json")
    try:
        if not record.exists() or json.loads(record.read_text(encoding="utf-8")).get("sha256") != hashlib.sha256(copy.read_bytes()).hexdigest():
            print("  WARN: the copy of the map is not the file its record names. What follows is read from it all the same. Run python tools/sync_map.py --check")
        doc = json.loads(copy.read_text(encoding="utf-8"))
        things = deciders.read(doc)
        which = deciders.about(doc, json.loads(record.read_text(encoding="utf-8")) if record.exists() else None, pack.stem)
    except (ValueError, OSError) as problem:
        print(f"  WARN: the copy of the map could not be read, so who decides is not shown: {problem}")
        return
    entries = deciders.who_decides(pack.read_text(), facts, things)
    if entries:
        tally = ", ".join(f"{n} {word}" for word, n in deciders.counts(entries).items() if n)
        print(f"  WHO DECIDES, by {which} ({tally}). A line is printed only where the map names who decides or the owners differ. Owners are compared for risks only. These stop nothing.")
    for line in deciders.said(deciders.worth(entries), pack.stem):
        print(f"  WHO DECIDES {line}")


def main(paths: list[str]) -> int:
    strict = "--require-snapshots" in paths
    paths = [p for p in paths if p != "--require-snapshots"]
    packs = [Path(p) for p in paths] or [Path(p) for p in sorted(glob.glob("packs/*.md"))
                                         if not p.endswith(("README.md", "AGENT_PROMPT.md"))]
    memos = [] if paths else [Path(p) for p in sorted(glob.glob("docs/decisions/*.md") + glob.glob("docs/customers/*.md"))]
    failed = 0
    for memo in memos:
        result = check(memo.read_text(), json.loads(memo.with_suffix(".facts.json").read_text()), full_pack=False)
        print(f"{memo}: {'PASS' if result['passed'] else 'FAIL'} {json.dumps(result)}")
        to_read(result)
        failed += not result["passed"]
    for pack in packs:
        facts = facts_for(pack, strict)
        if facts is None:
            print(f"{pack}: FAIL it has no {pack.with_suffix('.facts.json').name}, the facts it was written from")
            failed += 1
            continue
        result = check(pack.read_text(), facts)
        print(f"{pack}: {'PASS' if result['passed'] else 'FAIL'} {json.dumps(result)}")
        to_read(result)
        who_decides(pack, facts)
        failed += not result["passed"]
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
