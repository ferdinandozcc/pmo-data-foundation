"""Prove that a step changed the files it may change and nothing else.

    python tools/freeze.py take  --root DIR --to FILE            prints the digest of what was recorded
    python tools/freeze.py prove --root DIR --from FILE --digest D --only packs/2026-12-28.md --wrote packs/2026-12-28.md

The weekly job takes the record after the facts are built and before a model runs. It keeps the digest of the record,
and the digest of a copy of this file, in a step output. After the model it checks the copy against its digest, runs
the copy and not the file in the workspace, and proves that only the pack changed. A model that was talked into
rewriting the facts it is checked against, a workflow, an older pack, the page or this file stops the run here.

The record covers every file under the root, whether git ignores it or not, and of .git the hooks and the
configuration, because either can run a command at the next commit. A link is recorded as a link and never followed,
so a link left where a later step writes its log is found. It calls no model, no other program and reads no clock.

It proves what changed in the folder. It cannot see what a process did outside it, so it is one check and the job
still needs its roles in separate jobs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

GIT_KEPT = ("hooks", "config")        # of .git, what can run a command at the next commit


def _entry(path: Path) -> str:
    """What a path is, without following a link: its kind, whether it can be run or has a second name, and its content or its target."""
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode):
        return f"link to {os.readlink(path)}"
    if not stat.S_ISREG(info.st_mode):
        return "not a file"
    if info.st_nlink > 1:
        return f"shared {hashlib.sha256(path.read_bytes()).hexdigest()}"          # the same file under another name too
    runs = "runs" if info.st_mode & 0o111 else "data"
    return f"{runs} {hashlib.sha256(path.read_bytes()).hexdigest()}"


def record(root: Path) -> dict[str, str]:
    """Every file and link under root, by path. Nothing is left out for being ignored by git."""
    found: dict[str, str] = {}
    for folder, folders, files in os.walk(root, followlinks=False):
        here = Path(folder)
        if here == root / ".git":
            folders[:] = [f for f in folders if f in GIT_KEPT]
            files = [f for f in files if f in GIT_KEPT]
        links = [f for f in folders if (here / f).is_symlink()]          # a link to a folder is recorded, never entered
        folders[:] = sorted(f for f in folders if f not in links)
        for name in sorted([*files, *links]):
            found[(here / name).relative_to(root).as_posix()] = _entry(here / name)
    return found


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def changed(before: dict[str, str], after: dict[str, str]) -> list[str]:
    """Every path that was added, removed, rewritten, made runnable or turned into something else."""
    return sorted(n for n in set(before) | set(after) if before.get(n) != after.get(n))


def main(argv: list[str], root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python tools/freeze.py", description="Prove that a step changed the files it may change and nothing else.")
    sub = parser.add_subparsers(dest="what", required=True)
    take = sub.add_parser("take")
    take.add_argument("--root", default=".")
    take.add_argument("--to", required=True)
    prove = sub.add_parser("prove")
    prove.add_argument("--root", default=".")
    prove.add_argument("--from", dest="source", required=True)
    prove.add_argument("--digest", required=True)
    prove.add_argument("--only", action="append", required=True, help="a path that may have changed; repeat for more")
    prove.add_argument("--wrote", action="append", default=[], help="a path that must have been written; repeat for more")
    args = parser.parse_args(argv)
    root = (root or Path(args.root)).resolve()
    if args.what == "take":
        text = json.dumps(record(root), indent=0, sort_keys=True)
        Path(args.to).write_text(text, encoding="utf-8")
        print(digest(text))
        return 0
    source = Path(args.source)
    if source.is_symlink() or not source.is_file() or digest(source.read_text(encoding="utf-8")) != args.digest:
        print("Stopped. The record taken before the step is missing or is not the one that was taken.", file=sys.stderr)
        return 1
    after = record(root)
    moved = changed(json.loads(source.read_text(encoding="utf-8")), after)
    may = " and ".join(args.only)
    other = [n for n in moved if n not in args.only]
    if other:
        print(f"Stopped. The step may change {may} and nothing else, and it changed: {', '.join(other)}", file=sys.stderr)
        return 1
    for name in args.wrote:
        if name not in moved:
            print(f"Stopped. The step did not write {name}.", file=sys.stderr)
            return 1
    odd = [n for n in args.only if n in after and after[n].split(" ")[0] != "data"]
    if odd:
        print(f"Stopped. What may change has to be a plain file, and this is not one: {', '.join(odd)}", file=sys.stderr)
        return 1
    print(f"Only {may} changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
