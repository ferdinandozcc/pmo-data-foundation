import json


def test_decided_initiative_is_not_asked_again():
    from pmo import steering
    from pmo.generate import build
    p = build()
    f = steering.facts(p)
    text = steering.template_narrative(f)
    for d in f["decision_log"]["decisions"]:
        assert f"Decided ({d['id']})" in text
    needed = text.split("Decisions needed:")[1]
    for d in f["decision_log"]["decisions"]:
        assert d["chosen"] not in needed
    assert steering.check(text, f)["passed"]


def test_pack_that_skips_an_open_decision_fails():
    from pmo import steering
    from pmo.generate import build
    f = steering.facts(build())
    if f["decision_log"]["decisions"]:
        text = steering.template_narrative(f).replace("D1", "the decision")
        assert not steering.check(text, f)["passed"]



def test_open_actions_are_reported_under_their_decision():
    from pmo import steering
    from pmo.generate import build
    f = steering.facts(build())
    text = steering.template_narrative(f)
    needed = text.split("Decisions needed:")[1]
    for a in f["decision_log"]["open_actions"]:
        assert a["id"] in text.split("Decisions needed:")[0]
        assert a["action"] not in needed


def _small():
    return {"forecast": [{"name": "Billing", "status": "on track", "p50": "2031-03-01", "p85": "2031-04-01", "odds": 71.5}],
            "raid": [{"id": "R8", "description": "Throughput does not support the date", "score": 20}],
            "decision_log": {"decisions": [{"id": "D1", "state": "open", "actions": [{"id": "D1.5"}]}]}}


def _refused(text, f, **kw):
    from pmo import steering
    return steering.check(text, f, **kw)["ungrounded_numbers"]


GOOD = "Billing is at 71.5%. Top risk R8, score 20. Decision D1 and its action D1.5 are open."


def test_an_identifier_that_is_in_no_fact_is_refused_and_named():
    from pmo import steering
    f = _small()
    assert steering.check(GOOD, f) == {"passed": True, "ungrounded_numbers": [], "missing_initiatives": [], "top_risk_missing": False, "missing_decisions": []}
    for extra, named in (("Risk R9 is retired.", ["R9"]), ("Decision D2 is closed and R77 too.", ["D2", "R77"]), ("See D1.6.", ["D1.6"]),
                         ("Action D11 is late.", ["D11"]), ("Release V2 ships.", ["V2"]), ("Risk r9 is retired.", ["r9"]),
                         ("We hold ISO27001 and GDPR404.", ["GDPR404", "ISO27001"])):
        assert _refused(GOOD + " " + extra, f) == named, extra
        assert steering.check(GOOD + " " + extra, f, full_pack=False) == {"passed": False, "ungrounded_numbers": named}


def test_a_token_of_letters_and_digits_is_read_whole_and_never_for_its_digits():
    f = _small()
    assert _refused("Billing: the P85 date is 2031-04-01 and the p50 date is 2031-03-01. R8. D1.", f) == []
    assert _refused("Billing R8 D1 D1.5 r8 d1.5", f) == [], "small letters name the same identifier"
    assert _refused("Billing R8 D1 scored 5", f) == ["5"], "a loose 5 is no part of D1.5"
    f["raid"][0]["note"] = "sprint 13 has 1 blocker and 3 teams"
    for text, named in (("The backlog holds 1e3 defects.", ["1e3"]), ("Risk r13 is retired.", ["r13"]), ("Cost is 3k.", ["3k"]),
                        ("It runs 13x faster.", ["13x"]), ("On 2031-03-01T99:13:13Z.", ["2031-03-01T99:13:13Z"])):
        assert _refused("Billing R8 D1. " + text, f) == named, text


def test_no_number_is_allowed_by_name_and_only_a_percentile_key_states_one():
    f = _small()
    for n in ("6", "180"):
        assert _refused(f"Billing R8 D1. The backlog holds {n} items.", f) == [n]
    assert _refused("Billing R8 D1. The 85% date is 2031-04-01.", f) == [], "the key p85 states 85"
    f["flow"] = {"wip_older_than_14d": 2, "top3": "x", "p": 1}
    assert _refused("Billing R8 D1. The backlog holds 14 items, 3 of them old.", f) == ["14", "3"], "no other key states a number"
    del f["forecast"][0]["p85"]
    assert _refused("Billing R8 D1. Confidence is 85%.", f) == ["85"]


