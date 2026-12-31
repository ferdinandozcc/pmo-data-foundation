"""Take the map's answer to who owns and who decides from one named commit of permeable, and prove the copy is that.

The map of the company is kept in github.com/ferdinandozcc/permeable, where the teams it describes answer it and
confirm it. This repository keeps a copy of one export, `map/owners.json`, so the gate can set who decides beside what a
pack asks to have decided with nothing installed and no network. `map/owners.source.json` names the commit the copy was
taken at, the day of that commit and the hash of the file. Nobody types the copy.

    python tools/sync_map.py --check             # the copy is the file the record names, and the reader takes it
    python tools/sync_map.py --commit            # the commit the record names, for a job that fetches it
    python tools/sync_map.py --from ../permeable # take the export as that checkout's commit gives it
    python tools/sync_map.py --prove ../permeable  # a checkout at the recorded commit gives the copy, byte for byte

`--check` shows that copy and record belong together. It cannot show that the record tells the truth, because a hand
could write both. `--prove` can: the recorded commit has to be on that repository's main branch, of the day the record
says, and its export has to be the copy, byte for byte. CI runs it in a job of its own on a fresh checkout.

What none of this holds: a pull request that changes this file, the workflow or the tests together with the copy. That
is what review of every pull request is for.

`--from` and `--prove` run the other repository's code, with nothing of this environment but the path. It is the
author's own and standard library only. Run them on a checkout of that repository and of nothing else.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pmo import deciders  # noqa: E402

COPY = ROOT / "map" / "owners.json"
RECORD = ROOT / "map" / "owners.source.json"
REPO, MAP = "https://github.com/ferdinandozcc/permeable", "examples/tavrine"
SMALL, THEIR_SMALL = ROOT / "tests" / "map_example" / "owners.small.json", "tests/owners.small.json"
KEYS = {"repo", "map", "commit", "committed_on", "schema", "as_of", "sha256"}
MOST = 2_000_000                                    # bytes of an export; a map of a few hundred things is far under it


def _whole(commit: object) -> bool:
    return isinstance(commit, str) and len(commit) == 40 and all(c in "0123456789abcdef" for c in commit)


def problems(copy: Path = COPY, record: Path = RECORD) -> list[str]:
    """What is wrong with the copy or its record. Nothing, when the copy is the file the record names and the reader takes it."""
    if not copy.exists() or not record.exists():    # a map is part of this repository: taking both away is a fault, not a way past the proof
        return [f"{copy.name} and {record.name} come together, and at least one of them is missing"]
    if copy.is_symlink() or record.is_symlink() or not copy.is_file() or not record.is_file():
        return [f"{copy.name} and {record.name} are plain files, and one of them is not"]
    try:
        kept = json.loads(record.read_text(encoding="utf-8"))
        doc = json.loads(copy.read_text(encoding="utf-8"))
    except (ValueError, OSError) as problem:
        return [f"the copy of the map or its record cannot be read: {problem}"]
    if not isinstance(kept, dict) or set(kept) != KEYS:
        return [f"{record.name} does not have exactly these lines: {', '.join(sorted(KEYS))}"]
    found = []
    if kept["repo"] != REPO or kept["map"] != MAP:
        found.append(f"{record.name} names another repository or map than {REPO} {MAP}")
    if not _whole(kept["commit"]):
        found.append(f"{record.name} names no whole commit")
    if not (isinstance(kept["committed_on"], str) and deciders.DAY.fullmatch(kept["committed_on"])):
        found.append(f"{record.name} does not say the day of its commit")
    if kept["sha256"] != hashlib.sha256(copy.read_bytes()).hexdigest():
        found.append(f"{copy.name} is not the file {record.name} names. It was edited here, or taken without the record. "
                     "Run python tools/sync_map.py --from <a checkout of permeable>")
    try:
        deciders.read(doc)
        deciders.about(doc)
    except deciders.Unreadable as problem:
        found.append(f"the reader does not take {copy.name}: {problem}")
    else:
        if doc.get("fictional") is not True:
            found.append(f"{copy.name} does not say its company is fictional, and this repository holds no real one")
        if (kept["schema"], kept["as_of"]) != (doc.get("schema"), doc.get("as_of")):
            found.append(f"{record.name} gives another schema or day than {copy.name} does")
    return found


def _git(checkout: Path, *args: str) -> str:
    git = shutil.which("git")
    if not git:
        raise SystemExit("git is needed to say which commit the map is")
    return subprocess.run([git, "-C", str(checkout), *args], capture_output=True, text=True, check=True).stdout.strip()  # noqa: S603  git, on a path a person gave


def export(checkout: Path) -> bytes:
    """What `python -m permeable --map <MAP> owners` prints in that checkout. Refused when anything there is not
    committed, because then no commit names what was run."""
    if _git(checkout, "status", "--porcelain"):
        raise SystemExit(f"{checkout} has changes that are not committed, so no commit names what the export came from")
    ran = subprocess.run([sys.executable, "-B", "-s", "-E", "-X", "utf8", "-m", "permeable", "--map", MAP, "owners"], cwd=checkout,  # noqa: S603  this interpreter, on a checkout a person named
                         capture_output=True, timeout=120, env={"PATH": os.environ.get("PATH", "")})
    if ran.returncode != 0:
        raise SystemExit(f"the export stopped with {ran.returncode}: {ran.stderr.decode(errors='replace')[-600:]}")
    if not ran.stdout or len(ran.stdout) > MOST:
        raise SystemExit(f"the export gave {len(ran.stdout)} bytes, and one to {MOST} are taken")
    return ran.stdout


def _on_main(checkout: Path, commit: str) -> bool:
    try:
        _git(checkout, "merge-base", "--is-ancestor", commit, "origin/main")
    except subprocess.CalledProcessError:
        return False
    return True


def take(checkout: Path, copy: Path = COPY, record: Path = RECORD) -> dict:
    """Write the copy and its record from a checkout of permeable. The commit has to be on that repository's main
    branch as the checkout last saw it: a commit on a branch is gone after a squash, and the record would name nothing."""
    if not _on_main(checkout, "HEAD"):
        raise SystemExit(f"the commit of {checkout} is not on origin/main as that checkout knows it. Take the map from main")
    if "ferdinandozcc/permeable" not in _git(checkout, "remote", "get-url", "origin"):
        raise SystemExit(f"the origin of {checkout} is not {REPO}")
    raw = export(checkout)
    try:
        doc = json.loads(raw)
        deciders.read(doc)
        deciders.about(doc)
    except ValueError as problem:
        raise SystemExit(f"the reader here does not take what that commit exports, so nothing was written: {problem}") from None
    if doc.get("fictional") is not True:
        raise SystemExit("the export does not say its company is fictional, so nothing was written")
    kept = {"repo": REPO, "map": MAP, "commit": _git(checkout, "rev-parse", "HEAD"), "committed_on": _git(checkout, "show", "-s", "--format=%cs", "HEAD"),
            "schema": doc["schema"], "as_of": doc["as_of"], "sha256": hashlib.sha256(raw).hexdigest()}
    copy.parent.mkdir(exist_ok=True)
    copy.write_bytes(raw)
    record.write_text(json.dumps(kept, indent=2) + "\n", encoding="utf-8")
    return kept


def prove(checkout: Path, copy: Path = COPY, record: Path = RECORD) -> list[str]:
    """What stands between the copy and the export of the recorded commit. Nothing, when they are the same bytes."""
    found = problems(copy, record)
    if found or not record.exists():
        return found
    kept = json.loads(record.read_text(encoding="utf-8"))
    expected = copy.read_bytes()                    # read before the other repository's code runs, which could write the copy
    small = SMALL.read_bytes() if SMALL.exists() else None
    if hashlib.sha256(expected).hexdigest() != kept["sha256"]:
        return [f"{copy.name} is not the file {record.name} names"]
    if _git(checkout, "rev-parse", "HEAD") != kept["commit"]:
        return [f"{checkout} is not at the commit {record.name} names, {kept['commit'][:7]}"]
    if not _on_main(checkout, kept["commit"]):
        return [f"commit {kept['commit'][:7]} is not on the main branch of {REPO} as {checkout} has it. A commit of a branch or of a fork proves nothing"]
    found = []
    if _git(checkout, "show", "-s", "--format=%cs", kept["commit"]) != kept["committed_on"]:
        found.append(f"{record.name} gives another day than commit {kept['commit'][:7]} has")
    if small is not None and (checkout / THEIR_SMALL).is_file() and (checkout / THEIR_SMALL).read_bytes() != small:
        found.append(f"{SMALL.name} is not the file that commit tests its export against, {THEIR_SMALL}")
    if export(checkout) != expected:
        found.append(f"{copy.name} is not what commit {kept['commit'][:7]} of {REPO} exports. Somebody wrote the copy and its record by hand")
    return found


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--from"] and len(argv) == 2:
        kept = take(Path(argv[1]).resolve())
        print(f"The map is {MAP} at {kept['commit'][:7]} of {REPO}, as it was on {kept['as_of']}.")
        return 0
    if argv == ["--commit"]:
        commit = json.loads(RECORD.read_text(encoding="utf-8")).get("commit") if RECORD.exists() else None
        if not _whole(commit):
            return 1                                # what is printed here goes into a workflow, so only a whole commit is, and no record is a fault
        print(commit)
        return 0
    if argv[:1] == ["--prove"] and len(argv) == 2:
        found = prove(Path(argv[1]).resolve())
    elif argv == ["--check"]:
        found = problems()
    else:
        print(__doc__)
        return 2
    for line in found:
        print(line)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
