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
    assert ("line 6: R8, read by way of I5 because the map does not hold it: Portfolio forum decides, proposed and not confirmed. "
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
    assert lines[0] == ("line 6: R1: Portfolio forum decides, proposed and not confirmed. The facts name EM AI as its owner, which is another role. "
                        "Owner differs: the facts say EM AI and the map says EM Data, and neither is taken")
    assert lines[1] == "line 7: I3: the map names nobody who decides. Portfolio forum could say"
    assert lines[2] == "line 8: R2, read by way of I1 because the map does not hold it: PM Policy decides, confirmed"
    assert lines[3] == "line 9: R7: the map does not hold it"
    assert deciders.counts(entries) == {"confirmed": 1, "proposed": 2, "nobody named": 1, "not in the map": 1, "owner differs": 1, "not read": 0}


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


def test_it_reads_no_clock_calls_nothing_and_no_copy_of_a_map_is_in_the_repository_yet():
    import ast
    tree = ast.parse((ROOT / "pmo/deciders.py").read_text(encoding="utf-8"))
    imported = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert imported == {"__future__", "re"}, "it imports the pattern library and nothing that reads a clock, a file or a network"
    assert not [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("open", "eval", "exec", "__import__")]
    kept = deciders.read(MAP)
    kept["billing-performance"]["also"].append("x")
    assert "x" not in MAP["things"][0]["also"], "what is read is a copy"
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
    assert "WHO DECIDES, by the map (2 proposed). Owners are compared for risks only. These stop nothing." in out
    assert "WHO DECIDES line 6: R8, read by way of I5 because the map does not hold it: Portfolio forum decides, proposed and not confirmed" in out
    (tmp_path / "map/owners.json").write_text('{"schema": 9}', encoding="utf-8")
    check_packs.who_decides(Path("packs/2031-01-06.md"), FACTS)
    assert "the copy of the map could not be read, so who decides is not shown: it is not schema 1" in capsys.readouterr().out
    (tmp_path / "map/owners.json").write_text("not json", encoding="utf-8")
    check_packs.who_decides(Path("packs/2031-01-06.md"), FACTS)
    assert "could not be read" in capsys.readouterr().out
