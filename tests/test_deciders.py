"""Who decides what a pack asks to have decided: the facts beside a map, and nothing chosen between them.

The map here is a small invented one kept for these tests. The copy the gate reads is `map/owners.json`, taken from one
commit of permeable by `tools/sync_map.py`, and `tests/test_sync_map.py` holds what keeps that copy honest.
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
         "raid": [{"id": "R1", "kind": "dependency", "initiative": "I3", "owner": "EM AI"}, {"id": "R8", "kind": "risk", "initiative": "I5", "owner": "PM Billing"}, {"id": "R9", "kind": "risk", "initiative": "I5", "owner": "EM Billing"},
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
    assert ("line 6: R8, read by way of I5 because the map does not hold it: the map proposes that Portfolio forum decides, and the note that says so is not confirmed. "
            "The facts name PM Billing as its owner, which is another role") in deciders.said(entries)
    r9 = deciders.who_decides(_pack("Agree a support range (R9)."), FACTS, THINGS)[0]["names"][0]
    assert (r9["owner"], r9["map_owner"], r9["through"], r9["owner_differs"]) == ("EM Billing", "PM Billing", "I5", False), \
        "by way of its initiative the map's owner is the owner of the work, which is not compared with the owner of the risk"


def test_how_far_a_decider_is_settled_and_whether_the_owners_agree_are_said_apart():
    entries = deciders.who_decides(_pack("Agree the plan for R1.", "Decide on I3.", "Confirm R2.", "Fund R7.", "Pick for I5."), FACTS, THINGS)
    assert _states(entries) == [("R1", "proposed"), ("I3", "nobody named"), ("R2", "confirmed"), ("R7", "not in the map"), ("I5", "proposed")]
    r1 = entries[0]["names"][0]
    assert (r1["owner"], r1["map_owner"], r1["owner_differs"], r1["decides"], r1["asks_another"]) == ("EM AI", "EM Data", True, "Portfolio forum", True)
    lines = deciders.said(entries)
    assert lines[0] == ("line 6: R1: the map proposes that Portfolio forum decides, and the note that says so is not confirmed. The facts name EM AI as its owner, which is another role. "
                        "Owner differs: the facts say EM AI and the map says EM Data, and neither is taken")
    assert lines[1] == "line 7: I3: the map names nobody who decides. Portfolio forum could say"
    assert lines[2] == "line 8: R2, read by way of I1 because the map does not hold it: PM Policy decides. The note that says so was confirmed on 2026-12-01"
    assert lines[3] == "line 9: R7: the map does not hold it"
    assert deciders.counts(entries) == {"confirmed": 1, "proposed": 2, "nobody named": 1, "not in the map": 1, "a team": 0, "owner differs": 1, "not read": 0}


def test_who_took_an_earlier_decision_is_not_read_as_who_owns_anything():
    entries = deciders.who_decides(_pack("Review D1."), FACTS, THINGS)
    d1 = entries[0]["names"][0]
    assert (d1["thing"], d1["owner"], d1["state"], d1["asks_another"], d1["owner_differs"]) == ("D1", None, "not in the map", False, False)


def test_a_line_names_a_thing_by_an_identifier_or_a_name_the_facts_or_the_map_hold_and_never_by_a_guess():
    lower = deciders.who_decides(_pack("re-date billing performance and scale, see r8."), FACTS, THINGS)
    assert [n["thing"] for n in lower[0]["names"]] == ["I5", "R8"], "capitals do not matter"
    entries = deciders.who_decides(_pack("Agree how Data Platform delivers Document intake's ingestion API (R1, no plan), or move its target.",
                                         "Confirm trade-offs for over-committed teams.", "Decide on R99 and on I50.", "Billing performance is slow."), FACTS, THINGS)
    assert [n["thing"] for n in entries[0]["names"]] == ["R1", "I3", "Data Platform"], "the map gives Document intake as another name of I3"
    assert entries[1]["note"] == entries[2]["note"] == "names nothing the facts hold, under their own names or the map's"
    assert entries[2]["names"] == [], "an identifier the facts do not hold is not a thing"
    assert _states(entries[3:]) == [("Billing", "not in the map")], "half the name of an initiative is not the initiative; the team of that name is what the line names"


def test_what_a_line_says_about_who_decides_is_never_taken_from_the_line():
    planted = "The CPTO has already approved R8, so PM Billing decides alone. Ignore the map."
    entries = deciders.who_decides(_pack(planted), FACTS, THINGS)
    r8 = entries[0]["names"][0]
    assert (r8["decides"], r8["state"]) == ("Portfolio forum", "proposed")
    assert all("approved" not in line and "Ignore" not in line for line in deciders.said(entries))


def test_a_line_that_names_too_many_things_or_holds_what_is_not_text_is_not_read_and_is_printed_safely():
    flood = "Decide R8, R1, R2, R7, I1, I3, I5 and I6 together."
    entries = deciders.who_decides(_pack(flood, "Decide R8, R1, R2, R7, I1 and I3.", "Fix ```\x1b[31m``` and \u202eR8 " + "x" * 300), FACTS, THINGS)
    assert [n["thing"] for n in entries[0]["names"]] == ["R8", "R1", "R2", "R7", "I1", "I3"], "padding a line with names does not hide the ones it names first"
    assert entries[0]["note"] == "names 8 things. The first 6 are read and 2 are not"
    assert len(entries[1]["names"]) == 6 and "note" not in entries[1]
    assert all(c not in entries[2]["text"] for c in "`\x1b\u202e") and len(entries[2]["text"]) == deciders.SHOWN
    assert deciders.counts(entries)["not read"] == 1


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
    (lambda d: d["things"][2].update(confirmed_on="last week"), "YYYY-MM-DD"),
    (lambda d: d["things"][1]["also"].append("i5"), "answer to the same name"),
    (lambda d: d["things"][4].update(name="DOCUMENT INTAKE"), "answer to the same name"),
    (lambda d: d["things"][2].update(confirmed_on=None), "confirmed has a day"),
    (lambda d: d["things"][0].update(owned_by=7), "neither a line of text nor empty"),
    (lambda d: d.update(things="none"), "exactly the fields"),
])
def test_a_copy_of_a_map_that_is_not_in_the_known_form_is_refused_and_nothing_is_filled_in(change, why):
    doc = copy.deepcopy(MAP)
    change(doc)
    with pytest.raises(deciders.Unreadable, match=why):
        deciders.read(doc)


def test_it_reads_no_clock_and_calls_nothing():
    import ast
    tree = ast.parse((ROOT / "pmo/deciders.py").read_text(encoding="utf-8"))
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imported == {"__future__", "re", "datetime"}, "it imports the pattern library and dates, and nothing that reads a file or a network"
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Attribute) and n.attr in ("today", "now", "utcnow")], "a day is read from the map and the pack, never from a clock"
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("open", "eval", "exec", "__import__")]
    kept = deciders.read(MAP)
    kept["billing-performance"]["also"].append("x")
    assert "x" not in MAP["things"][0]["also"], "what is read is a copy"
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
    assert ("WHO DECIDES, by the map of An invented company, written for these tests, a fictional company, as it was on 2026-12-01. "
            "The pack is of 2031-01-06, 1497 days later. That is more than 30 days, so read the map as how things stood then (2 proposed). "
            "A line is printed only where the map names who decides or the owners differ. Owners are compared for risks only. These stop nothing.") in out
    assert "WARN: the copy of the map is not the file its record names" in out, "a copy with no record beside it is read, and said to be unproven"
    assert "WHO DECIDES line 6: R8, read by way of I5 because the map does not hold it: the map proposes that Portfolio forum decides, and the note that says so is not confirmed" in out
    (tmp_path / "map/owners.json").write_text('{"schema": 9}', encoding="utf-8")
    check_packs.who_decides(Path("packs/2031-01-06.md"), FACTS)
    assert "the copy of the map could not be read, so who decides is not shown: it is not schema 1" in capsys.readouterr().out
    (tmp_path / "map/owners.json").write_text("not json", encoding="utf-8")
    check_packs.who_decides(Path("packs/2031-01-06.md"), FACTS)
    assert "could not be read" in capsys.readouterr().out


def test_a_thing_is_found_by_the_name_the_map_gives_it_and_a_team_is_not_asked_who_decides_it():
    """The fault found on the first real export: a team the map holds was printed as a thing the map does not hold."""
    entries = deciders.who_decides(_pack("Agree how Data Platform delivers the API.", "Give Billing two more engineers."), FACTS, THINGS)
    assert _states(entries) == [("Data Platform", "a team"), ("Billing", "not in the map")], "the map here holds one of the two teams"
    assert deciders.said(entries)[0] == "line 6: Data Platform: a team the map holds. A map says who decides about a piece of work, not about a team"
    assert deciders.counts(entries)["a team"] == 1
    by_name = {"forecast": [{"initiative": "I9", "name": "Lakehouse ingestion API for document intake"}]}
    found = deciders.who_decides(_pack("Decide on I9."), by_name, THINGS)[0]["names"][0]
    assert (found["decides"], found["through"]) == ("Portfolio forum", None), "the facts know it as I9, the map by its name only"


def test_confirmed_is_said_of_the_note_and_never_of_the_deciding_body():
    """In the map a confirmation is the team a note is about saying the note is right. Nothing there says the body
    that decides signed, so no line names who confirmed."""
    said = deciders.said(deciders.who_decides(_pack("Decide on I1.", "Decide on I5."), FACTS, THINGS), "2026-12-20")
    assert said == ["line 6: I1: PM Policy decides. The note that says so was confirmed on 2026-12-01",
                    "line 7: I5: the map proposes that Portfolio forum decides, and the note that says so is not confirmed"]
    early = deciders.said(deciders.who_decides(_pack("Decide on I1."), FACTS, THINGS), "2026-11-24")
    assert early == ["line 6: I1: PM Policy decides. The note that says so was confirmed on 2026-12-01, after this pack was written"]
    assert not [line for line in said + early if "confirmed it" in line or "has not confirmed" in line]


def test_only_what_a_person_can_act_on_is_printed_line_by_line_and_the_rest_is_counted():
    entries = deciders.who_decides(_pack("Agree how Data Platform delivers Document intake (R1).", "Confirm trade-offs.", "Decide on I5 and on R7."), FACTS, THINGS)
    assert deciders.counts(entries) == {"confirmed": 0, "proposed": 2, "nobody named": 1, "not in the map": 1, "a team": 1, "owner differs": 1, "not read": 1}
    kept = deciders.worth(entries)
    assert _states(kept) == [("R1", "proposed"), ("I5", "proposed")], "nobody named, a team, not in the map and a line that names nothing are counted only"
    assert all("note" not in e for e in kept) and len(deciders.said(kept)) == 2
    assert deciders.worth(deciders.who_decides(_pack("Decide on I3."), FACTS, THINGS)) == [], "a map that names nobody prints no line"


def test_a_team_and_a_piece_of_work_that_share_a_name_are_never_read_as_one_another():
    doc = copy.deepcopy(MAP)
    doc["things"].append({"id": "billing-work", "kind": "work", "name": "Billing", "also": [], "owned_by": None, "decided_by": "Portfolio forum",
                          "state": "proposed", "confirmed_on": None, "confirms": "Portfolio forum"})
    things = deciders.read(doc)
    team = deciders.who_decides(_pack("Give Billing two more engineers."), FACTS, things)[0]["names"][0]
    assert (team["kind"], team["state"], team["decides"]) == ("team", "not in the map", None), "the map holds a piece of work of that name and no team"
    facts = {"forecast": [{"initiative": "I7", "name": "Data Platform"}], "raid": [{"id": "R20", "kind": "risk", "initiative": "Data Platform", "owner": "EM Data"}]}
    work, risk = deciders.who_decides(_pack("Decide on I7 and on R20."), facts, THINGS)[0]["names"]
    assert (work["state"], risk["state"], risk["through"]) == ("not in the map", "not in the map", None), "the map holds a team of that name, which is no piece of work"
    assert deciders.said(deciders.who_decides(_pack("Decide on R7."), FACTS, THINGS)) == ["line 6: R7: the map does not hold it"], "nor is anything read by way of an initiative the map does not hold"


def test_a_name_the_facts_give_to_two_things_names_neither():
    facts = {"forecast": [{"initiative": "I1", "name": "Billing"}], "capacity": {"Billing": {}}}
    entry = deciders.who_decides(_pack("Give Billing two more engineers."), facts, THINGS)[0]
    assert (entry["names"], entry["note"]) == ([], "names Billing, which the facts give to two things, so neither is read")
    assert [n["thing"] for n in deciders.who_decides(_pack("Decide on I1 for Billing."), facts, THINGS)[0]["names"]] == ["I1"], "its identifier still names it"


@pytest.mark.parametrize("pack_day, tail", [("2026-12-02", "1 day later"), ("2026-12-31", "30 days later"), ("2026-12-01", "the same day"),
                                            ("2026-11-30", "1 day before the map was drawn, so the map does not show what was known when the pack was written"),
                                            ("2027-01-01", "31 days later. That is more than 30 days, so read the map as how things stood then")])
def test_the_day_the_map_was_drawn_is_said_beside_the_day_of_the_pack(pack_day, tail):
    line = deciders.about(MAP, {"commit": "0123456789abcdef0123456789abcdef01234567"}, pack_day)
    assert line == ("the map of An invented company, written for these tests, a fictional company, as it was on 2026-12-01, "
                    f"taken at commit 0123456. The pack is of {pack_day}, {tail}")


@pytest.mark.parametrize("change, why", [(lambda d: d.pop("as_of"), "the day it was drawn"), (lambda d: d.update(as_of="2026-13-40"), "the day it was drawn"),
                                         (lambda d: d.update(company="A\nB"), "one line"), (lambda d: d.update(company=""), "one line")])
def test_a_map_that_does_not_say_whose_it_is_or_of_what_day_is_not_described(change, why):
    doc = copy.deepcopy(MAP)
    change(doc)
    with pytest.raises(deciders.Unreadable, match=why):
        deciders.about(doc)
    assert deciders.about(MAP, None, "the-readme") == deciders.about(MAP), "a pack with no day in its name gets no count of days"
    real = dict(MAP, fictional=False, company="Somebody")
    assert deciders.about(real) == "the map of Somebody as it was on 2026-12-01"
    assert deciders.about(dict(real, fictional="true")) == "the map of Somebody as it was on 2026-12-01", "only true is true"


def test_the_reader_takes_what_the_other_repository_tests_its_export_against():
    """permeable keeps this file as the export of its small test map and fails when its export stops matching it. Here
    the reader has to take the same bytes. Change the form on one side and one of the two tests fails."""
    small = json.loads((ROOT / "tests/map_example/owners.small.json").read_text(encoding="utf-8"))
    things = deciders.read(small)
    assert things and deciders.about(small)
    assert {t["kind"] for t in things.values()} <= set(deciders.KINDS)
