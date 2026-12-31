"""The page is rendered from committed files and nothing else, and rendering it again cannot change the pack."""
import hashlib
import html
import io
import json
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import pytest

import render
from pmo import steering

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def copy(tmp_path):
    """The committed inputs and the committed page in a scratch folder, exactly as they are."""
    for name in render.read_from(ROOT) + (render.PAGE,):               # with the saved pack on the page, when there is one
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    return tmp_path


def _not_its_text():
    """What render says of a narrative that is not the one it should be: the build's, or the saved pack's once one is on the page."""
    return "is not the text of" if len(render.read_from(ROOT)) > len(render.INPUTS) else "is not the one the build wrote"


def _hashes(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}


def _rewrite(root, name, change):
    path = root / name
    path.write_text(json.dumps(change(json.loads(path.read_text(encoding="utf-8")))), encoding="utf-8")


def test_the_committed_page_is_what_the_code_renders_from_the_committed_files(copy):
    """Strict on purpose: with an input missing this fails, it never passes with a note."""
    assert render.main(["--check"]) == 0
    assert render.page(copy) == (ROOT / render.PAGE).read_text(encoding="utf-8")


def test_rendering_twice_gives_the_same_page_and_writes_one_file(copy):
    before = _hashes(copy)
    (copy / render.PAGE).write_text("stale", encoding="utf-8")
    assert render.main([], copy) == 0 and render.page(copy) == render.page(copy)
    assert _hashes(copy) == before                                            # the page is back, nothing else moved, no part file left


def test_the_check_writes_nothing_and_an_unknown_flag_renders_nothing(copy):
    (copy / render.PAGE).write_text("stale", encoding="utf-8")
    before = _hashes(copy)
    assert render.main(["--check"], copy) == 1 and _hashes(copy) == before
    for flag in ("--help", "--chek"):
        with pytest.raises(SystemExit):
            render.main([flag], copy)
        assert _hashes(copy) == before


@pytest.mark.parametrize("name", render.INPUTS)
def test_a_missing_or_broken_input_fails_is_named_and_leaves_the_page_as_it_was(copy, name, capsys):
    before = (copy / render.PAGE).read_bytes()
    kept = (copy / name).read_text(encoding="utf-8")
    for broken in (None, "{not json" if name.endswith(".json") else "no heading and no check"):
        (copy / name).unlink() if broken is None else (copy / name).write_text(broken, encoding="utf-8")
        for argv in (["--check"], []):
            assert render.main(argv, copy) == 1 and name in capsys.readouterr().err
        assert (copy / render.PAGE).read_bytes() == before
        (copy / name).write_text(kept, encoding="utf-8")


def test_a_page_typed_by_hand_fails_the_check(copy, capsys):
    page = copy / render.PAGE
    text = page.read_text(encoding="utf-8")
    page.write_text(text.replace("</h2>", " </h2>", 1), encoding="utf-8")
    assert render.main(["--check"], copy) == 1 and "is not what the code renders" in capsys.readouterr().err


def test_the_whole_narrative_is_on_the_page_with_the_check_worked_out_from_the_facts(copy):
    pack, _, _ = render.inputs(copy)
    saved = (copy / "docs/steering-pack.md").read_text(encoding="utf-8")
    assert saved == render.HEAD + pack["narrative"] + render.MARK + json.dumps(pack["check"]) + "\n"
    assert pack["check"] == steering.check(pack["narrative"], pack["facts"]) and pack["check"]["passed"] and pack["review"] == render.REVIEW
    assert html.escape(pack["narrative"]) in render.page(copy)               # every line of it, and nothing in its place


def test_a_narrative_that_is_not_the_one_the_build_wrote_cannot_reach_the_page(copy, capsys):
    before = (copy / render.PAGE).read_bytes()
    path = copy / "docs/steering-pack.md"
    saved = path.read_text(encoding="utf-8")
    line = next(x for x in saved[len(render.HEAD):].splitlines() if x.startswith("Predictability"))
    cases = [(saved.replace(line, "Predictability: teams delivered 99.9% of committed points."), _not_its_text()),
             (saved.replace(line, line + " All is well."), _not_its_text()),          # same figures, same check, other words
             (saved + render.MARK + "{}", "one grounding check"),
             (saved.replace(render.HEAD, "# Another heading\n\n"), "is not a heading")]
    for edited, why in cases:
        path.write_text(edited, encoding="utf-8")
        for argv in (["--check"], []):
            assert render.main(argv, copy) == 1 and why in capsys.readouterr().err, why
        assert (copy / render.PAGE).read_bytes() == before


def test_with_a_hash_recorded_by_the_build_the_narrative_has_to_match_it(copy, capsys):
    import hashlib as h
    narrative = render.inputs(copy)[0]["narrative"]
    _rewrite(copy, "data/page.json", lambda p: {**p, "narrative_sha256": h.sha256(narrative.encode()).hexdigest()})
    assert render.main(["--check"], copy) == 0
    _rewrite(copy, "data/page.json", lambda p: {**p, "narrative_sha256": "0" * 64})
    assert render.main(["--check"], copy) == 1 and _not_its_text() in capsys.readouterr().err


def test_a_saved_check_that_is_not_what_the_code_says_is_refused(copy, capsys):
    path = copy / "docs/steering-pack.md"
    saved = path.read_text(encoding="utf-8")
    path.write_text(saved.rsplit(render.MARK, 1)[0] + render.MARK + '{"passed": true}\n', encoding="utf-8")
    assert render.main([], copy) == 1 and "no longer agrees with the grounding check" in capsys.readouterr().err


