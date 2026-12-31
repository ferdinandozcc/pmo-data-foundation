"""Put a saved pack on the page, in place of the text the template wrote.

    python tools/pack_to_page.py packs/2026-12-28.md

The weekly job runs this after the grounding gate, so the page in the pull request shows the pack that the merge
approves. It calls no model and reads no clock. Everything is worked out in a scratch copy first, and the three files
it changes (docs/steering-pack.md, data/page.json and docs/index.html) are written only when the page has rendered and
checked there. If anything fails, nothing in the repository is changed.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import render  # noqa: E402
from pmo.steering import check  # noqa: E402

WRITTEN = ("docs/steering-pack.md", "data/page.json", render.PAGE)


class Refused(Exception):
    """Why the pack is not put on the page, in words a person can act on."""


def files(name: str, root: Path = ROOT) -> dict[str, str]:
    """The three files as they would be with this pack on the page. Reads only, writes nothing in the repository."""
    if not render.PACK.fullmatch(name) or not (root / name).is_file():
        raise Refused(f"{name} is not a saved pack such as packs/2026-12-28.md.")
    snapshot = (root / name).with_suffix(".facts.json")
    if not snapshot.is_file():
        raise Refused(f"{snapshot.name} is missing, so the facts this pack was written from are not known.")
    facts = json.loads((root / "data/facts.json").read_text(encoding="utf-8"))
    if json.loads(snapshot.read_text(encoding="utf-8")) != facts:
        raise Refused(f"{name} was written from other facts than data/facts.json, and the page is rendered from data/facts.json.")
    body = render.pack_body((root / name).read_text(encoding="utf-8"))
    if not body or render.MARK in body:
        raise Refused(f"{name} is empty, or holds the line that ends the text in docs/steering-pack.md.")
    verdict = check(body, facts)
    if not verdict.get("passed"):
        raise Refused(f"{name} without its heading does not pass the grounding check: {json.dumps(verdict)}")
    page = json.loads((root / "data/page.json").read_text(encoding="utf-8"))
    page.update(pack=name, narrative_sha256=hashlib.sha256(body.encode("utf-8")).hexdigest())
    out = {"docs/steering-pack.md": render.HEAD + body + render.MARK + json.dumps(verdict) + "\n",
           "data/page.json": json.dumps(page, indent=1) + "\n"}
    with tempfile.TemporaryDirectory() as scratch:
        for kept in render.INPUTS + (name,):
            (Path(scratch) / kept).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(root / kept, Path(scratch) / kept)
        for path, text in out.items():
            (Path(scratch) / path).write_text(text, encoding="utf-8")
        try:
            out[render.PAGE] = render.page(Path(scratch))
        except render.Missing as problem:
            raise Refused(f"The page does not render with {name} on it: {problem}") from problem
    return out


def write(out: dict[str, str], root: Path = ROOT) -> None:
    """All three files or none: if one cannot be written, the ones already written are put back as they were."""
    before = {path: (root / path).read_bytes() for path in out}
    try:
        for path, text in out.items():
            (root / path).write_text(text, encoding="utf-8")
    except OSError:
        for path, data in before.items():
            (root / path).write_bytes(data)
        raise


def main(argv: list[str], root: Path = ROOT) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        out = files(argv[0], root)
    except Refused as problem:
        print(f"Not put on the page. {problem}", file=sys.stderr)
        return 1
    write(out, root)
    print(f"The page shows {argv[0]}. Wrote {', '.join(WRITTEN)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
