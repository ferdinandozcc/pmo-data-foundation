"""Writes the page from the files the weekly run committed, and from nothing else.

    python render.py            # write docs/index.html
    python render.py --check    # exit 1 if the committed page is not what this code renders from the committed files

`build.py` refreshes the data: it reads the sources, writes `data/` and drafts the pack. This command only turns
what is already committed into the page. It calls no network and no model, reads no clock, and writes one file. So a
change to the page's code can be shown on the page without touching the data of the live run, and the page that
changes is in the pull request for the person who merges it.

The narrative is read as the build saved it, and its grounding check is worked out again from the saved facts. If the
two no longer agree, or the check does not pass, nothing is rendered. So rendering the page again cannot change a
pack, and a narrative that is not the one the build wrote cannot reach the page.

What it cannot know: whether the committed files are true of the live systems. It proves the page follows from them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from pmo import dashboard_ext as dx
from pmo.dashboard import render
from pmo.model import REVIEW
from pmo.steering import check, template_narrative

ROOT = Path(__file__).resolve().parent
PAGE = "docs/index.html"
INPUTS = ("data/facts.json", "data/operating.json", "data/dora.json", "data/portfolio.json", "data/page.json", "docs/steering-pack.md",
          "packs/replay.json")
SCHEMA = 1
HEAD = "# Steering pack (draft for human review)\n\n"
MARK = "\n\nGrounding check: "
PACK = re.compile(r"packs/\d{4}-\d{2}-\d{2}\.md")       # the only kind of file data/page.json may name as the pack on the page


class Missing(Exception):
    """An input of the page is absent, cannot be read, or does not agree with the others."""


def _read(root: Path, name: str) -> str:
    path = root / name
    if not path.is_file():
        raise Missing(f"{name} is missing. The page is rendered from {', '.join(INPUTS)}.")
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as problem:
        raise Missing(f"{name} cannot be read: {problem}") from problem


def _json(root: Path, name: str) -> dict:
    try:
        value = json.loads(_read(root, name))
    except json.JSONDecodeError as problem:
        raise Missing(f"{name} is not JSON: {problem}") from problem
    if not isinstance(value, dict):
        raise Missing(f"{name} does not hold an object.")
    return value


def pack_body(text: str) -> str:
    """The text of a saved pack as the page shows it: without the pack's own first heading, which the page already has."""
    lines = text.strip().splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    return "\n".join(lines).strip()


def saved_pack(text: str, facts: dict, page: dict, root: Path = ROOT) -> tuple[str, dict]:
    """The narrative on the page, with its check worked out again from the facts.

    When data/page.json names a saved pack, the narrative has to be, word for word, the body of that committed file.
    Otherwise it has to be the one the build wrote: data/page.json holds its hash when the build recorded one, and
    without a hash it has to be, word for word, the narrative the code writes from the facts."""
    if not text.startswith(HEAD) or text.count(MARK) != 1:
        raise Missing("docs/steering-pack.md is not a heading, a narrative and one grounding check.")
    narrative, saved = text[len(HEAD):].split(MARK)
    try:
        saved = json.loads(saved)
    except json.JSONDecodeError as problem:
        raise Missing(f"The grounding check in docs/steering-pack.md is not JSON: {problem}") from problem
    recorded, named = page.get("narrative_sha256"), page.get("pack")
    if named is not None:
        if not isinstance(named, str) or not PACK.fullmatch(named):
            raise Missing("data/page.json names a pack that is not a file such as packs/2026-12-28.md.")
        if narrative != pack_body(_read(root, named)) or hashlib.sha256(narrative.encode("utf-8")).hexdigest() != recorded:
            raise Missing(f"The narrative in docs/steering-pack.md is not the text of {named}.")
    elif not (hashlib.sha256(narrative.encode("utf-8")).hexdigest() == recorded if recorded else narrative == template_narrative(facts)):
        raise Missing("The narrative in docs/steering-pack.md is not the one the build wrote from these facts.")
    now = check(narrative, facts)
    if now != saved:
        raise Missing("The narrative in docs/steering-pack.md no longer agrees with the grounding check saved beside it.")
    if not now.get("passed"):
        raise Missing("The narrative in docs/steering-pack.md does not pass its grounding check, so no page is rendered.")
    return narrative, now


def page_file(page: dict, portfolio: dict) -> dict:
    """data/page.json holds what no other committed file does: the line on each source, as the build that read them
    wrote it. No other file can vouch for those lines. The target split can be checked, and is."""
    sources, split = page.get("sources"), page.get("target_split")
    well_formed = (page.get("schema") == SCHEMA and isinstance(sources, dict) and sources
                   and all(isinstance(k, str) and isinstance(v, str) and k and v for k, v in sources.items()))
    if not well_formed:
        raise Missing(f"data/page.json is not schema {SCHEMA} with a line of text for each source.")
    if split != portfolio.get("target_split"):
        raise Missing("The target split in data/page.json is not the one in data/portfolio.json.")
    if "Portfolio history" not in sources:
        raise Missing("data/page.json does not say where the portfolio history came from.")
    return page


def inputs(root: Path = ROOT) -> tuple[dict, dict, dict]:
    """The three arguments of pmo.dashboard.render, read from the committed files."""
    facts, extras, dora, portfolio = (_json(root, name) for name in INPUTS[:4])
    page = page_file(_json(root, "data/page.json"), portfolio)
    narrative, verdict = saved_pack(_read(root, "docs/steering-pack.md"), facts, page, root)
    pack = {"facts": facts, "narrative": narrative, "check": verdict, "review": REVIEW, "source": page.get("pack")}
    replay = _json(root, "packs/replay.json")
    if not isinstance(replay.get("packs"), dict) or not replay["packs"]:
        raise Missing("packs/replay.json holds no saved pack. Run `python replay.py`.")
    try:
        dx.replay_groups(replay)
    except ValueError as err:
        raise Missing(f"packs/replay.json cannot be shown: {err}. Run `python replay.py`.") from err
    return pack, page["target_split"], {**extras, "dora": dora, "sources": page["sources"], "replay": replay}


def read_from(root: Path = ROOT) -> tuple[str, ...]:
    """Every file the page is rendered from: the inputs, and the saved pack when data/page.json names one."""
    named = _json(root, "data/page.json").get("pack")
    return INPUTS + ((named,) if isinstance(named, str) and PACK.fullmatch(named) else ())


def page(root: Path = ROOT) -> str:
    return render(*inputs(root))


def main(argv: list[str], root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(prog="python render.py", description="Write the page from the committed files.")
    parser.add_argument("--check", action="store_true", help="write nothing, and exit 1 if the committed page is not current")
    args = parser.parse_args(argv)
    try:
        html = page(root)
    except Missing as problem:
        print(problem, file=sys.stderr)
        return 1
    target = root / PAGE
    if args.check:
        if not target.is_file() or target.read_text(encoding="utf-8") != html:
            print(f"{PAGE} is not what the code renders from the committed files. Run `python render.py` and commit the page.", file=sys.stderr)
            return 1
        print(f"{PAGE} is what the code renders from the committed files.")
        return 0
    draft = target.with_name(target.name + ".part")
    draft.write_text(html, encoding="utf-8")
    os.replace(draft, target)                    # the page is whole or it is the old one, never half written
    print(f"Wrote {PAGE} from the committed files.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
