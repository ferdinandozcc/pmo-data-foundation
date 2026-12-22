from datetime import UTC, date, datetime

import pytest

from operate import client as cl
from operate import heartbeat, ledger


def example():
    return cl.load("example")


def test_the_example_client_file_is_valid():
    c = example()
    assert c.day_starts == "09:00" and "early-warning" in c.jobs and c.stop["grounding_failures_published"] == 1


# answers: touch
@pytest.mark.parametrize("field", ["assignee_view", "per_person_hours"])
def test_a_per_person_field_is_refused(field):
    raw = {"name": "x", "timezone": "Europe/Madrid", "day_starts": "09:00", "approver_role": "Head", "jira_projects": ["A"],
           "jobs": {"early-warning": {"schedule_utc": "05:47"}}, "success": {field: 1}, "stop": {}}
    with pytest.raises(cl.ClientConfigError, match="per-person"):
        cl.parse(raw)


# answers: touch
def test_a_secret_in_the_client_file_is_refused():
    raw = {"name": "x", "timezone": "Europe/Madrid", "day_starts": "09:00", "approver_role": "Head", "jira_projects": ["A"],
           "jobs": {"early-warning": {"schedule_utc": "05:47"}}, "success": {}, "stop": {}, "jira_api_token": "x"}
    with pytest.raises(cl.ClientConfigError, match="secrets"):
        cl.parse(raw)


def test_a_late_scheduled_run_records_its_delay():
    row = ledger.entry("early-warning", "success", "2026-12-16T16:20:00Z", "schedule", "05:47", finished="2026-12-16T16:20:40Z")
    assert row["delay_minutes"] == 633 and row["seconds"] == 40


def test_a_run_after_midnight_belongs_to_the_day_before():
    row = ledger.entry("early-warning", "success", "2026-12-16T01:37:00Z", "schedule", "05:47", finished="2026-12-16T01:37:20Z")
    assert row["scheduled_for"].startswith("2026-12-15") and row["delay_minutes"] == 1190


def test_summary_counts_completion_timeliness_and_missed_days():
    rows = [ledger.entry("early-warning", "success", f"2027-01-{d:02d}T05:50:00Z", "schedule", "05:47", finished=f"2027-01-{d:02d}T05:51:00Z")
            for d in (11, 12, 13)]
    rows.append(ledger.entry("early-warning", "success", "2027-01-14T15:00:00Z", "schedule", "05:47", finished="2027-01-14T15:01:00Z"))
    s = ledger.summary(rows, "early-warning", example(), date(2027, 1, 11), date(2027, 1, 15))
    assert (s["weekdays"], s["completed"], s["on_time"]) == (5, 4, 3)
    assert s["missed_days"] == ["2027-01-15"] and s["max_scheduler_delay_minutes"] == 553


# answers: watch
def test_heartbeat_is_quiet_before_the_deadline_and_raises_after():
    c = example()
    rows: list[dict] = []
    assert heartbeat.check(rows, "early-warning", c, datetime(2027, 1, 11, 7, 30, tzinfo=UTC))["state"] == "not_due"
    assert heartbeat.check(rows, "early-warning", c, datetime(2027, 1, 11, 8, 30, tzinfo=UTC))["state"] == "missing"
    rows.append(ledger.entry("early-warning", "success", "2027-01-11T05:50:00Z", "schedule", "05:47", finished="2027-01-11T05:51:00Z"))
    assert heartbeat.check(rows, "early-warning", c, datetime(2027, 1, 11, 8, 30, tzinfo=UTC))["state"] == "ok"


def test_heartbeat_ignores_weekends():
    assert heartbeat.check([], "early-warning", example(), datetime(2027, 1, 9, 12, 0, tzinfo=UTC))["state"] == "weekend"


def test_a_bad_status_is_refused():
    with pytest.raises(ValueError):
        ledger.entry("early-warning", "green", "2027-01-11T05:50:00Z", "schedule", "05:47")


def test_a_drill_raises_on_a_weekend_and_is_marked():
    r = heartbeat.check([], "early-warning", example(), datetime(2027, 1, 9, 12, 0, tzinfo=UTC), drill=True)
    assert r["state"] == "missing" and r["drill"] is True


def test_a_drill_after_the_restart_reports_ok():
    c = example()
    rows = [ledger.entry("early-warning", "success", "2027-01-09T12:05:00Z", "workflow_dispatch", finished="2027-01-09T12:05:30Z")]
    assert heartbeat.check(rows, "early-warning", c, datetime(2027, 1, 9, 12, 10, tzinfo=UTC), drill=True)["state"] == "ok"


def test_a_single_digit_hour_deadline_still_raises_after_it():
    # "9:00" compared as text would make 10:30 look earlier than the deadline and keep the alarm quiet all day.
    import dataclasses
    c = dataclasses.replace(example(), day_starts="9:00")
    r = heartbeat.check([], "early-warning", c, datetime(2027, 1, 11, 9, 30, tzinfo=UTC))   # 10:30 in Madrid
    assert r["state"] == "missing"
