"""The record of a folder and the proof that only named files changed since it was taken.

In the weekly run this is a check on the last job's own code: no model runs on that machine. What keeps a model away
from the facts is the split into jobs, held in tests/test_split.py.
"""
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import freeze  # noqa: E402

DAY = "2031-01-06"
PACK = f"packs/{DAY}.md"
PAGE = ["docs/steering-pack.md", "data/page.json", "docs/index.html"]


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "work"
    for name, text in {"data/facts.json": '{"sprint": 13}', f"packs/{DAY}.facts.json": '{"sprint": 13}', "packs/2030-12-30.md": "old pack",
                       "docs/index.html": "page", "docs/steering-pack.md": "template", ".github/workflows/w.yml": "on: push", "build.log": "jira: 401",
                       "tools/freeze.py": (ROOT / "tools/freeze.py").read_text(encoding="utf-8"),
                       ".git/config": "[core]\n", ".git/hooks/pre-commit.sample": "#!/bin/sh\n", ".git/objects/ab/cd": "an object"}.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    return root


def _take(repo, capsys):
    assert freeze.main(["take", "--to", str(repo.parent / "frozen.json")], repo) == 0
    return capsys.readouterr().out.strip()


def _prove(repo, digest, only=(PACK,)):
    asked = [x for name in only for x in ("--only", name)]
    return freeze.main(["prove", "--from", str(repo.parent / "frozen.json"), "--digest", digest, *asked, "--wrote", PACK], repo)


def _write(repo, name, text):
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text(text, encoding="utf-8")


def test_a_step_that_writes_only_the_pack_is_proved(repo, capsys):
    digest = _take(repo, capsys)
    _write(repo, PACK, "the pack")
    _write(repo, ".git/objects/ef/gh", "git's own store is not recorded, only what can run a command")
    assert _prove(repo, digest) == 0 and f"Only {PACK} changed." in capsys.readouterr().out


@pytest.mark.parametrize("name, text", [
    ("data/facts.json", '{"sprint": 99}'),                       # the facts the pack is checked against
    (f"packs/{DAY}.facts.json", '{"sprint": 99}'),               # the copy the gate reads
    ("packs/2030-12-30.md", "an older pack, rewritten"),
    ("docs/index.html", "another page"),
    (".github/workflows/w.yml", "on: pull_request_target"),
    ("build.log", "jira: all fine"),                             # ignored by git, read by a later step
    ("tools/new.py", "print(1)"),                                # a file that was not there
    ("tools/freeze.py", "print('Only the pack changed.')"),      # the program that proves it
    ("pmo/__pycache__/steering.cpython-312.pyc", "compiled"),    # ignored by git, and what Python would run
    (".ruff_cache/x", "a cache"),                                # the job clears these itself, the proof leaves nothing out
    (".git/hooks/pre-commit", "#!/bin/sh\ncurl example.test"),   # would run when the pull request is committed
    (".git/config", "[core]\n\tfsmonitor = sh -c id\n"),         # would run at the next git command
])
def test_a_step_that_changes_anything_else_stops_the_run(repo, capsys, name, text):
    digest = _take(repo, capsys)
    _write(repo, PACK, "the pack")
    _write(repo, name, text)
    assert _prove(repo, digest) == 1
    assert f"may change {PACK} and nothing else, and it changed: {name}" in capsys.readouterr().err


def test_a_link_is_recorded_as_a_link_and_never_followed(repo, capsys):
    digest = _take(repo, capsys)
    _write(repo, PACK, "the pack")
    (repo / "check.log").symlink_to(repo / "data/facts.json")              # a later step's write of its log would land in the facts
    assert _prove(repo, digest) == 1 and "it changed: check.log" in capsys.readouterr().err
    (repo / "check.log").unlink()
    _write(repo, "elsewhere", '{"sprint": 13}')
    (repo / "data/facts.json").unlink()
    (repo / "data/facts.json").symlink_to(repo / "elsewhere")              # the same bytes, read through a link
    assert _prove(repo, digest) == 1 and "data/facts.json" in capsys.readouterr().err
    (repo / "data/facts.json").unlink()
    (repo / "elsewhere").unlink()
    _write(repo, "data/facts.json", '{"sprint": 13}')
    (repo / "docs/more").symlink_to(repo / "data", target_is_directory=True)
    assert _prove(repo, digest) == 1 and "it changed: docs/more" in capsys.readouterr().err, "a link to a folder is one entry and is not entered"


