"""Prove that a step changed one file and nothing else.

    python tools/freeze.py take  --to FILE                      prints the digest of what was recorded
    python tools/freeze.py prove --from FILE --digest D --only packs/2026-12-28.md

The weekly job takes the record after the facts are built and before a model runs, and keeps the digest where the
model cannot write it. After the model it proves that only the pack changed. A model that was talked into rewriting
the facts it is checked against, a workflow, an older pack or the page stops the run here.

The record covers every file git tracks or would add, and the logs a later step reads. It calls no model and reads
no clock. It is a check on the outcome, so it holds whatever tool the model used to write.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALSO = ("build.log",)                 # ignored by git, and read by a later step of the job


def record(root: Path = ROOT) -> dict[str, str]:
    """Path and sha256 of every file git tracks or would add under root, and of the logs in ALSO."""
    git = shutil.which("git")
    if not git:
        raise SystemExit("git is not on the path, so the files cannot be listed.")
    listed = subprocess.run([git, "ls-files", "-co", "--exclude-standard", "-z"], cwd=root, capture_output=True, check=True).stdout  # noqa: S603  a fixed list of arguments, no input in it
    names = {n for n in listed.decode("utf-8").split("\0") if n} | {n for n in ALSO if (root / n).is_file()}
    return {n: hashlib.sha256((root / n).read_bytes()).hexdigest() for n in sorted(names) if (root / n).is_file()}


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def changed(before: dict[str, str], after: dict[str, str]) -> list[str]:
    """Every path that was added, removed or rewritten."""
    return sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))


def main(argv: list[str], root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(prog="python tools/freeze.py", description="Prove that a step changed one file and nothing else.")
    sub = parser.add_subparsers(dest="what", required=True)
    take = sub.add_parser("take")
    take.add_argument("--to", required=True)
    prove = sub.add_parser("prove")
    prove.add_argument("--from", dest="source", required=True)
    prove.add_argument("--digest", required=True)
    prove.add_argument("--only", required=True)
    args = parser.parse_args(argv)
    if args.what == "take":
        text = json.dumps(record(root), indent=0, sort_keys=True)
        Path(args.to).write_text(text, encoding="utf-8")
        print(digest(text))
        return 0
    source = Path(args.source)
    if not source.is_file() or digest(source.read_text(encoding="utf-8")) != args.digest:
        print("Stopped. The record taken before the step is missing or is not the one that was taken.", file=sys.stderr)
        return 1
    moved = changed(json.loads(source.read_text(encoding="utf-8")), record(root))
    other = [n for n in moved if n != args.only]
    if other:
        print(f"Stopped. The step may change {args.only} and nothing else, and it changed: {', '.join(other)}", file=sys.stderr)
        return 1
    if args.only not in moved:
        print(f"Stopped. The step did not write {args.only}.", file=sys.stderr)
        return 1
    print(f"Only {args.only} changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
