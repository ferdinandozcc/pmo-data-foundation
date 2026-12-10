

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
        text = steering.template_narrative(f).replace("Decided (D1)", "Decided")
        assert not steering.check(text, f)["passed"]
