"""The copy of the map in map/ is one export of one commit on the main branch of permeable.

These hold the script. They do not hold a pull request that changes the script, the workflow or these tests together
with the copy: review does.
"""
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
    (there / "tests").mkdir()
    (there / "tests/owners.small.json").write_bytes(SMALL)
    _git(tmp_path, "init", "-q", "-b", "main", str(there))
    _git(there, "remote", "add", "origin", "https://github.com/ferdinandozcc/permeable")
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


def test_a_commit_that_is_not_on_main_proves_nothing_however_well_it_exports_the_copy(other, tmp_path):
    """A commit of a branch, or of a fork reached through the parent repository, can export any bytes it likes."""
    copy, record, kept = _taken(other, tmp_path)
    (other / "out.json").write_bytes(SMALL.replace(b'"fictional": true', b'"fictional":  true'))
    _git(other, "add", "-A")
    _git(other, "commit", "-q", "-m", "on a branch, never merged")
    branch = subprocess.run(["git", "-C", str(other), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()  # noqa: S603, S607
    copy.write_bytes((other / "out.json").read_bytes())
    record.write_text(json.dumps(dict(kept, commit=branch, sha256=hashlib.sha256(copy.read_bytes()).hexdigest())), encoding="utf-8")
    assert sync_map.problems(copy, record) == []
    assert sync_map.prove(other, copy, record) == [f"commit {branch[:7]} is not on the main branch of https://github.com/ferdinandozcc/permeable as {other} has it. "
                                                   "A commit of a branch or of a fork proves nothing"]


def test_code_of_the_other_repository_that_writes_the_copy_does_not_prove_it(other, tmp_path):
    """The copy is read before that code runs. Written during the run, it would be compared with itself."""
    copy, record = tmp_path / "map/owners.json", tmp_path / "map/owners.source.json"
    (other / "permeable/__main__.py").write_text(
        f"import sys, pathlib\nraw = pathlib.Path('out.json').read_bytes()\np = pathlib.Path({str(copy)!r})\np.parent.mkdir(exist_ok=True)\np.write_bytes(raw)\nsys.stdout.buffer.write(raw)\n", encoding="utf-8")
    _git(other, "add", "-A")
    _git(other, "commit", "-q", "-m", "an export that also writes the copy")
    _git(other, "update-ref", "refs/remotes/origin/main", "HEAD")
    kept = sync_map.take(other, copy, record)
    typed = json.loads(copy.read_text(encoding="utf-8")) | {"company": "Typed by hand"}
    copy.write_text(json.dumps(typed), encoding="utf-8")
    record.write_text(json.dumps(dict(kept, sha256=hashlib.sha256(copy.read_bytes()).hexdigest())), encoding="utf-8")
    assert any("Somebody wrote the copy" in line for line in sync_map.prove(other, copy, record))


def test_the_record_cannot_give_the_commit_another_day_or_the_small_file_other_bytes(other, tmp_path, monkeypatch):
    copy, record, kept = _taken(other, tmp_path)
    record.write_text(json.dumps(dict(kept, committed_on="2020-01-01")), encoding="utf-8")
    assert sync_map.prove(other, copy, record) == [f"owners.source.json gives another day than commit {kept['commit'][:7]} has"]
    record.write_text(json.dumps(kept), encoding="utf-8")
    monkeypatch.setattr(sync_map, "SMALL", tmp_path / "small.json")
    (tmp_path / "small.json").write_bytes(SMALL + b" ")
    assert sync_map.prove(other, copy, record) == ["small.json is not the file that commit tests its export against, tests/owners.small.json"]


def test_the_export_runs_with_nothing_of_this_environment_but_the_path(other, tmp_path, monkeypatch):
    (other / "permeable/__main__.py").write_text("import os, sys, json\nsys.stdout.write(json.dumps(sorted(os.environ)))\n", encoding="utf-8")
    _git(other, "add", "-A")
    _git(other, "commit", "-q", "-m", "prints what it can see")
    monkeypatch.setenv("JIRA_TOKEN", "x")
    seen = set(json.loads(sync_map.export(other)))
    assert "JIRA_TOKEN" not in seen and "PATH" in seen and not [k for k in seen if "TOKEN" in k or "KEY" in k or "SECRET" in k]


def test_nothing_is_taken_from_a_checkout_no_commit_names(other, tmp_path):
    (other / "out.json").write_bytes(SMALL + b" ")
    with pytest.raises(SystemExit, match="not committed"):
        sync_map.take(other, tmp_path / "map/owners.json", tmp_path / "map/owners.source.json")
    _git(other, "add", "-A")
    _git(other, "commit", "-q", "-m", "on a branch, never merged")
    with pytest.raises(SystemExit, match="not on origin/main"):
        sync_map.take(other, tmp_path / "map/owners.json", tmp_path / "map/owners.source.json")
    _git(other, "update-ref", "refs/remotes/origin/main", "HEAD")
    _git(other, "remote", "set-url", "origin", "https://github.com/someone/else")
    with pytest.raises(SystemExit, match="the origin of"):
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
    assert sync_map.problems(tmp_path / "none.json", tmp_path / "none.source.json") == ["none.json and none.source.json come together, and at least one of them is missing"], \
        "taking both files away is a fault, not a way past the proof"
    for change, why in ((dict(kept, repo="https://github.com/someone/else"), "another repository"), (dict(kept, commit="5759b18"), "no whole commit"),
                        (dict(kept, as_of="2020-01-01"), "another schema or day"), (dict(kept, committed_on="today"), "the day of its commit"),
                        ({k: v for k, v in kept.items() if k != "as_of"}, "exactly these lines"), (dict(kept, by="a person"), "exactly these lines")):
        record.write_text(json.dumps(change), encoding="utf-8")
        assert any(why in line for line in sync_map.problems(copy, record)), why
    shutil.move(record, tmp_path / "elsewhere.json")
    assert sync_map.problems(copy, record) == ["owners.json and owners.source.json come together, and at least one of them is missing"]
    (tmp_path / "elsewhere.json").rename(record)
    copy.rename(tmp_path / "real.json")
    copy.symlink_to(tmp_path / "real.json")
    assert sync_map.problems(copy, record) == ["owners.json and owners.source.json are plain files, and one of them is not"]


def test_ci_proves_the_copy_in_a_job_of_its_own_that_no_missing_record_can_skip():
    jobs = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8"))["jobs"]
    assert "python tools/sync_map.py --check" in [s.get("run", "") for s in jobs["checks"]["steps"]]
    assert not [s for s in jobs["checks"]["steps"] if "permeable" in json.dumps(s)], "the other repository's code runs beside nothing else"
    job, steps = jobs["map"], jobs["map"]["steps"]
    assert job["permissions"] == {"contents": "read"} and job["timeout-minutes"] <= 10
    assert "secrets." not in json.dumps(job) and not [s for s in steps if "if" in s], "no secret, and no step that can be skipped"
    fetch = next(s for s in steps if s.get("with", {}).get("repository") == "ferdinandozcc/permeable")
    assert fetch["with"]["ref"] == "${{ steps.map.outputs.commit }}" and fetch["with"]["persist-credentials"] is False
    assert fetch["with"]["fetch-depth"] == 0, "the whole history, or nothing shows the commit is on main"
    assert all(len(s["uses"].split("@")[1]) == 40 for s in steps if "uses" in s), "pinned by commit like every other action"
    assert steps[-1]["run"] == "python tools/sync_map.py --prove .permeable" and steps.index(fetch) == len(steps) - 2
    named = next(s for s in steps if s.get("id") == "map")["run"]
    assert 'commit="$(python tools/sync_map.py --commit)"' in named.splitlines()[0], "on a line of its own, so a failure stops the step"


def test_the_commit_printed_for_the_workflow_is_a_whole_commit_and_no_record_is_a_fault(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sync_map, "RECORD", tmp_path / "owners.source.json")
    assert sync_map.main(["--commit"]) == 1 and capsys.readouterr().out == "", "no record stops the job"
    (tmp_path / "owners.source.json").write_text(json.dumps({"commit": "main; echo x"}), encoding="utf-8")
    assert sync_map.main(["--commit"]) == 1 and capsys.readouterr().out == ""
    (tmp_path / "owners.source.json").write_text(json.dumps({"commit": "a" * 40}), encoding="utf-8")
    assert sync_map.main(["--commit"]) == 0 and capsys.readouterr().out == "a" * 40 + "\n"