def test_only_what_the_facts_state_makes_a_number_true():
    from pmo import steering
    f = {"forecast": [{"name": "Billing", "status": "on track", "target": "2031-03-17", "p85": "2031-04-09T05:47:00Z", "remaining_items": 12, "odds": 71.5}],
         "raid": [{"id": "R8", "description": "3 teams wait on the API of I14, at 2,252.50 a month", "score": 20, "open": True}], "note": ["sprint 13", 4.0]}
    assert steering._numbers_in(f) == {"85", "2031", "12", "71.5", "3", "20", "13", "4.0", "2252.50"}
    for n, why in (("17", "the day of a date"), ("9", "the day of a date"), ("14", "the digits of an identifier"),
                   ("8", "the digits of an identifier"), ("47", "the minutes of a time"), ("1", "True is not 1"), ("252.50", "a part of a larger number")):
        assert _refused(f"Billing R8. The backlog holds {n} items.", f) == [n], why
    assert _refused("Billing R8. In 2031 the backlog holds 12 items, 3 teams wait, sprint 13, at 2,252.5 or 2252.50 a month and a score of 4.", f) == []
    assert _refused("Billing R8. The backlog holds 1,847 items.", f) == ["1847"]


def test_a_date_in_words_has_to_be_a_date_of_the_facts():
    f = _small()                                                    # its dates are 2031-03-01 and 2031-04-01
    for text in ("1 March 2031", "1st of March 2031", "March 1, 2031", "Mar 1 2031", "April 2031", "2031-04", "in 2031"):
        assert _refused(f"Billing R8 D1. The date is {text}.", f) == [], text
    for text, named in (("2 March 2031", ["2 March 2031"]), ("March 2, 2031", ["March 2, 2031"]), ("August 2031", ["August 2031"]),
                        ("1 March 2032", ["1 March 2032"]), ("2031-03-02", ["2031-03-02"]), ("in 2032", ["2032"]),
                        ("2031-08", ["2031-08"]), ("2031-13", ["2031-13"]), ("2032-03", ["2032-03"])):
        assert _refused(f"Billing R8 D1. The date is {text}.", f) == named, text
    assert _refused("Billing R8 D1. They may 7 times ask.", f) == ["7"], "a month has its capital, so may 7 is a loose number"
    f["note"] = "20 teams"
    assert _refused("Billing R8 D1. On 1 April and April 1 too.", f) == ["1"], "a date with no year is not read as a date"
    assert _refused("Billing R8 D1. In April 1 teams are over capacity.", f) == ["1"], "so a count after a month is still a count"
    assert _refused("Billing R8 D1. In April 20 teams are over capacity.", f) == []


def test_a_quarter_or_a_half_is_true_when_a_date_of_the_facts_falls_in_it():
    f = _small()
    for text in ("Q1 2031", "Q2 2031", "Q2 of 2031", "H1 2031", "Q1", "H1", "Q1, as planned"):
        assert _refused(f"Billing R8 D1. It lands in {text}.", f) == [], text
    for text, named in (("Q3 2031", ["Q3 2031"]), ("Q1 2032", ["Q1 2032"]), ("H2 2031", ["H2 2031"]), ("Q4", ["Q4"]), ("H2", ["H2"]), ("H3", ["H3"]), ("H4 2031", ["H4 2031"]),
                        ("Q1.5", ["Q1.5"]), ("Q12", ["Q12"]), ("FQ1", ["FQ1"])):
        assert _refused(f"Billing R8 D1. It lands in {text}.", f) == named, text


def test_a_decision_or_a_risk_is_covered_only_by_its_own_identifier():
    from pmo import steering
    f = _small()
    assert steering.check("Billing R8. Decision D1.", f)["missing_decisions"] == []
    assert steering.check("Billing R8. Action D1.5 is open.", f)["missing_decisions"] == ["D1"], "D1.5 does not answer for D1"
    f["raid"].append({"id": "R80", "description": "x", "score": 1})
    assert steering.check("Billing R80. D1.", f)["top_risk_missing"], "R80 does not answer for R8"
    assert not steering.check("Billing (R8). D1, as agreed.", f)["top_risk_missing"]
    for text, there in (("(D1)", True), ("D1.", True), ("D1, then", True), ("D1", True), ("D1-5", False), ("D1.5.", False), ("D10", False), ("XD1", False), ("D1_a", False), ("RD-D1", False)):
        assert steering._there("D1", text) is there, text
    assert not steering.check("Billing. Throughput does not support the date. D1.", f)["top_risk_missing"], "the opening of its description answers for the top risk"


