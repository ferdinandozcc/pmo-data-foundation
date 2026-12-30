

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


def test_an_identifier_that_is_in_no_fact_is_refused_and_named():
    from pmo import steering
    f, good = _small(), "Billing is at 71.5%. Top risk R8, score 20. Decision D1 and its action D1.5 are open."
    assert steering.check(good, f) == {"passed": True, "ungrounded_numbers": [], "missing_initiatives": [], "top_risk_missing": False, "missing_decisions": []}
    for extra, named in (("Risk R9 is retired.", ["R9"]), ("Decision D2 is closed and R77 too.", ["D2", "R77"]), ("See D1.6.", ["D1.6"]),
                         ("Action D11 is late.", ["D11"]), ("Release V2 ships in Q3.", ["Q3", "V2"])):
        got = steering.check(good + " " + extra, f)
        assert not got["passed"] and got["ungrounded_numbers"] == named, extra
        assert steering.check(good + " " + extra, f, full_pack=False) == {"passed": False, "ungrounded_numbers": named}


def test_an_identifier_is_read_whole_and_a_key_of_the_facts_answers_for_it():
    from pmo import steering
    f = _small()
    assert steering.check("Billing: the P85 date is 2031-04-01 and the P50 date is 2031-03-01. R8. D1.", f)["passed"]
    assert steering.check("Billing R8 D1 D1.5", f)["passed"], "D1.5 is one identifier, not D1 and a loose 5"
    assert steering.check("Billing R8 D1 scored 5", f)["ungrounded_numbers"] == ["5"], "and a loose 5 is still a number in no fact"
    assert steering.check("Billing R8 D1 r9", f)["ungrounded_numbers"] == ["9"], "small letters are not an identifier, so the number is read"


def test_no_number_is_allowed_by_name():
    from pmo import steering
    f = _small()
    for n in ("6", "180"):
        assert steering.check(f"Billing R8 D1. The backlog holds {n} items.", f)["ungrounded_numbers"] == [n]
    assert steering.check("Billing R8 D1. The 85% date is 2031-04-01.", f)["passed"], "the key p85 states 85"
    del f["forecast"][0]["p85"]
    assert steering.check("Billing R8 D1. Confidence is 85%.", f)["ungrounded_numbers"] == ["85"]


def test_only_what_the_facts_state_makes_a_number_true():
    from pmo import steering
    f = {"forecast": [{"name": "Billing", "status": "on track", "target": "2031-03-17", "p85": "2031-04-09T05:47:00Z", "remaining_items": 12, "odds": 71.5}],
         "raid": [{"id": "R8", "description": "3 teams wait on the API of I14", "score": 20, "open": True}], "note": ["sprint 13", 4.0]}
    assert steering._numbers_in(f) == {"85", "2031", "12", "71.5", "3", "20", "13", "4.0"}
    for n, why in (("17", "the day of a date"), ("03", "the month of a date"), ("9", "the day of a date"), ("14", "the digits of an identifier"),
                   ("8", "the digits of an identifier"), ("47", "the minutes of a time"), ("1", "True is not 1")):
        assert steering.check(f"Billing R8. The backlog holds {n} items.", f)["ungrounded_numbers"] == [n], why
    assert steering.check("Billing R8. In 2031 the backlog holds 12 items, 3 teams wait, sprint 13.", f)["passed"]
