"""The verdicts kept on every saved pack are what the check says today, and a check that changes its mind is seen."""
import json

import pytest

import replay


def test_the_kept_verdicts_and_the_readme_table_are_what_the_check_says_today(capsys):
    assert replay.main(["--check"]) == 0
    kept = json.loads(replay.REPLAY.read_text(encoding="utf-8"))
    assert set(kept["packs"]) == {p.name for p in replay.saved()} and len(kept["packs"]) >= 6
    assert all(row["as_saved"] == "passed" for row in kept["packs"].values())          # every merged pack still passes
    assert all(set(row["faults"]) == set(replay.FAULTS) for row in kept["packs"].values())


def test_every_saved_pack_has_the_facts_it_was_written_from():
    """Without its own snapshot a pack would be checked against the newest facts, which are another week's."""
    for pack in replay.saved():
        assert pack.with_suffix(".facts.json").is_file(), pack.name


@pytest.mark.parametrize("name", list(replay.FAULTS))
def test_each_fault_changes_the_text_and_makes_it_wrong(name):
    pack = replay.saved()[-1]
    text, facts = pack.read_text(encoding="utf-8"), json.loads(pack.with_suffix(".facts.json").read_text(encoding="utf-8"))
    broken = replay.FAULTS[name](text, facts)
    assert broken and broken != text and len(broken) >= len(text) - 2


def test_the_fault_on_odds_gives_an_initiative_a_figure_that_is_anothers():
    pack = replay.saved()[-1]
    text, facts = pack.read_text(encoding="utf-8"), json.loads(pack.with_suffix(".facts.json").read_text(encoding="utf-8"))
    broken = replay.other_initiative(text, facts)
    line = next(ln for ln, was in zip(broken.splitlines(), text.splitlines(), strict=True) if ln != was)
    row = next(r for r in facts["forecast"] if r["name"] in line)
    assert f"{row['on_time_probability_pct']}%" not in line
    assert any(f"{r['on_time_probability_pct']}%" in line for r in facts["forecast"] if r is not row)


def test_a_check_that_changes_its_mind_fails_until_the_new_verdicts_are_committed(monkeypatch, capsys):
    monkeypatch.setattr(replay, "check", lambda text, facts, full_pack=True: {"passed": True})     # a check that lets everything through
    assert replay.main(["--check"]) == 1
    said = capsys.readouterr().err
    assert "An invented percentage: was refused, is passed" in said and "packs/replay.json is not what the check says today" in said
    monkeypatch.setattr(replay, "check", lambda text, facts, full_pack=True: {"passed": False})    # and one that refuses everything
    assert replay.main(["--check"]) == 1 and "Two real percentages swapped: was passed, is refused" in capsys.readouterr().err


def test_a_table_typed_by_hand_fails(tmp_path, monkeypatch):
    copy = tmp_path / "README.md"
    copy.write_text(replay.README.read_text(encoding="utf-8").replace("the check let 42 through", "the check let 2 through")
                    if "the check let 42 through" in replay.README.read_text(encoding="utf-8")
                    else replay.README.read_text(encoding="utf-8").replace("| 6 | 0 | 6 |", "| 6 | 6 | 0 |", 1), encoding="utf-8")
    monkeypatch.setattr(replay, "README", copy)
    assert replay.main(["--check"]) == 1


def test_the_readme_says_what_the_check_does_not_tell_and_ci_runs_the_replay():
    readme = replay.README.read_text(encoding="utf-8")
    section = readme[readme.index("What the grounding check catches, and what it does not"):readme.index("Five minutes, and where to look")]
    assert "It cannot tell whether a real figure is said of the wrong thing" in section and "is a floor" in section
    assert "python replay.py --check" in (replay.ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")


def test_a_pack_the_weekly_job_adds_does_not_fail_the_check_and_is_named(tmp_path, monkeypatch, capsys):
    import shutil
    packs = tmp_path / "packs"
    shutil.copytree(replay.PACKS, packs)
    newest = replay.saved()[-1]
    shutil.copy(newest, packs / "2031-01-06.md")
    shutil.copy(newest.with_suffix(".facts.json"), packs / "2031-01-06.facts.json")
    monkeypatch.setattr(replay, "PACKS", packs)
    assert replay.main(["--check"]) == 0 and "Not replayed yet: 2031-01-06.md." in capsys.readouterr().out
    (packs / newest.name).unlink()
    assert replay.main(["--check"]) == 1 and "is no longer a saved pack" in capsys.readouterr().err
