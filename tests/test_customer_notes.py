import json
from pathlib import Path

from pmo.customer_notes import THIN, drafts, grounded, render
from pmo.decisions import load
from pmo.generate import build
from pmo.metrics import raid

ROOT = Path(__file__).resolve().parent.parent
MEMO = json.loads((ROOT / "docs/decisions/2026-12-10-I5.facts.json").read_text())
D1 = load(ROOT / "docs/decisions/log.json")[0]


def test_a_note_for_each_insurer_whose_go_live_moved_in_the_baseline():
    notes = drafts(MEMO, D1)
    assert sorted(n["facts"]["insurer"] for n in notes) == ["Nordhavn Mutual", "Vistula Life"]
    assert all(grounded(n)["passed"] for n in notes)


def test_notes_share_no_internal_odds_or_work_names():
    for n in drafts(MEMO, D1):
        body = n["text"].split("---")[0]
        assert "%" not in body and "Release automation" not in body and "P85" not in body


def test_thin_margin_is_said_to_the_insurer_and_flagged_to_the_account_owner():
    vistula = next(n for n in drafts(MEMO, D1) if n["facts"]["insurer"] == "Vistula Life")
    assert vistula["facts"]["margin_days"] < THIN
    assert "margin is small" in vistula["text"] and "thin" in vistula["text"]


def test_a_go_live_that_still_moves_gives_the_new_date():
    f = {**drafts(MEMO, D1)[0]["facts"], "weeks_late": 4, "earliest_go_live": "2027-06-04", "margin_days": None}
    text = render(f)
    assert "moves to 2027-06-04" in text and "holds" not in text.split("---")[0]


def test_committed_notes_match_what_the_code_drafts():
    for n in drafts(MEMO, D1):
        assert (ROOT / f"docs/customers/{D1['date']}-{n['slug']}.md").read_text() == n["text"]


def test_thin_margin_is_in_the_raid_log():
    assert any(r["id"] == "R10" and r["owner"] == "Account owner, Vistula Life" for r in raid(build()))
