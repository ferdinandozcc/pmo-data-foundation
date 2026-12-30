"""The tab on what the check catches shows the kept verdicts as they are, and claims nothing the files do not hold."""
import json
import re
from pathlib import Path

import render
from pmo import dashboard_ext as dx

ROOT = Path(__file__).resolve().parent.parent
READY = re.compile(r"production.ready|in production|ready for production|battle.tested|enterprise.grade|client.ready|turnkey", re.I)


def _kept():
    return json.loads((ROOT / "packs/replay.json").read_text(encoding="utf-8"))


def _text(fragment):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", fragment))


def test_the_counts_on_the_tab_are_the_kept_verdicts():
    kept = _kept()
    got = [v for p in kept["packs"].values() for v in p["faults"].values()]
    tab = dx.proof_tab({"replay": kept})
    for label, value in (("Saved packs that pass as written", f"{len(kept['packs'])} of {len(kept['packs'])}"),
                         ("Wrong copies made", str(got.count("refused") + got.count("passed"))),
                         ("Caught by the check", str(got.count("refused"))), ("Not caught", str(got.count("passed")))):
        assert f"<div class='lab'>{label}</div><div class='val'>{value}</div>" in tab, label
    rows = dx.replay_counts(kept)
    assert [r[0] for r in rows] == list(next(iter(kept["packs"].values()))["faults"]) and all(n == c + m for _, n, c, m in rows)
    for name, n, c, m in rows:
        assert f"<tr><td>{name.replace(chr(39), '&#x27;')}</td><td>{n}</td><td>{c}</td><td>{m}</td></tr>" in tab, name


def test_what_the_check_misses_most_comes_first_and_a_miss_is_never_counted_as_caught():
    kept = {"packs": {"a.md": {"as_saved": "passed", "faults": {"one": "refused", "two": "passed", "three": "could not be made"}},
                      "b.md": {"as_saved": "refused", "faults": {"one": "refused", "two": "passed", "three": "passed"}}}}
    tab = dx.proof_tab({"replay": kept})
    assert dx.replay_counts(kept) == [("one", 2, 2, 0), ("two", 2, 0, 2), ("three", 1, 0, 1)]
    assert tab.index("<td>two</td>") < tab.index("<td>three</td>") < tab.index("<td>one</td>")
    assert "<div class='val'>1 of 2</div>" in tab and "<div class='lab'>Caught by the check</div><div class='val'>2</div>" in tab
    assert "<div class='lab'>Not caught</div><div class='val'>3</div>" in tab and "<div class='lab'>Wrong copies made</div><div class='val'>5</div>" in tab


def test_the_committed_page_holds_the_tab_the_code_builds_and_every_file_it_links_exists():
    page = (ROOT / render.PAGE).read_text(encoding="utf-8")
    tab = dx.proof_tab({"replay": _kept()})
    assert f'<section id="proof">{tab}</section>' in page and '<a data-t="proof">' in page
    links = re.findall(re.escape(dx.REPO) + r"([^']+)'", tab)
    assert len(links) >= 6 and all((ROOT / name).is_file() for name in links), links


def test_the_tab_says_what_live_means_and_claims_no_readiness():
    text = _text(dx.proof_tab({"replay": _kept()}))
    assert "Live on this page means a scheduled job" in text and "The company and its data are invented." in text
    assert "It does not know what the figure is said of." in text and "may be missed more often than this" in text
    assert "It starts in shadow mode, where nothing is sent." in text
    assert not READY.search(text)
    whole = _text((ROOT / render.PAGE).read_text(encoding="utf-8")).replace("Found in production flag", "")     # a field of a defect, not a claim
    assert not READY.search(whole)


def test_the_page_needs_the_kept_verdicts_and_the_build_passes_them_on(tmp_path):
    assert "packs/replay.json" in render.INPUTS
    build = (ROOT / "build.py").read_text(encoding="utf-8")
    assert 'ext["replay"] = json.load(open("packs/replay.json"))' in build and '"replay")}' in build       # shown, and not copied into data/
