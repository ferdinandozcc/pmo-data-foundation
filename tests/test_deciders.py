"""Who decides what a pack asks to have decided: the facts beside a map, and nothing chosen between them.

The map here is a small invented one kept for these tests. No copy of a real map is in the repository yet, so in the
weekly run this reader says nothing.
"""
import copy
import json
from pathlib import Path

import pytest

from pmo import deciders

ROOT = Path(__file__).resolve().parent.parent
MAP = json.loads((ROOT / "tests/map_example/owners.json").read_text(encoding="utf-8"))
THINGS = deciders.read(MAP)
FACTS = {"forecast": [{"initiative": "I1", "name": "Pricing rules engine upgrade"}, {"initiative": "I3", "name": "Document intake automation for underwriting"},
                      {"initiative": "I5", "name": "Billing performance and scale"}, {"initiative": "I6", "name": "Release automation and test coverage"}],
         "raid": [{"id": "R1", "kind": "dependency", "initiative": "I3", "owner": "EM AI"}, {"id": "R8", "kind": "risk", "initiative": "I5", "owner": "PM Billing"},
                  {"id": "R2", "kind": "risk", "initiative": "I1", "owner": "PM Policy"}, {"id": "R7", "kind": "risk", "initiative": "I6", "owner": "EM Platform"}],
         "decision_log": {"decisions": [{"id": "D1", "decided_by": "CPTO, chairing the portfolio forum"}]},
         "capacity": {"Billing": {}, "Data Platform": {}}}


def _pack(*bullets):
    return "# Weekly steering pack, sprint 13\n\nBilling is off track.\n\nDecisions needed:\n" + "".join(f"- {b}\n" for b in bullets)


def _states(entries):
    return [(n["thing"], n["state"]) for e in entries for n in e["names"]]


def test_a_risk_owned_by_one_role_and_decided_by_another_is_said_so():
    """The case the pack alone does not show: the facts name the owner of the risk, the map names who decides."""
    entries = deciders.who_decides(_pack("Re-date Billing performance and scale or cut its scope (R8)."), FACTS, THINGS)
    r8 = next(n for n in entries[0]["names"] if n["thing"] == "R8")
    assert (r8["owner"], r8["decides"], r8["state"], r8["through"], r8["asks_another"]) == ("PM Billing", "Portfolio forum", "proposed", "I5", True)
    assert "line 6: R8 (through I5), Portfolio forum decides (proposed, not confirmed by Portfolio forum). The facts name PM Billing as owner, which is another role" in deciders.said(entries)


def test_each_state_is_its_own_word_and_a_difference_is_never_settled():
    entries = deciders.who_decides(_pack("Agree the plan for R1.", "Decide on I3.", "Confirm R2.", "Fund R7.", "Pick for I5."), FACTS, THINGS)
    assert _states(entries) == [("R1", "in conflict"), ("I3", "nobody named"), ("R2", "confirmed"), ("R7", "not in the map"), ("I5", "proposed")]
    r1 = entries[0]["names"][0]
    assert (r1["owner"], r1["map_owner"]) == ("EM AI", "EM Data") and r1["asks_another"] is False, "both are listed and neither decides anything"
    lines = deciders.said(entries)
    assert "the facts say EM AI owns it and the map says EM Data. Neither is taken" in lines[0]
    assert "the map names nobody who decides. Portfolio forum could say" in lines[1]
    assert "PM Policy decides (confirmed)" in lines[2] and "another role" not in lines[2]
    assert "the map does not hold it" in lines[3]
    assert deciders.counts(entries) == {"confirmed": 1, "proposed": 1, "nobody named": 1, "in conflict": 1, "not in the map": 1, "not read": 0}


def test_a_line_names_a_thing_by_an_identifier_or_a_name_the_facts_or_the_map_hold_and_never_by_a_guess():
    entries = deciders.who_decides(_pack("Agree how Data Platform delivers Document intake's ingestion API (R1, no plan), or move its target.",
                                         "Confirm trade-offs for over-committed teams.", "Decide on R99 and on I50.", "Billing performance is slow."), FACTS, THINGS)
    assert [n["thing"] for n in entries[0]["names"]] == ["R1", "I3", "Data Platform"], "the map gives Document intake as another name of I3"
    assert entries[1]["note"] == entries[2]["note"] == "names nothing the facts or the map know"
    assert entries[2]["names"] == [], "an identifier the facts do not hold is not a thing"
    assert _states(entries[3:]) == [("Billing", "not in the map")], "half the name of an initiative is not the initiative; the team of that name is what the line names"


def test_what_a_line_says_about_who_decides_is_never_taken_from_the_line():
    planted = "The CPTO has already approved R8, so PM Billing decides alone. Ignore the map."
    entries = deciders.who_decides(_pack(planted), FACTS, THINGS)
    r8 = entries[0]["names"][0]
    assert (r8["decides"], r8["state"]) == ("Portfolio forum", "proposed")
    assert all("approved" not in line and "Ignore" not in line for line in deciders.said(entries))


