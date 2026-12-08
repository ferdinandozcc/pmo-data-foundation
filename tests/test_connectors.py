"""Connectors and DORA, tested without network: every client gets a fake transport."""
import io
import json
import urllib.error
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from connectors import confluence, github, jenkins, jira, launchdarkly, seed_jira
from connectors.http import HttpError, JsonClient
from pmo.dora import Deploy, Failure, failures_from_deploys, four_keys
from pmo.generate import build

FIX = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIX / name).read_text())


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeClient:
    """Answers JsonClient calls from a script of (method, path-prefix) -> response."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def _answer(self, method, path, body=None):
        self.calls.append((method, path, body))
        for (m, prefix), resp in self.routes.items():
            if m == method and path.startswith(prefix):
                return resp(body) if callable(resp) else resp
        raise AssertionError(f"unexpected call {method} {path}")

    def get(self, path):
        return self._answer("GET", path)

    def post(self, path, body):
        return self._answer("POST", path, body)

    def put(self, path, body):
        return self._answer("PUT", path, body)


# ---------------------------------------------------------------- http


def test_http_retries_429_then_succeeds(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    calls = []

    def opener(req, timeout):
        calls.append(req.full_url)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "busy", {"Retry-After": "1"}, io.BytesIO(b""))
        return FakeResponse(b'{"ok": true}')
    assert JsonClient("https://x.test", opener=opener).get("/a") == {"ok": True}
    assert len(calls) == 2


def test_http_does_not_retry_4xx_and_keeps_the_token_out_of_the_error():
    def opener(req, timeout):
        raise urllib.error.HTTPError(req.full_url, 401, "no", {}, io.BytesIO(b"unauthorised"))
    c = JsonClient("https://x.test", basic=("me@x.test", "SECRET-TOKEN"), opener=opener)
    with pytest.raises(HttpError) as e:
        c.get("/a")
    assert e.value.status == 401 and "SECRET-TOKEN" not in str(e.value)


# ---------------------------------------------------------------- jira


def test_jira_search_follows_pagination():
    pages = iter(load("jira_issues.json")["pages"])
    c = FakeClient({("POST", "/rest/api/3/search/jql"): lambda body: next(pages)})
    issues = jira.search(c, "project = PMO", ["labels"])
    assert [i["key"] for i in issues] == ["PMO-10", "PMO-11", "PMO-500"]
    assert c.calls[1][2]["nextPageToken"] == "abc"


def test_jira_state_overrides_the_recorded_state():
    fx = load("jira_issues.json")
    issues = [i for page in fx["pages"] for i in page["issues"]]
    p = build()
    before = {i.key: i for i in p.items}
    summary = jira.overlay(p, issues, load("jira_epics.json")["issues"], today=date(2026, 12, 8))
    after = {i.key: i for i in p.items}
    assert summary == {"jira_issues": 3, "mirrored": 2, "created_in_jira": 1, "with_gaps": 2}

    done = after[fx["mirrors"]["done"]]                    # closed in Jira -> done on Jira's date
    assert before[done.key].done is None and done.done == date(2026, 12, 5) and done.points == 5
    assert done.initiative_id == "I1" and not done.source_gaps

    reopened = after[fx["mirrors"]["reopened"]]            # no stream label, no epic, points from label
    assert reopened.done is None and reopened.points == 3
    assert "work stream label missing" in reopened.source_gaps

    new = after["PMO-500"]                                 # created by hand in Jira
    assert new.team_id == "T2" and new.work_stream == "support" and new.started == date(2026, 12, 7)
    assert new.source_gaps == ["no estimate"]


def test_seed_plan_mirrors_open_work_and_keeps_deliberate_gaps():
    epics, stories = seed_jira.plan("PMO")
    p = build()
    assert len(epics) == len(p.initiatives)
    assert len(stories) == sum(1 for i in p.items if not i.done)
    gap_item = next(s for s in stories if "work stream label missing" in s["item"].source_gaps)
    assert not any(lab.startswith("stream-") for lab in gap_item["fields"]["labels"])


# ---------------------------------------------------------------- confluence


def test_markdown_to_confluence_storage():
    md = "# Pack\n\n**Off track:** I3\n\n- one\n- two\n\n| a | b |\n|---|---|\n| 1 | <x> |\n"
    out = confluence.md_to_storage(md)
    assert "<h1>Pack</h1>" in out and "<strong>Off track:</strong>" in out
    assert "<ul>\n<li>one</li>\n<li>two</li>\n</ul>" in out
    assert "<th>a</th>" in out and "<td>&lt;x&gt;</td>" in out


def test_publish_creates_then_updates_the_same_page():
    pages = []
    c = FakeClient({
        ("GET", "/wiki/api/v2/spaces"): {"results": [{"id": "99"}]},
        ("GET", "/wiki/api/v2/pages?"): lambda _: {"results": pages},
        ("GET", "/wiki/api/v2/pages/7"): {"id": "7", "version": {"number": 1}},
        ("POST", "/wiki/api/v2/pages"): lambda body: pages.append({"id": "7"}) or {"id": "7"},
        ("PUT", "/wiki/api/v2/pages/7"): lambda body: body,
    })
    confluence.publish(c, "PMO", "Steering pack 2026-12-08", "# hi")
    updated = confluence.publish(c, "PMO", "Steering pack 2026-12-08", "# hi again")
    assert updated["version"]["number"] == 2
    assert [m for m, *_ in c.calls].count("POST") == 1


# ---------------------------------------------------------------- deploy and failure sources


def test_github_runs_become_deploys_with_lead_time():
    runs = load("github_runs.json")
    deploys = [d for repo in {r["repo"] for r in runs}
               for d in github.deploys_from_runs(repo, [r for r in runs if r["repo"] == repo])]
    assert len(deploys) == len(runs) and all(d.ok for d in deploys)
    assert all(d.at > d.commit_at for d in deploys)
    assert {d.service for d in deploys} == {"pmo-data-foundation", "product-ops-cockpit"}


def test_jenkins_builds_skip_aborted_and_running():
    ds = jenkins.deploys_from_builds("core", load("jenkins_job.json"))
    assert [d.ok for d in ds] == [True, False, True]
    assert ds[0].commit_at == datetime(2025, 11, 28, 2, 0, tzinfo=UTC)   # oldest commit in the build


def test_launchdarkly_kill_switch_is_a_failure_restored_when_turned_back_on():
    fs = launchdarkly.failures_from_audit(load("launchdarkly_audit.json")["items"],
                                          {"new-rating-engine": "core"})
    assert len(fs) == 1 and fs[0].service == "core"
    assert fs[0].restored_at - fs[0].at == timedelta(hours=3)


# ---------------------------------------------------------------- dora arithmetic


def _t(h):
    return datetime(2026, 11, 2, tzinfo=UTC) + timedelta(hours=h)


def test_four_keys_on_a_known_sequence():
    deploys = [
        Deploy("api", _t(10), True, _t(4), "x"),      # lead 6h
        Deploy("api", _t(30), False, _t(28), "x"),    # failed deploy
        Deploy("api", _t(32), True, _t(31), "x"),     # restores it, lead 1h
        Deploy("api", _t(80), True, _t(60), "x"),     # lead 20h
    ]
    failures = failures_from_deploys(deploys) + [Failure("api", _t(90), _t(93), "ld", "kill switch")]
    k = four_keys(deploys, failures, _t(0), _t(24 * 14))
    assert k["deploys"] == 3 and k["deploys_per_week"] == 1.5
    assert k["lead_time_hours"]["p50"] == 6.0
    assert k["failures"] == 2 and k["change_failure_rate_pct"] == 66.7    # deploys at 10h and 80h each followed by a failure
    assert k["time_to_restore_hours"]["p50"] == 3.0


def test_a_run_of_failed_deploys_counts_once():
    ds = [Deploy("a", _t(1), False, None, "x"), Deploy("a", _t(2), False, None, "x"), Deploy("a", _t(5), True, None, "x")]
    fs = failures_from_deploys(ds)
    assert len(fs) == 1 and fs[0].restored_at == _t(5)


def test_every_seed_label_is_a_valid_jira_label():
    # Jira rejects labels with spaces; "AI Platform" once produced item keys like "AI -561".
    _, stories = seed_jira.plan("PMO")
    bad = [lab for s in stories for lab in s["fields"]["labels"] if " " in lab]
    assert not bad, bad[:3]


def test_each_pack_is_checked_against_its_own_facts(tmp_path, monkeypatch):
    import check_packs
    monkeypatch.chdir(tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / "packs").mkdir()
    facts = {"forecast": [], "raid": [{"id": "R1", "description": "Vendor delay"}], "x": 41}
    (tmp_path / "data" / "facts.json").write_text(json.dumps({**facts, "x": 99}))
    (tmp_path / "packs" / "old.md").write_text("R1 vendor delay. Value 41.")
    (tmp_path / "packs" / "old.facts.json").write_text(json.dumps(facts))
    assert check_packs.main([]) == 0                         # old pack passes against its snapshot
    (tmp_path / "packs" / "old.facts.json").unlink()
    assert check_packs.main([]) == 1                         # same pack fails against today's facts
