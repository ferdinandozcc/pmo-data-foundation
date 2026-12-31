"""The tab on the grounding check shows the kept verdicts as they are, and claims nothing the files do not hold."""
import copy
import json
import re
from pathlib import Path

import pytest

import render
import replay
from pmo import dashboard_ext as dx

ROOT = Path(__file__).resolve().parent.parent
READY = re.compile(r"production.ready|in production|production use|ready for production|ready to use|battle.tested|enterprise.grade"
                   r"|client.ready|turnkey", re.I)
LINKS = ["packs/replay.json", "replay.py", "docs/adr/0005-human-approval-is-a-merge.md", "tests/test_render.py", "operate/client.py",
         "tools/guard.py", "clients/example.toml", "docs/production/ONBOARDING.md", "operate/ledger.py", "operate/heartbeat.py",
         "docs/production/RUNBOOK.md", "docs/production/README.md"]


def _kept():
    return json.loads((ROOT / "packs/replay.json").read_text(encoding="utf-8"))


def _text(fragment):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment))


def _tile(label, value):
    return f"<div class='lab'>{label}</div><div class='val'>{value}</div>"


def _made_up():
    return {"kinds": {"one": "absent", "two": "misplaced", "three": "words", "four": "absent"},
            "packs": {"2031-01-06.md": {"as_saved": "passed", "true_lines": {"t": "passed"},
                                        "faults": {"one": "refused", "two": "flagged", "three": "could not be made", "four": "passed"}},
                      "2031-01-13.md": {"as_saved": "refused", "true_lines": {"t": "flagged"},
                                        "faults": {"one": "refused", "two": "passed", "three": "passed", "four": "refused"}}}}


def test_the_counts_on_the_tab_are_the_kept_verdicts_counted_another_way():
    kept = _kept()
    got = [v for p in kept["packs"].values() for v in p["faults"].values()]
    assert set(got) <= set(dx.VERDICTS) and {p["as_saved"] for p in kept["packs"].values()} <= {"passed", "refused"}
    ok = [p["as_saved"] for p in kept["packs"].values()].count("passed")
    tab = dx.proof_tab({"replay": kept})
    for label, value in (("Saved packs accepted as written", f"{ok} of {len(kept['packs'])}"), ("Flagged for a person", got.count("flagged")),
                         ("Refused by the check", got.count("refused")), ("Passed with nothing said", got.count("passed"))):
        assert _tile(label, value) in tab, label
    made = len(got) - got.count("could not be made")
    assert made == got.count("refused") + got.count("flagged") + got.count("passed") and f"Code made {made} faulty copies" in tab
    assert replay.counts(kept) == (ok, made, got.count("flagged"), got.count("passed"))        # the README table counts the same
    true = [v for p in kept["packs"].values() for v in p["true_lines"].values() if v != "could not be made"]
    assert replay.true_counts(kept) == (len(true), len(true) - true.count("passed"))
    assert f"so {len(true)} true sentences were also added" in tab and f"{len(true) - true.count('passed')} of them were refused or flagged." in _text(tab)
    for name in replay.FAULTS:
        each = [p["faults"][name] for p in kept["packs"].values()]
        row = f"<tr><td>{name.replace(chr(39), '&#x27;')}</td><td>{len(each) - each.count('could not be made')}</td><td>{each.count('refused')}</td><td>{each.count('flagged')}</td><td>{each.count('passed')}</td></tr>"
        assert tab.count(row) == 1, name
    assert f"the newest {max(kept['packs'])[:10]}" in tab and f"on the {len(kept['packs'])} saved packs" in tab


