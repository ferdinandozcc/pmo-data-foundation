"""The verdicts kept on every saved pack are what the check says today, and a check that changes its mind is seen."""
import json

import pytest

import replay


def _kept() -> dict:
    return json.loads(replay.REPLAY.read_text(encoding="utf-8"))


def _newest_kept():
    """The newest pack that is in the kept file. A pack the weekly job added since is not, and the tests must not lean on it."""
    return replay.PACKS / max(_kept()["packs"])


def test_the_kept_verdicts_and_the_readme_table_are_what_the_check_says_today(capsys):
    assert replay.main(["--check"]) == 0
    kept = json.loads(replay.REPLAY.read_text(encoding="utf-8"))
    assert set(kept["packs"]) <= {p.name for p in replay.saved()} and len(kept["packs"]) >= 6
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
    assert broken and broken != text


def test_the_fault_on_odds_gives_an_initiative_a_figure_that_is_anothers():
    pack = replay.saved()[-1]
    text, facts = pack.read_text(encoding="utf-8"), json.loads(pack.with_suffix(".facts.json").read_text(encoding="utf-8"))
    broken = replay.other_initiative(text, facts)
    line = next(ln for ln, was in zip(broken.splitlines(), text.splitlines(), strict=True) if ln != was)
    row = next(r for r in facts["forecast"] if r["name"] in line)
    assert f"{row['on_time_probability_pct']}%" not in line
    assert any(f"{r['on_time_probability_pct']}%" in line for r in facts["forecast"] if r is not row)


def test_a_check_that_changes_its_mind_fails_until_the_new_verdicts_are_committed(monkeypatch, capsys):
    monkeypatch.setattr(replay, "check", lambda *a, **k: {"passed": True})     # a check that lets everything through
    assert replay.main(["--check"]) == 1
    said = capsys.readouterr().err
    assert "Two real percentages swapped: was flagged, is passed" in said, "a check that no longer flags is a check that changed its mind"
    assert "An invented percentage: was refused, is passed" in said and "packs/replay.json is not what the check says today" in said
    monkeypatch.setattr(replay, "check", lambda *a, **k: {"passed": False})    # and one that refuses everything
    assert replay.main(["--check"]) == 1 and "Two real percentages swapped: was flagged, is refused" in capsys.readouterr().err


def test_a_table_typed_by_hand_fails(tmp_path, monkeypatch):
    now = replay.verdicts(set(_kept()["packs"]))
    built = replay.table(now)
    ok, made, flagged, through = replay.counts(now)
    typed = built.replace(f"let {through} pass with nothing said.", f"let {through - 1} pass with nothing said.")
    assert typed != built
    copy = tmp_path / "README.md"
    copy.write_text(replay.README.read_text(encoding="utf-8").replace(built, typed), encoding="utf-8")
    monkeypatch.setattr(replay, "README", copy)
    assert replay.main(["--check"]) == 1


def test_a_pack_that_stops_passing_as_saved_is_named(monkeypatch, capsys):
    real = replay.check
    newest = _newest_kept().read_text(encoding="utf-8")
    monkeypatch.setattr(replay, "check", lambda text, facts, *a, **k: {"passed": False} if text == newest else real(text, facts, *a, **k))
    assert replay.main(["--check"]) == 1 and "as saved: was passed, is refused" in capsys.readouterr().err


def test_a_fault_that_cannot_be_made_is_said_so_and_never_crashes_the_replay(monkeypatch):
    def broken(text, facts):
        raise KeyError("remaining_items")
    monkeypatch.setitem(replay.FAULTS, "A real number said of something the facts do not hold", broken)
    rows = replay.verdicts()["packs"].values()
    assert all(row["faults"]["A real number said of something the facts do not hold"] == "could not be made" for row in rows)
    assert replay.table({"written_by": "", "packs": {}}).count("No saved pack has been replayed yet.") == 1


def test_an_invented_id_or_figure_is_never_one_the_facts_hold():
    facts = {"forecast": [], "x": "D99 R99 97.31 2031-07"}
    assert "D98" in replay.unknown_id("", facts) and "96.47%" in replay.invented("", facts) and "2032-07" in replay.month_only("", facts)


