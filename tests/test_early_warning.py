"""Early warning: thresholds, the evidence in the issue, and one issue per initiative updated in place."""
from early_warning import run
from pmo.early_warning import (
    alert_body,
    alert_title,
    evaluate,
    initiative_of,
    parse_odds,
    watch_body,
)
from pmo.generate import build


def row(iid, pct, **kw):
    return {"initiative": iid, "name": f"Initiative {iid}", "remaining_items": 10, "target": "2027-03-01",
            "p50": "2027-03-10", "p85": "2027-03-24", "on_time_probability_pct": pct, **kw}


def test_below_floor_raises_an_alert():
    a = evaluate([row("I1", 40), row("I2", 90)], {}, {"I1": "PM One"})
    assert [x.initiative for x in a] == ["I1"]
    assert a[0].owner == "PM One" and "below the 50% floor" in a[0].reasons[0]


def test_a_drop_of_more_than_ten_points_raises_an_alert_even_above_the_floor():
    a = evaluate([row("I1", 75)], {"I1": 90}, {})
    assert len(a) == 1 and "fell 15 points" in a[0].reasons[0]


def test_a_drop_of_exactly_ten_points_does_not():
    assert evaluate([row("I1", 80)], {"I1": 90}, {}) == []


def test_alerts_are_sorted_worst_first():
    a = evaluate([row("I1", 40), row("I2", 0)], {}, {})
    assert [x.initiative for x in a] == ["I2", "I1"]


def test_issue_body_has_the_evidence_and_the_marker():
    a = evaluate([row("I3", 11, waits_for="I4")], {"I3": 30}, {"I3": "PM AI"}, {"I3": ["R1 (dependency): waits on I4"]})[0]
    body = alert_body(a, "2026-12-10", {"I4": "Data platform"})
    assert "For PM AI" in body and "**11%** (last check: 30%)" in body
    assert "Waiting on an open dependency: Data platform" in body and "R1 (dependency)" in body
    assert initiative_of(body) == "I3"
    assert alert_title(a) == "Early warning: Initiative I3 has a 11% chance of 2027-03-01"


def test_watch_body_round_trips_the_odds():
    body = watch_body([row("I1", 56), row("I5", 0)], {"I1": 60}, "2026-12-10")
    assert parse_odds(body) == {"I1": 56, "I5": 0}
    assert "| Initiative I1 | 2027-03-01 | 56% | -4 |" in body
    assert parse_odds(None) == {} and initiative_of("no marker") is None


class FakeIssues:
    def __init__(self):
        self.items, self.comments, self.n = {}, [], 0

    def _open(self, label):
        return [i for i in self.items.values() if label in i["labels"]]

    def watch(self):
        found = self._open("forecast-watch")
        return found[0] if found else None

    def alerts(self):
        return {initiative_of(i["body"]): i for i in self._open("early-warning")}

    def create(self, title, body, label):
        self.n += 1
        self.items[self.n] = {"number": self.n, "title": title, "body": body, "labels": [label]}
        return self.items[self.n]

    def update(self, number, title, body):
        self.items[number].update(title=title, body=body)

    def comment(self, number, body):
        self.comments.append((number, body))


def test_first_run_opens_one_issue_per_alert_and_the_watch():
    gh, p = FakeIssues(), build()
    log = run(gh, p, "2026-12-10")
    assert "I5" in log["opened"]                       # Billing performance and scale is at 0% in the recorded data
    assert len(gh._open("early-warning")) == len(log["alerts"])
    assert gh.watch() is not None and parse_odds(gh.watch()["body"])["I5"] == 0


def test_second_run_updates_in_place_and_does_not_duplicate():
    gh, p = FakeIssues(), build()
    run(gh, p, "2026-12-10")
    before = len(gh.items)
    log = run(gh, p, "2026-12-11")
    assert len(gh.items) == before and log["opened"] == [] and set(log["updated"]) == set(log["alerts"])
    assert gh.comments == []                           # odds unchanged, so no noise


def test_a_recovered_initiative_gets_a_comment_not_a_close():
    gh, p = FakeIssues(), build()
    gh.create("old", "x\n<!-- initiative: I6 -->", "early-warning")   # I6 is on track in the recorded data
    log = run(gh, p, "2026-12-10")
    assert "I6" in log["recovered"] and any("Back above the floor" in c for _, c in gh.comments)


def test_dry_run_touches_nothing(capsys):
    log = run(None, build(), "2026-12-10", dry_run=True)
    assert "[dry run] open: Early warning: Billing performance and scale" in capsys.readouterr().out
    assert log["opened"] == []
