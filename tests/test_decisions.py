import copy
from datetime import date
from pathlib import Path

from pmo.decisions import load, status, validate

ROOT = Path(__file__).resolve().parent.parent
LOG = load(ROOT / "docs/decisions/log.json")


def test_billing_decision_is_the_first_entry_and_the_log_is_valid():
    assert LOG[0]["id"] == "D1" and LOG[0]["initiative"] == "I5"
    assert validate(LOG, ROOT) == []


def test_every_action_has_an_owner_role_and_a_due_date():
    for a in LOG[0]["actions"]:
        assert a["owner"] and a["due"]


def test_choice_must_be_one_of_the_memo_options():
    bad = copy.deepcopy(LOG)
    bad[0]["chosen"] = "Hire three contractors"
    assert any("not one of the options" in e for e in validate(bad, ROOT))


def test_reasons_cannot_quote_a_number_the_memo_does_not_have():
    bad = copy.deepcopy(LOG)
    bad[0]["why"] = "It gives a 91% chance of the date."
    assert any("numbers not in the memo" in e for e in validate(bad, ROOT))


def test_overdue_actions_are_flagged_and_listed_first():
    pending = copy.deepcopy(LOG)  # the live log changes as actions close; test on a copy with none done
    for a in pending[0]["actions"]:
        a["done"] = None
    st = status(pending, date(2026, 12, 16))
    assert st["overdue"] == 4 and st["actions"][0]["state"] == "overdue"
    assert st["decisions"][0]["state"] == "actions overdue"
    done = copy.deepcopy(LOG)
    for a in done[0]["actions"]:
        a["done"] = "2026-12-12"
    assert status(done, date(2026, 12, 16))["decisions"][0]["state"] == "done"


def test_review_date_reopens_the_decision():
    assert status(LOG, date(2027, 1, 8))["decisions"][0]["state"] == "review due"
