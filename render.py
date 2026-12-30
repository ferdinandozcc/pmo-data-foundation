"""Writes the page from the files the weekly run committed, and from nothing else.

    python render.py            # write docs/index.html
    python render.py --check    # exit 1 if the committed page is not what this code renders from the committed files

`build.py` refreshes the data: it reads the sources, writes `data/` and drafts the pack. This command only turns
what is already committed into the page. It calls no network and no model, reads no clock, and writes one file. So a
change to the page's code can be shown on the page without touching the data of the live run, and the page that
changes is in the pull request for the person who merges it.

The narrative and its grounding check are read as the build saved them. Rendering the page again cannot change them.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pmo.dashboard import render
from pmo.model import REVIEW

ROOT = Path(__file__).resolve().parent
PAGE = "docs/index.html"
INPUTS = ("data/facts.json", "data/operating.json", "data/dora.json", "data/page.json", "docs/steering-pack.md")
SCHEMA = 1
MARK = "\n\nGrounding check: "


class Missing(Exception):
    """An input of the page is absent or cannot be read as what it should be."""


def _read(root: Path, name: str) -> str:
    path = root / name
    if not path.is_file():
        raise Missing(f"{name} is missing. The page is rendered from {', '.join(INPUTS)}.")
    return path.read_text(encoding="utf-8")


def saved_pack(text: str) -> tuple[str, dict]:
    """The narrative and its check, as build.py wrote them into docs/steering-pack.md."""
    if MARK not in text or "\n\n" not in text:
        raise Missing("docs/steering-pack.md does not hold a narrative followed by its grounding check.")
    narrative, check = text.split("\n\n", 1)[1].rsplit(MARK, 1)
    return narrative, json.loads(check)


def inputs(root: Path = ROOT) -> tuple[dict, dict, dict]:
    """The three arguments of pmo.dashboard.render, read from the committed files."""
    facts, extras, dora, page = (json.loads(_read(root, name)) for name in INPUTS[:4])
    if page.get("schema") != SCHEMA or not isinstance(page.get("sources"), dict) or not isinstance(page.get("target_split"), dict):
        raise Missing(f"data/page.json is not schema {SCHEMA} with sources and target_split.")
    narrative, check = saved_pack(_read(root, "docs/steering-pack.md"))
    pack = {"facts": facts, "narrative": narrative, "check": check, "review": REVIEW}
    return pack, page["target_split"], {**extras, "dora": dora, "sources": page["sources"]}


def page(root: Path = ROOT) -> str:
    return render(*inputs(root))


def main(argv: list[str], root: Path = ROOT) -> int:
    try:
        html = page(root)
    except Missing as problem:
        print(problem, file=sys.stderr)
        return 1
    target = root / PAGE
    if "--check" in argv:
        if not target.is_file() or target.read_text(encoding="utf-8") != html:
            print(f"{PAGE} is not what the code renders from the committed files. Run `python render.py` and commit the page.", file=sys.stderr)
            return 1
        print(f"{PAGE} is what the code renders from the committed files.")
        return 0
    target.write_text(html, encoding="utf-8")
    print(f"Wrote {PAGE} from the committed files.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