def test_a_pack_that_does_not_pass_its_check_is_not_rendered(copy, monkeypatch, capsys):
    failing = {"passed": False, "ungrounded_numbers": ["99.9"], "missing_initiatives": [], "top_risk_missing": False, "missing_decisions": []}
    monkeypatch.setattr(render, "check", lambda narrative, facts: failing)
    path = copy / "docs/steering-pack.md"
    path.write_text(path.read_text(encoding="utf-8").rsplit(render.MARK, 1)[0] + render.MARK + json.dumps(failing) + "\n", encoding="utf-8")
    assert render.main([], copy) == 1 and "does not pass its grounding check" in capsys.readouterr().err


@pytest.mark.parametrize("change, said", [
    (lambda p: {**p, "schema": 0}, "is not schema 1"),
    (lambda p: {**p, "sources": []}, "is not schema 1"),
    (lambda p: {**p, "sources": {}}, "is not schema 1"),
    (lambda p: {**p, "sources": {**p["sources"], "Jira Cloud": ""}}, "is not schema 1"),
    (lambda p: {**p, "sources": {**p["sources"], "Jira Cloud": 401}}, "is not schema 1"),
    (lambda p: {k: v for k, v in p.items() if k != "target_split"}, "target split"),
    (lambda p: {**p, "target_split": {**p["target_split"], "strategic": 0.9}}, "target split"),
    (lambda p: {**p, "sources": {"Jira Cloud": "live: 401 issues"}}, "where the portfolio history came from"),
])
def test_the_page_file_is_checked_against_its_schema_and_against_the_files_that_can_vouch_for_it(copy, change, said, capsys):
    _rewrite(copy, "data/page.json", change)
    assert render.main(["--check"], copy) == 1 and said in capsys.readouterr().err


def test_every_source_named_in_the_page_file_is_on_the_page(copy):
    page, sources = render.page(copy), json.loads((copy / "data/page.json").read_text(encoding="utf-8"))["sources"]
    for name, line in sources.items():
        assert f"<tr><td><b>{html.escape(name)}</b></td><td>{html.escape(line)}</td></tr>" in page
    _rewrite(copy, "data/page.json", lambda p: {**p, "sources": {**p["sources"], "Jira Cloud": "live: 7 issues"}})
    assert "live: 7 issues" in render.page(copy) and render.main(["--check"], copy) == 1     # the page follows the file, and the check sees it


def test_rendering_opens_only_its_inputs_and_no_connection(copy, monkeypatch):
    opened, real = [], io.open

    def spy(file, *a, **k):
        opened.append(Path(file).resolve())
        return real(file, *a, **k)

    def no_network(*a, **k):
        raise AssertionError("render.py opened a connection")

    monkeypatch.setattr(io, "open", spy)
    monkeypatch.setattr("builtins.open", spy)
    monkeypatch.setattr(socket, "socket", no_network)
    monkeypatch.setattr(subprocess, "run", no_network)
    assert render.main(["--check"], copy) == 0
    inside = {p.relative_to(copy.resolve()).as_posix() for p in opened if copy.resolve() in p.parents}
    assert inside == set(render.read_from(ROOT)) | {render.PAGE}


def test_the_command_loads_no_connector_and_nothing_that_builds_the_data():
    code = ("import sys, render; bad = [m for m in sys.modules if m.split('.')[0] in ('connectors', 'operate', 'pmo_mcp', 'anthropic')"
            " or m in ('pmo.generate', 'build')]; print(bad); sys.exit(1 if bad else 0)")
    done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)  # noqa: S603
    assert done.returncode == 0, done.stdout


def test_the_build_writes_a_page_that_the_render_gives_back(tmp_path):
    """So the weekly job's page and a page rendered later cannot differ for the same files."""
    scratch = tmp_path / "repo"
    shutil.copytree(ROOT, scratch, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "*.egg-info"))
    built = subprocess.run([sys.executable, "build.py"], cwd=scratch, capture_output=True, text=True)  # noqa: S603
    assert built.returncode == 0, built.stderr[-400:]
    page = json.loads((scratch / "data/page.json").read_text(encoding="utf-8"))
    assert "pack" not in page, "a build puts the template on the page, and only the weekly job names a pack after it"
    assert page["schema"] == render.SCHEMA and len(page["narrative_sha256"]) == 64 and page["target_split"] == json.loads((scratch / "data/portfolio.json").read_text())["target_split"]
    before = hashlib.sha256((scratch / render.PAGE).read_bytes()).hexdigest()
    for argv in (["render.py", "--check"], ["render.py"]):
        done = subprocess.run([sys.executable, *argv], cwd=scratch, capture_output=True, text=True)  # noqa: S603
        assert done.returncode == 0, done.stderr
    assert hashlib.sha256((scratch / render.PAGE).read_bytes()).hexdigest() == before


def test_ci_checks_the_committed_page_and_builds_only_in_a_scratch_copy():
    ci = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "run: python render.py --check" in ci
    build = ci[ci.index("python build.py") - 120:ci.index("python build.py")]
    assert "cp -r . /tmp/build && cd /tmp/build" in build                      # so the check reads the committed files, not rebuilt ones


def test_a_replay_file_with_no_pack_in_it_is_refused(copy, capsys):
    (copy / "packs/replay.json").write_text(json.dumps({"written_by": "", "packs": {}}), encoding="utf-8")
    assert render.main(["--check"], copy) == 1 and "packs/replay.json holds no saved pack" in capsys.readouterr().err