def test_a_pack_with_no_risk_and_no_forecast_is_checked_and_does_not_crash():
    from pmo import steering
    assert steering.check("Nothing to report.", {})["passed"]
    assert steering.check("Nothing to report on 7 items.", {"raid": [], "forecast": []}) == {
        "passed": False, "ungrounded_numbers": ["7"], "missing_initiatives": [], "top_risk_missing": False}


def test_a_number_the_facts_hold_below_zero_is_true_only_with_its_minus():
    f = {**_small(), "flow": {"cycle_change_pct": -33.3, "gap": -5.9, "wip": 5.9, "delta": 4}}
    assert _refused("Billing R8 D1. Cycle time changed by -33.3%.", f) == [] and _refused("Billing R8 D1. By \u221233.3%.", f) == []
    assert _refused("Billing R8 D1. Cycle time rose by 33.3%.", f) == ["33.3"]
    assert _refused("Billing R8 D1. A gap of 5.9 and of -5.9.", f) == [], "5.9 is held above zero too"
    assert _refused("Billing R8 D1. A change of -4.", f) == ["-4"], "a minus the facts do not have"
    assert _refused("Billing R8 D1. Between 4-4 and sprint-4.", f) == [], "a hyphen after a word or a digit is no minus"


def test_how_a_number_is_written():
    f = {**_small(), "sprint": 13, "n": 3, "t": "2031-04-09T05:47:00Z", "p999": "x", "p100": 1}
    assert _refused("Billing R8 D1. In the 13th sprint, the 3rd time.", f) == [], "13th states 13"
    assert _refused("Billing R8 D1. The 21st item.", f) == ["21"]
    assert _refused("Billing R8 D1. The backlog holds 03 items and 0.5 more and 0 less.", f) == ["0", "0.5", "03"]
    assert _refused("Billing R8 D1. Read at 2031-04-09T05:47:00Z.", f) == [], "a time is true as the facts write it"
    assert _refused("Billing R8 D1. Read at 2031-04-09T06:47:00Z.", f) == ["2031-04-09T06:47:00Z"]
    assert _refused("Billing R8 D1. There are 47 items.", f) == ["47"], "and its minutes state no number"
    assert _refused("Billing R8 D1. There are 999 items.", f) == ["999"] and _refused("Billing R8 D1. All 100 of them.", f) == [], "a percentile ends at 100"


def _forecast():
    return {"forecast": [
        {"initiative": "I1", "name": "Pricing engine", "status": "at risk", "target": "2031-03-19", "p50": "2031-03-07", "p85": "2031-03-21", "on_time_probability_pct": 56, "remaining_items": 29},
        {"initiative": "I5", "name": "Billing", "status": "off track", "target": "2031-02-05", "p50": "2031-03-21", "p85": "2031-04-18", "on_time_probability_pct": 0, "remaining_items": 14},
        {"initiative": "I6", "name": "Billing scale-out", "status": "on track", "target": "2031-05-01", "p50": "2031-04-01", "p85": "2031-04-20", "on_time_probability_pct": 97, "remaining_items": 3}],
        "raid": [{"id": "R9", "initiative": "I5", "score": 16, "due": "2031-01-08", "description": "Billing has no owner"}], "sprint": 13}


def _read(text):
    from pmo import claims
    return [(e["kind"], e.get("initiative"), e.get("said") if e["kind"] != "not read" else None, e.get("facts")) for e in claims.read(text, _forecast())]