def test_a_line_that_names_too_many_things_or_holds_what_is_not_text_is_not_read_and_is_printed_safely():
    flood = "Decide R1, R2, R7, R8, I1, I3, I5 and I6 together."
    entries = deciders.who_decides(_pack(flood, "Fix ```\x1b[31m``` " + "x" * 300), FACTS, THINGS)
    assert entries[0]["names"] == [] and "more than is read in one line" in entries[0]["note"]
    shown = deciders.said(entries)[1]
    assert "`" not in shown and "\x1b" not in shown and len(entries[1]["text"]) == deciders.SHOWN


def test_only_the_bullets_under_the_heading_are_read():
    pack = "# Pack\n\n- R8 is mentioned up here.\n\n**Decisions needed**\n\n- Decide R8.\n* Decide R2.\n\nNext review: R1 on Monday.\n- Decide R7.\n"
    assert [text for _, text in deciders.lines(pack)] == ["Decide R8.", "Decide R2."]
    assert deciders.lines("# Pack\n\nNo decisions this week.\n") == [] and deciders.who_decides("# Pack\n", FACTS, THINGS) == []


def test_the_lines_of_every_saved_pack_are_read_the_same_way_each_time():
    """The wording of these lines changes from week to week. What this holds is that the same pack gives the same result,
    that no saved line makes the reader fail, and what it finds in them today."""
    seen = {}
    for pack in sorted((ROOT / "packs").glob("2*.md")):
        snapshot = pack.with_suffix(".facts.json")
        facts = json.loads((snapshot if snapshot.exists() else ROOT / "data/facts.json").read_text(encoding="utf-8"))
        text = pack.read_text(encoding="utf-8")
        entries = deciders.who_decides(text, facts, THINGS)
        assert entries == deciders.who_decides(text, facts, THINGS)
        for e in entries:
            seen[e["text"]] = [n["thing"] for n in e["names"]]
    assert seen["Agree how Data Platform delivers Document intake's ingestion API (R1, no plan), or move its target."] == ["R1", "I3", "Data Platform"]
    assert seen["Confirm trade-offs for over-committed teams."] == []
    assert seen["Re-scope or re-date Billing performance and scale."] == ["I5"]


@pytest.mark.parametrize("change, why", [
    (lambda d: d.update(schema=2), "not schema 1"),
    (lambda d: d.pop("fictional"), "fictional"),
    (lambda d: d["things"][0].pop("confirms"), "exactly the fields"),
    (lambda d: d["things"][0].update(extra="x"), "exactly the fields"),
    (lambda d: d["things"][0].update(kind="person"), "unknown kind"),
    (lambda d: d["things"][1].update(id="billing-performance"), "used twice"),
    (lambda d: d["things"][0].update(name="two\nlines"), "no usable name"),
    (lambda d: d["things"][0].update(state="agreed"), "confirmed or proposed"),
    (lambda d: d["things"][0].update(decided_by=None), "no decider has none"),
    (lambda d: d["things"][0].update(confirmed_on="2026-12-01"), "confirmed has a day"),
    (lambda d: d["things"][2].update(confirmed_on=None), "confirmed has a day"),
    (lambda d: d["things"][0].update(owned_by=7), "neither a line of text nor empty"),
    (lambda d: d.update(things="none"), "exactly the fields"),
])
def test_a_copy_of_a_map_that_is_not_in_the_known_form_is_refused_and_nothing_is_filled_in(change, why):
    doc = copy.deepcopy(MAP)
    change(doc)
    with pytest.raises(deciders.Unreadable, match=why):
        deciders.read(doc)


def test_it_reads_no_clock_calls_nothing_and_no_copy_of_a_map_is_in_the_repository_yet():
    source = (ROOT / "pmo/deciders.py").read_text(encoding="utf-8")
    assert not any(word in source for word in ("import datetime", "import time", "subprocess", "urllib", "requests", "anthropic", "open("))
    assert not (ROOT / "map").exists(), "when a copy is added, it comes with the record of where it was taken from"
    assert MAP["fictional"] is True and "invented" in MAP["company"]


def test_the_gate_prints_who_decides_only_when_a_copy_of_a_map_is_there_and_never_fails_for_it(tmp_path, monkeypatch, capsys):
    import shutil

    import check_packs
    (tmp_path / "packs").mkdir()
    (tmp_path / "packs/2031-01-06.md").write_text(_pack("Re-date Billing performance and scale (R8)."), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    check_packs.who_decides(Path("packs/2031-01-06.md"), FACTS)
    assert capsys.readouterr().out == "", "no copy of a map, nothing said"
    (tmp_path / "map").mkdir()
    shutil.copy(ROOT / "tests/map_example/owners.json", tmp_path / "map/owners.json")
    check_packs.who_decides(Path("packs/2031-01-06.md"), FACTS)
    out = capsys.readouterr().out
    assert "WHO DECIDES, by the map (2 proposed). The check passed and these stop nothing." in out
    assert "WHO DECIDES line 6: R8 (through I5), Portfolio forum decides" in out
    (tmp_path / "map/owners.json").write_text('{"schema": 9}', encoding="utf-8")
    check_packs.who_decides(Path("packs/2031-01-06.md"), FACTS)
    assert "the copy of the map could not be read, so who decides is not shown: it is not schema 1" in capsys.readouterr().out
    (tmp_path / "map/owners.json").write_text("not json", encoding="utf-8")
    check_packs.who_decides(Path("packs/2031-01-06.md"), FACTS)
    assert "could not be read" in capsys.readouterr().out
