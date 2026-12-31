"""The copy of the map in map/ is one export of one commit of permeable, and nothing typed here passes for it."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import sync_map  # noqa: E402

from pmo import deciders  # noqa: E402

SMALL = (ROOT / "tests/map_example/owners.small.json").read_bytes()


def _git(where, *args):
    subprocess.run(["git", "-C", str(where), "-c", "user.name=t", "-c", "user.email=t@example.com", *args], check=True, capture_output=True)  # noqa: S603, S607


@pytest.fixture
def other(tmp_path):
    """A stand-in for a checkout of permeable: a repository whose `python -m permeable ... owners` prints one file."""
    there = tmp_path / "other"
    (there / "permeable").mkdir(parents=True)
    (there / "permeable/__init__.py").write_text("", encoding="utf-8")
    (there / "permeable/__main__.py").write_text(
        "import sys, pathlib\nassert sys.argv[1:] == ['--map', 'examples/tavrine', 'owners'], sys.argv\n"
        "sys.stdout.buffer.write(pathlib.Path('out.json').read_bytes())\n", encoding="utf-8")
    (there / "out.json").write_bytes(SMALL)
    _git(tmp_path, "init", "-q", "-b", "main", str(there))
    _git(there, "add", "-A")
    _git(there, "commit", "-q", "-m", "a map")
    _git(there, "update-ref", "refs/remotes/origin/main", "HEAD")
    return there


def _taken(other, tmp_path):
    copy, record = tmp_path / "map/owners.json", tmp_path / "map/owners.source.json"
    return copy, record, sync_map.take(other, copy, record)


def test_the_committed_copy_is_the_file_its_record_names_and_the_gate_reads_it():
    assert sync_map.problems() == []
    kept = json.loads(sync_map.RECORD.read_text(encoding="utf-8"))
    doc = json.loads(sync_map.COPY.read_text(encoding="utf-8"))
    assert kept["repo"] == "https://github.com/ferdinandozcc/permeable" and sync_map._whole(kept["commit"])
    assert doc["fictional"] is True and deciders.read(doc), "the company of the map is invented and says so"
    assert kept["sha256"] == hashlib.sha256(sync_map.COPY.read_bytes()).hexdigest()


def test_taking_writes_the_export_as_it_is_with_the_commit_it_came_from(other, tmp_path):
    copy, record, kept = _taken(other, tmp_path)
    assert copy.read_bytes() == SMALL, "not a byte is changed on the way"
    assert set(kept) == sync_map.KEYS and sync_map._whole(kept["commit"]) and deciders.DAY.fullmatch(kept["committed_on"])
    assert json.loads(record.read_text(encoding="utf-8")) == kept
    assert sync_map.problems(copy, record) == [] and sync_map.prove(other, copy, record) == []


def test_a_copy_edited_here_fails_the_check(other, tmp_path):
    copy, record, _ = _taken(other, tmp_path)
    copy.write_bytes(copy.read_bytes() + b"\n")        # one byte is enough
    assert any("is not the file" in line for line in sync_map.problems(copy, record))


def test_a_copy_and_a_record_written_together_by_hand_pass_the_check_and_fail_the_proof(other, tmp_path):
    """What the check alone cannot see, and why CI fetches the commit and runs its export."""
    copy, record, kept = _taken(other, tmp_path)
    doc = json.loads(copy.read_text(encoding="utf-8"))
    doc["company"] = "Another invented company"
    copy.write_text(json.dumps(doc), encoding="utf-8")
    record.write_text(json.dumps(dict(kept, sha256=hashlib.sha256(copy.read_bytes()).hexdigest())), encoding="utf-8")
    assert sync_map.problems(copy, record) == [], "the two agree with each other"
    assert sync_map.prove(other, copy, record) == [f"owners.json is not what commit {kept['commit'][:7]} of https://github.com/ferdinandozcc/permeable exports. "
                                                   "Somebody wrote the copy and its record by hand"]


def test_the_proof_wants_the_checkout_at_the_recorded_commit(other, tmp_path):
    copy, record, kept = _taken(other, tmp_path)
    (other / "note.txt").write_text("later", encoding="utf-8")
    _git(other, "add", "-A")
    _git(other, "commit", "-q", "-m", "later")
    assert sync_map.prove(other, copy, record) == [f"{other} is not at the commit owners.source.json names, {kept['commit'][:7]}"]


def test_nothing_is_taken_from_a_checkout_no_commit_names(other, tmp_path):
    (other / "out.json").write_bytes(SMALL + b" ")
    with pytest.raises(SystemExit, match="not committed"):
        sync_map.take(other, tmp_path / "map/owners.json", tmp_path / "map/owners.source.json")
    _git(other, "add", "-A")
    _git(other, "commit", "-q", "-m", "on a branch, never merged")
    with pytest.raises(SystemExit, match="not on origin/main"):
        sync_map.take(other, tmp_path / "map/owners.json", tmp_path / "map/owners.source.json")
    assert not (tmp_path / "map").exists(), "nothing was written"


@pytest.mark.parametrize("change, why", [(lambda d: d.update(schema=2), "the reader here does not take"), (lambda d: d.update(fictional=False), "fictional"),
                                         (lambda d: d.pop("as_of"), "the reader here does not take"), (lambda d: d["things"][0].pop("confirms"), "the reader here does not take")])
def test_an_export_the_reader_does_not_take_or_of_a_real_company_is_not_written(other, tmp_path, change, why):
    doc = json.loads(SMALL)
    change(doc)
    (other / "out.json").write_text(json.dumps(doc), encoding="utf-8")
    _git(other, "add", "-A")
    _git(other, "commit", "-q", "-m", "another form")
    _git(other, "update-ref", "refs/remotes/origin/main", "HEAD")
    with pytest.raises(SystemExit, match=why):
        sync_map.take(other, tmp_path / "map/owners.json", tmp_path / "map/owners.source.json")
    assert not (tmp_path / "map").exists()


def test_a_copy_without_its_record_or_a_record_that_names_something_else_fails(other, tmp_path):
    copy, record, kept = _taken(other, tmp_path)
    assert sync_map.problems(tmp_path / "none.json", tmp_path / "none.source.json") == [], "no map kept is not a fault"
    for change, why in ((dict(kept, repo="https://github.com/someone/else"), "another repository"), (dict(kept, commit="5759b18"), "no whole commit"),
                        (dict(kept, as_of="2020-01-01"), "another schema or day"), (dict(kept, committed_on="today"), "the day of its commit"),
                        ({k: v for k, v in kept.items() if k != "as_of"}, "exactly these lines"), (dict(kept, by="a person"), "exactly these lines")):
        record.write_text(json.dumps(change), encoding="utf-8")
        assert any(why in line for line in sync_map.problems(copy, record)), why
    shutil.move(record, tmp_path / "elsewhere.json")
    assert sync_map.problems(copy, record) == ["owners.json and owners.source.json come together, and one of them is missing"]


def test_ci_fetches_the_recorded_commit_and_runs_its_export_after_everything_else():
    steps = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))["jobs"]["checks"]["steps"]
    runs = [s.get("run", "") for s in steps]
    assert "python tools/sync_map.py --check" in runs
    fetch = next(s for s in steps if s.get("with", {}).get("repository") == "ferdinandozcc/permeable")
    assert fetch["with"]["ref"] == "${{ steps.map.outputs.commit }}" and fetch["with"]["persist-credentials"] is False
    assert len(fetch["uses"].split("@")[1]) == 40, "pinned by commit like every other action"
    assert steps[-1]["run"] == "python tools/sync_map.py --prove .permeable" and steps.index(fetch) == len(steps) - 2
    assert "ruff" not in " ".join(runs[steps.index(fetch):]), "nothing lints or tests the other repository's files"


def test_the_commit_printed_for_the_workflow_is_a_whole_commit_or_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sync_map, "RECORD", tmp_path / "owners.source.json")
    assert sync_map.main(["--commit"]) == 0 and capsys.readouterr().out == "\n", "no record, no commit, and the two steps are skipped"
    (tmp_path / "owners.source.json").write_text(json.dumps({"commit": "main; echo x"}), encoding="utf-8")
    assert sync_map.main(["--commit"]) == 1 and capsys.readouterr().out == ""
    (tmp_path / "owners.source.json").write_text(json.dumps({"commit": "a" * 40}), encoding="utf-8")
    assert sync_map.main(["--commit"]) == 0 and capsys.readouterr().out == "a" * 40 + "\n"