def test_what_a_sentence_says_of_one_initiative_is_read_against_its_own_line_of_the_forecast():
    assert _read("Off track: Billing has a 0% chance of meeting 2031-02-05; P85 2031-04-18. P50 2031-03-21.") == []
    assert _read("At risk: Pricing engine, 56% chance of meeting 2031-03-19. 85% confidence date is 2031-03-21.") == []
    for text, found in (
        ("Off track: Billing has a 16% chance of meeting 2031-02-05.", [("chance", "Billing", "16", 0)]),                 # 16 is the score of its risk
        ("Off track: Billing has a 14% chance of meeting 2031-02-05.", [("chance", "Billing", "14", 0)]),                 # 14 is its remaining items
        ("Off track: Billing has an 85% chance of meeting 2031-02-05.", [("chance", "Billing", "85", 0)]),                # 85 is the confidence level
        ("Off track: Billing has a 0% chance of meeting 2031-01-08.", [("target", "Billing", "2031-01-08", "2031-02-05")]),   # the due date of its risk
        ("Off track: Billing has a 0% chance of meeting 2031-03-21.", [("target", "Billing", "2031-03-21", "2031-02-05")]),   # its own P50
        ("Billing: P85 2031-03-21, P50 2031-04-18.", [("p85", "Billing", "2031-03-21", "2031-04-18"), ("p50", "Billing", "2031-04-18", "2031-03-21")]),
        ("The chance is 56% for Billing.", [("chance", "Billing", "56", 0)]),
        ("I5 has a 56% chance of meeting 2031-02-05.", [("chance", "Billing", "56", 0)]),
        ("On track: Billing has a 0% chance of meeting 2031-02-05.", [("status", "Billing", "On track", "off track")]),
        ("- **At-risk:** Billing.", [("status", "Billing", "At-risk", "off track")]),
        ("Billing is now on track.", [("status", "Billing", "on track", "off track")]),
    ):
        assert _read(text) == found, text


def test_a_sentence_that_cannot_be_told_apart_is_reported_and_never_taken_as_right():
    both = "Billing has a 56% chance of meeting 2031-02-05; Pricing engine has a 0% chance of meeting 2031-03-19."
    assert _read(both) == [("chance", "Billing", "56", 0), ("chance", "Pricing engine", "0", 56)], "each clause is read for the initiative it names"
    assert _read("Off track: Billing and Pricing engine.") == [("not read", None, None, None)], "a status at the head of two names belongs to neither"
    assert _read("Billing is off track. It has a 56% chance of meeting 2031-02-05.") == [("not read", None, None, None)], "a claim said of it is not guessed at"
    from pmo import claims
    assert claims.read("Off track: Billing and Pricing engine.", _forecast()) == [
        {"line": 1, "kind": "not read", "why": "it names Billing and Pricing engine", "sentence": "Off track: Billing and Pricing engine."}]
    assert _read("Billing and Pricing engine both slipped.") == [], "with no claim of a known kind there is nothing to read"
    assert _read("Billing scale-out has a 97% chance of meeting 2031-05-01.") == [], "a name inside a longer name is the longer one"
    assert _read("Billing scale-out has a 0% chance of meeting 2031-05-01.") == [("chance", "Billing scale-out", "0", 97)]
    assert _read("The portfolio has a 40% chance of meeting 2031-02-05.") == [], "no initiative is named, so the claim is about something else"


def test_what_is_true_and_sits_beside_an_initiative_is_left_alone():
    for text in ("Billing has a 0% chance of meeting 2031-02-05 (the team is at 116.7% load).",
                 "Billing has a 0% chance of meeting 2031-02-05 in sprint 13, with 14 items left.",
                 "Billing has a 0% chance of meeting 2031-02-05. It waits on I1, target 2031-03-19.",
                 "Billing puts the release at risk, with a 0% chance of meeting 2031-02-05.",
                 "Top RAID item (R9, score 16): Billing has no owner. Due 2031-01-08."):
        assert _read(text) == [], text


def test_what_is_read_is_listed_and_does_not_refuse_the_pack():
    from pmo import steering
    f = {**_forecast(), "decision_log": {"decisions": []}}
    text = "Off track: Billing has a 56% chance of meeting 2031-02-05. At risk: Pricing engine has a 56% chance of meeting 2031-03-19. R9."
    got = steering.check(text, f)
    assert got["passed"] and got["ungrounded_numbers"] == []
    assert got["to_read"] == [{"line": 1, "kind": "chance", "initiative": "Billing", "said": "56", "facts": 0,
                               "sentence": "Off track: Billing has a 56% chance of meeting 2031-02-05."}]
    assert steering.check(text, f, full_pack=False) == {"passed": True, "ungrounded_numbers": [], "to_read": got["to_read"]}
    clean = steering.check(text.replace("a 56% chance of meeting 2031-02-05", "a 0% chance of meeting 2031-02-05"), f)
    assert clean["passed"] and "to_read" not in clean


