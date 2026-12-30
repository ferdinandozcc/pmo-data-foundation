"""A Claude Code PreToolUse hook: the coding agent gets the same limits as the PMO it builds.

Claude Code sends the tool call as JSON on stdin. Exit 2 refuses it before it runs, and the reason on stderr goes back
to the model. Exit 0 lets it through. It refuses:
  - approving or merging a pull request: merging is the human approval that publishes a pack (docs/adr/0005);
  - writing a line to the operations ledger by hand, starting a workflow, or setting repository variables or secrets;
  - editing the data from the live run, the facts a pack was written from, the decision log, the client files,
    or these rules and this guard.
Drafting a steering pack (packs/<date>.md) is allowed: that is the weekly job, and the grounding check judges it.
It is a seatbelt, not a security boundary: a script can get round it. CI and review are what stop a bad change.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTECTED = ("data/", "clients/", "docs/decisions/log.json", "docs/index.html", "docs/steering-pack.md", "CLAUDE.md", "tools/guard.py", ".claude/settings.json")
PROTECTED_ENDINGS = (".facts.json", "runs.jsonl")
DECISIONS = re.compile(r"gh\s+pr\s+(merge|review)|operate\.ledger\s+record|ledger_record\.sh|push\s+\S*\s*ops-ledger"
                       r"|gh\s+workflow\s+run|gh\s+(variable|secret)\s+set|actions/workflows/[^\s\"']+/dispatches")
WRITES = re.compile(r"(^|\s|;|&)(rm|mv|cp|tee|truncate|touch|sed\s+-i|perl\s+-pi)\b|>>?|git\s+(checkout|restore)\s+--?\s")
BUILD = re.compile(r"(^|[\s;&|])python[\d.]*\s+(\S*/)?build\.py\b")


def _relative(path: str) -> str:
    p = Path(path.replace("\\", "/"))
    try:
        return p.resolve().relative_to(ROOT).as_posix() if p.is_absolute() else p.as_posix()
    except ValueError:
        return p.as_posix()


def _protected(path: str) -> str | None:
    rel = _relative(path)
    hit = next((x for x in PROTECTED if rel == x or (x.endswith("/") and rel.startswith(x))), None)
    return hit or next((x for x in PROTECTED_ENDINGS if rel.endswith(x)), None)


def check(call: dict) -> str | None:
    """The reason to refuse this tool call, or None to let it run."""
    tool, inp = call.get("tool_name", ""), call.get("tool_input") or {}
    if tool == "Bash":
        cmd = inp.get("command", "")
        if DECISIONS.search(cmd):
            return ("Refused: a person approves, merges, records a run and decides what runs (CLAUDE.md, "
                    "docs/adr/0005). Say in the PR what should happen and who decides.")
                  if BUILD.search(cmd) and not re.search(r"\bcd\s+/tmp\b", cmd):
            return ("Refused: build.py replaces data/ with the recorded dataset, and committed data comes from the weekly live "
                    "run (CLAUDE.md). Use `python render.py` for the page, or run the build in a copy under /tmp.")
        if WRITES.search(cmd):
            words = re.findall(r"[\w./~-]+", cmd)
            hit = next((h for h in map(_protected, words) if h), None)
            if hit:
                return f"Refused: {hit} is not changed by a coding agent (CLAUDE.md). Propose the change in the PR text."
        return None
    if tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
        hit = _protected(inp.get("file_path") or inp.get("notebook_path") or "")
        if hit:
            return f"Refused: {hit} is not changed by a coding agent (CLAUDE.md). Propose the change in the PR text."
    return None


def main() -> int:
    try:
        call = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    reason = check(call)
    if reason:
        print(reason, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