def test_the_kept_file_names_the_kind_of_every_fault_and_every_fault_is_made_somewhere():
    kept = _kept()
    assert kept["kinds"] == replay.KINDS and set(replay.KINDS) == set(replay.FAULTS)
    assert set(replay.KINDS.values()) == {key for key, _, _ in dx.GROUPS}
    assert all(row[1] > 0 for row in dx.replay_counts(kept)), "a fault no pack could take is measuring nothing"
    assert all(set(p["true_lines"]) == set(replay.TRUE) for p in kept["packs"].values())
    assert all(v in ("passed", "could not be made") for p in kept["packs"].values() for v in p["true_lines"].values()), "a true line that is refused or flagged is a wrong alarm"
    assert all(any(p["true_lines"][name] == "passed" for p in kept["packs"].values()) for name in replay.TRUE), "a true line no pack could take is measuring nothing"
    assert all(p["as_saved"] == "passed" for p in kept["packs"].values()), "no saved pack is refused, and none has anything flagged"


def test_faults_are_shown_under_their_kind_and_a_pass_is_never_counted_as_refused():
    kept = _made_up()
    assert dx.replay_counts(kept) == [("one", 2, 2, 0, 0), ("two", 2, 0, 1, 1), ("three", 1, 0, 0, 1), ("four", 2, 1, 0, 1)]
    assert [(key, [r[0] for r in rows]) for key, _, _, rows in dx.replay_groups(kept)] == [("absent", ["one", "four"]), ("misplaced", ["two"]), ("words", ["three"])]
    tab = dx.proof_tab({"replay": kept})
    assert tab.index("A figure that is in no fact") < tab.index("<td>one</td>") < tab.index("<td>four</td>") < tab.index("A real figure said of the wrong thing") \
        < tab.index("<td>two</td>") < tab.index("A change in words") < tab.index("<td>three</td>")
    assert "</div></th><th>4</th><th>3</th><th>0</th><th>1</th></tr><tr><td>one</td>" in tab                    # the kind's own total
    assert "<tr><td>two</td><td>2</td><td>0</td><td>1</td><td>1</td></tr>" in tab, "a flag is not a refusal and not a pass with nothing said"
    assert _tile("Saved packs accepted as written", "1 of 2") in tab and _tile("Refused by the check", 3) in tab
    assert _tile("Flagged for a person", 1) in tab and _tile("Passed with nothing said", 3) in tab and "Code made 7 faulty copies" in tab
    assert "so 2 true sentences were also added" in tab and "1 of them was refused or flagged." in _text(tab)
    assert "In its own job it refused 3 of 4. 1 of its 2 kinds of fault got through there." in _text(tab)
    assert "the newest 2031-01-13" in tab


@pytest.mark.parametrize("spoil, said", [
    (lambda k: k["packs"]["2031-01-06.md"]["faults"].update(one="caught"), "a verdict reads caught"),
    (lambda k: k["packs"]["2031-01-06.md"].update(as_saved="ok"), "as saved is 'ok'"),
    (lambda k: k["packs"]["2031-01-13.md"]["faults"].update(five="passed"), "not the ones the file names a kind for"),
    (lambda k: k["packs"]["2031-01-13.md"]["faults"].pop("two"), "not the ones the file names a kind for"),
    (lambda k: k["kinds"].update(two="other"), "a kind the page does not know"),
    (lambda k: k.pop("kinds"), "not the ones the file names a kind for"),
])
def test_a_kept_file_the_tab_cannot_read_is_an_error_and_never_a_number(spoil, said):
    kept = _made_up()
    spoil(kept)
    with pytest.raises(ValueError, match=said):
        dx.proof_tab({"replay": kept})


def test_without_the_kept_verdicts_there_is_no_tab_of_zeros():
    for ext in ({}, {"replay": None}, {"replay": {"kinds": {}, "packs": {}}}):
        with pytest.raises(ValueError, match="needs the kept verdicts"):
            dx.proof_tab(ext)


