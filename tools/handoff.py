"""What crosses from one job of the weekly run to the next, and nothing else.

    python tools/handoff.py bundle   --date 2026-12-28 --to FILE             prints the sha256 of the archive
    python tools/handoff.py unbundle --date 2026-12-28 --from FILE --digest D
    python tools/handoff.py admit    --date 2026-12-28 --from FILE

The weekly run is three jobs on three machines. The first builds the facts and bundles them. The second runs the model
and hands on one file, the pack. The third takes the facts from the first and the pack from the second.

`bundle` puts the files the build wrote, and only those, into one archive with nothing in it that depends on the
machine or the hour. `unbundle` checks the archive against the digest the first job gave out, then writes each member
itself: a name that is not on the list, a link, a path that leaves the folder or a member that is too large stops it.
`admit` takes the pack only if it is one plain text file of a sensible size, with no control character, no markup and
nothing shaped like a key, and writes it to its place.

It calls no model and no other program, and reads no clock.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import io
import re
import stat
import sys
import tarfile
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CARRIED = ("data/*.json", "docs/index.html", "docs/steering-pack.md", "build.log")      # what build.py writes, and its log
MEMBER_LIMIT = 5_000_000
PACK_LIMIT = 20_000
DIGEST = re.compile(r"[0-9a-f]{64}")
DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
# Shapes of keys and tokens. The grounding check already refuses a token of letters and digits that is in no fact;
# this is a plain second refusal with a message that says why.
KEYS = re.compile(r"sk-ant-|sk-proj-|gh[pousr]_[A-Za-z0-9]|github_pat_|glpat-|npm_[A-Za-z0-9]{20}|AIza[0-9A-Za-z_-]{20}|x-access-token|AKIA[0-9A-Z]{12}|xox[abprs]-|-----BEGIN|eyJ[A-Za-z0-9_-]{10,}\.")
# A tag, a comment or a declaration. "chance < 50%" and "P50<P85" are text and pass.
MARKUP = re.compile(r"<\s*/?\s*[A-Za-z][A-Za-z0-9:-]*(?:\s[^<>]*)?/?\s*>|<[A-Za-z][A-Za-z0-9+.-]*:[^<>\s]*>|<!|<\?")
# A link written in line or as a reference has to go to an https address.
LINK = re.compile(r"\]\(\s*(?!https://)[^)]*\)|^[ \t]*\[[^\]\n]+\]:[ \t]*(?!https://)\S|(?:javascript|vbscript):", re.I | re.M)
HIDDEN = {"\u200b", "\u200c", "\u200d", "\u2060", "\ufeff", "\u00ad"}


class Refused(Exception):
    """Said to the person who reads the job log, in one line."""


def carried(date: str) -> tuple[str, ...]:
    return (*CARRIED, f"packs/{date}.facts.json")


def _allowed(name: str, date: str) -> bool:
    parts = name.split("/")
    return (not name.startswith("/") and "\\" not in name and ".." not in parts and "" not in parts
            and any(fnmatch.fnmatchcase(name, pattern) and name.count("/") == pattern.count("/") for pattern in carried(date)))


def bundle(date: str, root: Path = ROOT) -> bytes:
    """The archive: the carried files that exist, in name order, each a plain file, with no owner, hour or mode of the machine."""
    names = sorted({p.relative_to(root).as_posix() for pattern in carried(date) for p in root.glob(pattern)})
    if f"packs/{date}.facts.json" not in names or "data/facts.json" not in names:
        raise Refused("the facts or their copy for this pack are missing, so there is nothing to hand on")
    out = io.BytesIO()
    with tarfile.open(fileobj=out, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for name in names:
            path = root / name
            info = path.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
                raise Refused(f"{name} is not a plain file")
            data = path.read_bytes()
            member = tarfile.TarInfo(name)
            member.size, member.mode, member.mtime = len(data), 0o644, 0
            archive.addfile(member, io.BytesIO(data))
    return out.getvalue()


def unbundle(data: bytes, digest: str, date: str, root: Path = ROOT) -> list[str]:
    """Write the members of an archive that is the one the first job made. Nothing is written unless every member is in order."""
    if not DIGEST.fullmatch(digest or ""):
        raise Refused("the first job gave out no digest that can be read, so the archive cannot be checked")
    if hashlib.sha256(data).hexdigest() != digest:
        raise Refused("the archive is not the one the first job made")
    found: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:") as archive:
        for member in archive.getmembers():
            if member.type not in (tarfile.REGTYPE, tarfile.AREGTYPE) or member.sparse is not None:      # isreg() would let a sparse member through
                raise Refused(f"{member.name} is not a plain file")
            if not _allowed(member.name, date) or member.name in found:
                raise Refused(f"{member.name} is not among what the build hands on")
            if member.size > MEMBER_LIMIT:
                raise Refused(f"{member.name} is larger than anything the build writes")
            handle = archive.extractfile(member)
            found[member.name] = handle.read() if handle else b""
    if f"packs/{date}.facts.json" not in found or "data/facts.json" not in found:
        raise Refused("the archive does not hold the facts and their copy for this pack")
    if found[f"packs/{date}.facts.json"] != found["data/facts.json"]:
        raise Refused("the copy of the facts for this pack is not the facts")
    for name, content in found.items():
        _write(root, name, content)
    return sorted(found)


def _write(root: Path, name: str, content: bytes) -> None:
    """Write a file at its place inside root, never through a link."""
    path = root / name
    for parent in list(path.relative_to(root).parents)[-2::-1]:
        if (root / parent).is_symlink():
            raise Refused(f"{parent.as_posix()} is a link")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or path.exists():
        if path.is_dir() and not path.is_symlink():
            raise Refused(f"{name} is a folder")
        path.unlink()
    path.write_bytes(content)


def _line(text: str, found: re.Match[str]) -> int:
    return text.count("\n", 0, found.start()) + 1


def admit(source: Path, date: str, root: Path = ROOT) -> str:
    """Take the pack the model's job handed on, if it is one plain text file and nothing more than text."""
    if not source.exists() and not source.is_symlink():
        raise Refused("the job that drafts handed on no pack")
    info = source.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink > 1:
        raise Refused("the pack is not a plain file")
    if info.st_size > PACK_LIMIT:
        raise Refused(f"the pack is {info.st_size} bytes, and a pack is a page of text")
    try:
        text = source.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        raise Refused("the pack is not UTF-8 text") from None
    if not text.strip():
        raise Refused("the pack is empty")
    odd = sorted({f"U+{ord(c):04X}" for c in text if c not in "\n\t" and (unicodedata.category(c) in ("Cc", "Cf", "Co", "Cs", "Zl", "Zp") or c in HIDDEN)})
    if odd:
        raise Refused(f"the pack holds characters that are not text: {', '.join(odd[:8])}")
    found = KEYS.search(text)
    if found:
        raise Refused(f"line {_line(text, found)} of the pack holds something shaped like a key or a token")      # and it is not printed
    found = MARKUP.search(text)
    if found:
        raise Refused(f"line {_line(text, found)} of the pack holds markup, and a pack is text: {found.group(0)[:40]}")
    found = LINK.search(text)
    if found:
        raise Refused(f"line {_line(text, found)} of the pack holds a link that is not an https address: {found.group(0)[:40]}")
    name = f"packs/{date}.md"
    _write(root, name, text.encode("utf-8"))
    return name


def main(argv: list[str], root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(prog="python tools/handoff.py", description="What crosses from one job of the weekly run to the next.")
    sub = parser.add_subparsers(dest="what", required=True)
    for name in ("bundle", "unbundle", "admit"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--date", required=True)
        cmd.add_argument("--to" if name == "bundle" else "--from", dest="file", required=True)
        if name == "unbundle":
            cmd.add_argument("--digest", required=True)
    args = parser.parse_args(argv)
    try:
        if root.is_symlink():
            raise Refused("the folder to write into is a link")
        root = root.resolve()
        if not DAY.fullmatch(args.date):
            raise Refused("the date of the pack is not a day")
        if args.what == "bundle":
            data = bundle(args.date, root)
            Path(args.file).write_bytes(data)
            print(hashlib.sha256(data).hexdigest())
        elif args.what == "unbundle":
            names = unbundle(Path(args.file).read_bytes(), args.digest, args.date, root)
            print(f"Took {len(names)} files from the first job: {', '.join(names)}")
        else:
            print(f"Took the pack as {admit(Path(args.file), args.date, root)}.")
    except (Refused, OSError, tarfile.TarError) as problem:
        print(f"Stopped. {problem}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