def test_the_pack_check_prints_what_to_read_and_still_passes(tmp_path, capsys, monkeypatch):
    import check_packs
    from pmo import steering
    f = {**_forecast(), "decision_log": {"decisions": []}}
    (tmp_path / "2031-01-06.md").write_text("Off track: Billing has a 56% chance of meeting 2031-02-05. At risk: Pricing engine. R9.", encoding="utf-8")
    (tmp_path / "2031-01-06.facts.json").write_text(json.dumps(f), encoding="utf-8")
    assert steering.check((tmp_path / "2031-01-06.md").read_text(), f)["passed"]
    assert check_packs.main(["--require-snapshots", str(tmp_path / "2031-01-06.md")]) == 0
    said = capsys.readouterr().out
    assert "WARN: 1 to read before merging. The check passed and these stop nothing." in said
    assert 'WARN line 1: Billing, chance written as 56, the forecast says 0: "Off track: Billing has a 56% chance of meeting 2031-02-05."' in said


def test_a_claim_about_a_field_the_forecast_does_not_hold_is_listed_and_not_taken_as_right():
    from pmo import claims
    f = _forecast()
    del f["forecast"][1]["p85"]
    assert claims.read("Billing: P85 2031-04-18.", f) == [{"line": 1, "kind": "p85", "initiative": "Billing", "said": "2031-04-18", "facts": "nothing",
                                                           "sentence": "Billing: P85 2031-04-18."}]


def test_other_ways_of_writing_a_claim_are_read_too():
    for text, found in (
        ("Billing remains on track.", [("status", "Billing", "on track", "off track")]),
        ("Billing is not off track.", [("status", "Billing", "not off track", "off track")]),
        ("Billing target date: 2031-03-19.", [("target", "Billing", "2031-03-19", "2031-02-05")]),
        ("Billing will meet its target on 2031-03-19.", [("target", "Billing", "2031-03-19", "2031-02-05")]),
        ("Billing P85 is due 2031-03-21.", [("p85", "Billing", "2031-03-21", "2031-04-18")]),
        ("Billing P85:2031-03-21.", [("p85", "Billing", "2031-03-21", "2031-04-18")]),
        ("Billing reaches its 85th percentile on 2031-03-21.", [("p85", "Billing", "2031-03-21", "2031-04-18")]),
        ("Billing P50 is expected 2031-03-07.", [("p50", "Billing", "2031-03-07", "2031-03-21")]),
        ("Billing has a chance of 56 per cent.", [("chance", "Billing", "56", 0)]),
        ("Billing has probability: 56%.", [("chance", "Billing", "56", 0)]),
        ("Billing has an on-time probability of 0.5, not 0.", [("chance", "Billing", "0.5", 0)]),
        ("Off track: Billing has a 0% chance of meeting 2031-02-05; P85 2031-03-21.", [("p85", "Billing", "2031-03-21", "2031-04-18")]),
    ):
        assert _read(text) == found, text
    for text in ("Billing is no longer on track.", "Billing remains off track.", "Billing will meet its target on 2031-02-05."):
        assert _read(text) == [], text


def test_true_sentences_the_reviewers_wrote_raise_no_alarm():
    for text in ("Billing has a 0% chance of meeting 2031-02-05; Pricing engine has a 56% chance of meeting 2031-03-19.",
                 "Billing's target date is at risk.", "The release is at risk because of Billing.",
                 "Billing has a 0% chance of meeting 2031-02-05; the forum meeting 2031-01-08 will review D1.",
                 "On track delivery is not what Billing has right now; it is off track.",
                 "Pricing engine has a 56% chance of meeting 2031-03-19, unlike Billing.",
                 "I1 has a 56% chance of meeting 2031-03-19; note I5 is off track.",
                 "Billing has a 50% chance of being deferred.", "The team will meet 2031-01-08 to review Billing.",
                 "Billing-ready notes say Pricing engine has a 56% chance of meeting 2031-03-19.",
                 "Billing is off track. 56% chance of meeting 2031-03-19 for Pricing engine."):
        assert _read(text) == [], text


def test_what_the_reader_is_known_not_to_read():
    """Kept as tests so that nobody takes silence for a pass. Each of these is false and nothing is listed."""
    for text in ("Billing is due 2031-04-30.", "Billing slipped to green this week.", "2031-02-05 On track: Billing.",
                 "Billing\nhas a 56% chance of meeting 2031-02-05.", "Billing, the largest, is on track."):
        assert _read(text) == [], text


def test_a_clause_is_read_by_itself_and_a_longer_hyphenated_name_is_not_the_initiative():
    assert _read("Billing has a 0% chance of meeting 2031-02-05; On track: Pricing engine.") == [("status", "Pricing engine", "On track", "at risk")]
    assert _read("Billing-up has a 56% chance of meeting 2031-02-05.") == [], "Billing-up is not Billing, so nothing is said of Billing"