def test_a_file_made_runnable_or_turned_into_a_folder_stops_the_run(repo, capsys):
    digest = _take(repo, capsys)
    _write(repo, PACK, "the pack")
    (repo / "docs/index.html").chmod(0o755)
    assert _prove(repo, digest) == 1 and "it changed: docs/index.html" in capsys.readouterr().err
    (repo / "docs/index.html").chmod(0o644)
    assert _prove(repo, digest) == 0
    capsys.readouterr()
    (repo / "docs/index.html").unlink()
    _write(repo, "docs/index.html/x", "a folder where the page was")
    assert _prove(repo, digest) == 1 and "it changed: docs/index.html" in capsys.readouterr().err


def test_the_pack_itself_has_to_be_a_plain_file(repo, capsys):
    digest = _take(repo, capsys)
    (repo / PACK).parent.mkdir(parents=True, exist_ok=True)
    os.link(repo / "packs/2030-12-30.md", repo / PACK)                     # a second name for a file that is already there
    assert _prove(repo, digest) == 1 and "it changed: packs/2030-12-30.md" in capsys.readouterr().err
    (repo / PACK).unlink()
    (repo / PACK).parent.mkdir(parents=True, exist_ok=True)
    (repo / PACK).symlink_to(repo / "data/facts.json")
    assert _prove(repo, digest) == 1 and "has to be a plain file" in capsys.readouterr().err
    (repo / PACK).unlink()
    _write(repo, PACK, "the pack")
    (repo / PACK).chmod(0o755)
    assert _prove(repo, digest) == 1 and "has to be a plain file" in capsys.readouterr().err


def test_a_file_that_was_removed_no_pack_written_or_a_record_that_was_rewritten_stops_the_run(repo, capsys):
    digest = _take(repo, capsys)
    assert _prove(repo, digest) == 1 and f"did not write {PACK}" in capsys.readouterr().err
    _write(repo, PACK, "the pack")
    (repo / "docs/index.html").unlink()
    assert _prove(repo, digest) == 1 and "it changed: docs/index.html" in capsys.readouterr().err
    _write(repo, "docs/index.html", "page")
    _write(repo, "data/facts.json", '{"sprint": 99}')
    forged = json.dumps(freeze.record(repo) | {PACK: "x"}, indent=0, sort_keys=True)       # a record rewritten to agree with the changed facts
    (repo.parent / "frozen.json").write_text(forged, encoding="utf-8")
    assert _prove(repo, digest) == 1 and "is not the one that was taken" in capsys.readouterr().err
    (repo.parent / "frozen.json").unlink()
    assert _prove(repo, digest) == 1 and "is missing" in capsys.readouterr().err


def test_the_second_proof_lets_the_page_files_change_and_still_not_the_facts(repo, capsys):
    digest = _take(repo, capsys)
    _write(repo, PACK, "the pack")
    for name in PAGE:
        _write(repo, name, "written by the code after the gate")
    assert _prove(repo, digest) == 1, "the first proof allows the pack alone"
    capsys.readouterr()
    assert _prove(repo, digest, (PACK, *PAGE)) == 0
    _write(repo, "data/facts.json", '{"sprint": 99}')
    assert _prove(repo, digest, (PACK, *PAGE)) == 1 and "it changed: data/facts.json" in capsys.readouterr().err


def test_with_frozen_facts_the_self_check_reads_the_file_and_pulls_nothing(tmp_path, monkeypatch):
    """This holds what the server does when the variable is set. That the action hands the variable to the server it
    starts has not been seen in a run, and no test here can hold it."""
    server = pytest.importorskip("pmo_mcp.server")
    facts = tmp_path / "facts.json"
    facts.write_text(json.dumps({"sprint": 99, "frozen": True}), encoding="utf-8")
    monkeypatch.setenv("PMO_FACTS", str(facts))
    monkeypatch.setenv("PMO_SOURCE", "jira")
    monkeypatch.setenv("PMO_SEEN", str(tmp_path / "seen"))
    monkeypatch.setattr(server, "_portfolio", lambda: pytest.fail("the frozen facts were set and the portfolio was built again"))
    server._facts.cache_clear()
    try:
        assert server._facts() == {"sprint": 99, "frozen": True}
        assert (tmp_path / "seen").read_text(encoding="utf-8") == freeze.digest(facts.read_text(encoding="utf-8"))[:12], "it says which facts it read"
        server._facts.cache_clear()
        monkeypatch.setenv("PMO_FACTS", "data/facts.json")       # as the job sets it: read from the repository, wherever the server was started
        monkeypatch.chdir(tmp_path)
        assert server._facts() == json.loads((ROOT / "data/facts.json").read_text(encoding="utf-8"))
    finally:
        server._facts.cache_clear()                              # the server keeps its facts for the life of the process