def test_ci_fails_a_pack_with_no_facts_of_its_own_and_a_draft_in_progress_does_not(tmp_path, monkeypatch, capsys):
    import shutil

    import check_packs
    (tmp_path / "packs").mkdir()
    (tmp_path / "data").mkdir()
    newest = replay.saved()[-1]
    shutil.copy(newest, tmp_path / "packs" / "draft.md")
    shutil.copy(newest.with_suffix(".facts.json"), tmp_path / "data" / "facts.json")
    monkeypatch.chdir(tmp_path)
    assert check_packs.main(["packs/draft.md"]) == 0                                  # while drafting, the newest facts stand in
    assert check_packs.main(["--require-snapshots", "packs/draft.md"]) == 1 and "has no draft.facts.json" in capsys.readouterr().out
    assert "python check_packs.py --require-snapshots" in (replay.ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")


def test_the_readme_says_what_the_check_does_not_tell_and_ci_runs_the_replay():
    readme = replay.README.read_text(encoding="utf-8")
    section = readme[readme.index("What the grounding check catches, and what it does not"):readme.index("Five minutes, and where to look")]
    assert "It cannot tell when a real number is attached to the wrong thing" in section and "may be missed more often than this" in section
    assert "python replay.py --check" in (replay.ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")


def test_a_pack_the_weekly_job_adds_does_not_fail_the_check_and_is_named(tmp_path, monkeypatch, capsys):
    import shutil
    packs = tmp_path / "packs"
    shutil.copytree(replay.PACKS, packs)
    newest = _newest_kept()
    shutil.copy(newest, packs / "2031-01-06.md")
    shutil.copy(newest.with_suffix(".facts.json"), packs / "2031-01-06.facts.json")
    monkeypatch.setattr(replay, "PACKS", packs)
    assert replay.main(["--check"]) == 0
    said = capsys.readouterr().out
    assert "Not in the kept file yet: 2031-01-06.md. As saved it passed." in said and "pass with nothing said" in said
    (packs / newest.name).unlink()
    assert replay.main(["--check"]) == 1 and "is no longer a saved pack" in capsys.readouterr().err


def test_a_fault_that_was_renamed_is_said_and_does_not_crash_the_check(monkeypatch, tmp_path, capsys):
    kept = _kept()
    for row in kept["packs"].values():
        row["faults"]["A fault of an older day"] = "passed"
    copy = tmp_path / "replay.json"
    copy.write_text(json.dumps(kept, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    monkeypatch.setattr(replay, "REPLAY", copy)
    assert replay.main(["--check"]) == 1 and "A fault of an older day: was passed, is no longer a fault" in capsys.readouterr().err


def test_what_the_check_is_for_is_refused_in_every_saved_pack():
    """A figure or an identifier that is in no fact is the check's own job. The other kinds are left to a person and are not asserted here."""
    kept = _kept()
    own = [name for name, kind in replay.KINDS.items() if kind == replay.ABSENT]
    assert len(own) == 12
    for pack, row in kept["packs"].items():
        assert [row["faults"][name] for name in own] == ["refused"] * 12, pack


def test_a_true_line_that_starts_to_raise_an_alarm_fails_the_check(monkeypatch, capsys):
    real = replay.check
    monkeypatch.setattr(replay, "check", lambda text, f, **k: real(text, f, **k) | {"to_read": [{"kind": "not read"}]})   # a check that flags everything
    assert replay.main(["--check"]) == 1
    assert "A true line with a team's load beside it: was passed, is flagged" in capsys.readouterr().err


def test_a_flag_never_refuses_a_pack_and_is_in_the_result_only_when_there_is_one():
    from pmo import steering
    pack = replay.saved()[-1]
    text, f = pack.read_text(encoding="utf-8"), json.loads(pack.with_suffix(".facts.json").read_text(encoding="utf-8"))
    assert "to_read" not in steering.check(text, f) and "to_read" not in steering.check(text, f, full_pack=False)
    for name, kind in replay.KINDS.items():
        if kind == replay.ABSENT:
            continue
        got = steering.check(replay.FAULTS[name](text, f), f)
        if got.get("to_read"):
            assert got["passed"] and replay.verdict(got) == "flagged" and not got["ungrounded_numbers"], name
    assert replay.verdict({"passed": False, "to_read": [1]}) == "refused" and replay.verdict({"passed": True}) == "passed"