def test_render_refuses_a_kept_file_with_a_verdict_it_does_not_know(tmp_path, capsys):
    import shutil
    for name in render.read_from(ROOT):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    shutil.copy(ROOT / render.PAGE, tmp_path / render.PAGE)
    kept = copy.deepcopy(_kept())
    next(iter(kept["packs"].values()))["faults"]["An invented percentage"] = "caught"
    (tmp_path / "packs/replay.json").write_text(json.dumps(kept), encoding="utf-8")
    assert render.main(["--check"], tmp_path) == 1 and "packs/replay.json cannot be shown" in capsys.readouterr().err


def test_the_committed_page_holds_the_tab_the_code_builds_and_links_exactly_the_files_it_names():
    page = (ROOT / render.PAGE).read_text(encoding="utf-8")
    tab = dx.proof_tab({"replay": _kept()})
    assert f'<section id="proof">{tab}</section>' in page and '<a data-t="proof">Grounding check, tested</a>' in page
    assert re.findall(re.escape(dx.REPO) + r"([^']+)'", tab) == LINKS and all((ROOT / name).is_file() for name in LINKS)
    assert "<thead>" in tab and tab.count('<th scope="col">') == 5 and "<caption" in tab


def test_a_link_to_the_tab_opens_it():
    page = (ROOT / render.PAGE).read_text(encoding="utf-8")
    tabs = re.findall(r'<a data-t="([a-z]+)">', page)
    opened = re.search(r"go\(\[([^\]]+)\]\.indexOf\(location\.hash", page)
    assert opened and [t.strip("'") for t in opened.group(1).split(",")] == tabs and "proof" in tabs


def test_what_the_tab_says_of_a_real_team_is_what_the_files_say():
    text = _text(dx.proof_tab({"replay": _kept()}))
    readme = (ROOT / "docs/production/README.md").read_text(encoding="utf-8")
    assert "A paused run writes none." in text and "no line is added to the ledger" in readme
    assert "In week 1 warnings and packs go to the PMO only." in text and "go to the PMO only, not to the teams" in readme
    assert "From week 2 the approver merges or rejects each pack and warnings go to the initiative owners." in text and "Warnings go to the initiative owners" in readme
    assert "nothing is sent" not in text and "Every scheduled run" not in text and "reads every pack" not in text
    assert "the alarm can be drilled on any day" in text and "--drill" in (ROOT / "operate/heartbeat.py").read_text(encoding="utf-8")
    onboarding = (ROOT / "docs/production/ONBOARDING.md").read_text(encoding="utf-8")
    assert all(word in onboarding for word in ("data processing agreement", "model provider's terms", "service account", "private repository per client"))
    client = (ROOT / "operate/client.py").read_text(encoding="utf-8")
    assert "per-person fields are not allowed" in client and "secrets go in repository secrets" in client


def test_the_tab_says_what_it_does_not_measure_and_claims_no_readiness():
    text = _text(dx.proof_tab({"replay": _kept()}))
    assert "A live run here means the scheduled jobs" in text and "the company and its data are invented." in text
    assert "It does not refuse a real figure said of the wrong thing." in text and "That list is a flag, and it stops nothing." in text and "this replay does not measure how often a reviewer catches it" in text
    assert "They are not a sample of real mistakes" in text and "It is a seatbelt" in text
    assert not READY.search(text)
    whole = _text((ROOT / render.PAGE).read_text(encoding="utf-8")).replace("Found in production flag", "")     # a field of a defect, not a claim
    assert not READY.search(whole)
    assert not re.search(r" [—–] | - ", text), "no dash as punctuation"


def test_the_page_is_given_the_kept_verdicts_and_they_are_not_copied_into_data():
    assert "packs/replay.json" in render.INPUTS
    assert render.inputs(ROOT)[2]["replay"] == _kept()
    assert "replay" not in json.loads((ROOT / "data/operating.json").read_text(encoding="utf-8"))
    assert re.search(r'k not in \([^)]*"replay"[^)]*\)', (ROOT / "build.py").read_text(encoding="utf-8")), "the build would copy the verdicts into data/"
