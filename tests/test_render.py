"""The page is rendered from committed files and nothing else, and rendering it again cannot change the pack."""
import dataclasses
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import render
from pmo import steering
from pmo.model import Portfolio

ROOT = Path(__file__).resolve().parent.parent


def _sources_on_the_page() -> dict:
    """The line on where each source came from, read back from the committed page, the one place it was kept."""
    page = (ROOT / render.PAGE).read_text(encoding="utf-8")
    section = page[page.index('<section id="engineering">'):]
    rows = re.findall(r"<tr><td><b>([^<]*)</b></td><td>([^<]*)</td></tr>", section[:section.index("</section>")])
    return {html.unescape(k): html.unescape(v) for k, v in rows}


@pytest.fixture
def copy(tmp_path):
    """The committed inputs in a scratch folder, with the page file built from the committed page itself."""
    for name in render.INPUTS + (render.PAGE,):
        if (ROOT / name).is_file():
            (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, tmp_path / name)
    split = next(f.default_factory() for f in dataclasses.fields(Portfolio) if f.name == "target_split")
    (tmp_path / "data/page.json").write_text(json.dumps({"schema": 1, "sources": _sources_on_the_page(), "target_split": split}), encoding="utf-8")
    return tmp_path


def test_the_committed_page_is_what_the_code_renders_from_the_committed_files():
    """Strict on purpose: with an input missing this fails, it never passes with a note."""
    assert render.main(["--check"]) == 0


def test_the_committed_page_can_be_rebuilt_byte_for_byte_from_what_was_committed(copy):
    assert render.page(copy) == (ROOT / render.PAGE).read_text(encoding="utf-8")
    assert render.main(["--check"], copy) == 0


def test_rendering_twice_gives_the_same_page_and_writes_one_file(copy):
    before = {p.relative_to(copy).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in copy.rglob("*") if p.is_file()}
    (copy / render.PAGE).write_text("stale", encoding="utf-8")
    assert render.main([], copy) == 0 and render.page(copy) == render.page(copy)
    after = {p.relative_to(copy).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in copy.rglob("*") if p.is_file()}
    assert after == before                                                    # the page is back, and nothing under data/ moved


@pytest.mark.parametrize("name", render.INPUTS)
def test_a_missing_input_fails_and_is_named(copy, name, capsys):
    (copy / name).unlink()
    assert render.main(["--check"], copy) == 1 and name in capsys.readouterr().err
    assert render.main([], copy) == 1 and (copy / render.PAGE).read_text(encoding="utf-8") != ""      # and the page is left as it was


def test_a_page_typed_by_hand_fails_the_check(copy, capsys):
    page = copy / render.PAGE
    page.write_text(page.read_text(encoding="utf-8").replace("0% chance", "90% chance", 1), encoding="utf-8")
    assert render.main(["--check"], copy) == 1 and "is not what the code renders" in capsys.readouterr().err


def test_the_narrative_and_its_check_are_read_as_saved_and_follow_from_the_facts(copy):
    pack, _, _ = render.inputs(copy)
    saved = (copy / "docs/steering-pack.md").read_text(encoding="utf-8")
    assert pack["narrative"] in saved and pack["review"] == render.REVIEW
    assert pack["check"] == json.loads(saved.rsplit(render.MARK, 1)[1])              # the check as the build saved it, untouched
    assert pack["check"] == steering.check(pack["narrative"], pack["facts"]) and pack["check"]["passed"]
    assert html.escape(pack["narrative"].splitlines()[0]) in render.page(copy)
    (copy / "docs/steering-pack.md").write_text(saved.replace(pack["narrative"].splitlines()[1], "Predictability: teams delivered 99.9% of committed points."), encoding="utf-8")
    changed, _, _ = render.inputs(copy)
    assert changed["check"] != steering.check(changed["narrative"], changed["facts"])     # a narrative edited by hand no longer agrees with its check


def test_the_page_file_has_to_be_the_schema_the_code_reads(copy, capsys):
    good = json.loads((copy / "data/page.json").read_text(encoding="utf-8"))
    for bad in ({**good, "schema": 0}, {**good, "sources": []}, {k: v for k, v in good.items() if k != "target_split"}):
        (copy / "data/page.json").write_text(json.dumps(bad), encoding="utf-8")
        assert render.main(["--check"], copy) == 1 and "data/page.json is not schema 1" in capsys.readouterr().err


def test_ci_runs_the_check_on_the_committed_page():
    assert "run: python render.py --check" in (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")


def test_rendering_reaches_no_network_no_model_and_no_source_of_live_data():
    code = ("import sys, render; bad = [m for m in sys.modules if m.split('.')[0] in ('connectors', 'urllib', 'http', 'socket', 'ssl', 'anthropic', 'random')"
            " or m in ('pmo.generate', 'pmo.forecast')]; print(bad); sys.exit(1 if bad else 0)")
    done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)  # noqa: S603
    assert done.returncode == 0, done.stdout


def test_the_build_writes_a_page_that_the_render_gives_back(tmp_path):
    """So the weekly job's page and a page rendered later cannot differ for the same files."""
    scratch = tmp_path / "repo"
    shutil.copytree(ROOT, scratch, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "*.egg-info"))
    built = subprocess.run([sys.executable, "build.py"], cwd=scratch, capture_output=True, text=True)
    assert built.returncode == 0, built.stderr[-400:]
    page = json.loads((scratch / "data/page.json").read_text(encoding="utf-8"))
    assert page["schema"] == render.SCHEMA and "Portfolio history" in page["sources"] and page["target_split"]
    done = subprocess.run([sys.executable, "render.py", "--check"], cwd=scratch, capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
