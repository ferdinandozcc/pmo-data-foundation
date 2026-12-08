"""GitHub Actions as a deploy source: live, from real repositories.

    python -m connectors.github ferdinandozcc/pmo-data-foundation ferdinandozcc/product-ops-cockpit

Each successful run of a deploy workflow on the default branch is a deploy; its head commit gives the
lead time; a failed run is a failure that the next good run restores. In CI the job's GITHUB_TOKEN is
used; locally it works unauthenticated within GitHub's rate limit.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import UTC, datetime, timedelta

from pmo.dora import Deploy, failures_from_deploys, four_keys

from .http import JsonClient

DEPLOY_WORKFLOWS = [w.strip() for w in os.environ.get(
    "DEPLOY_WORKFLOWS", "pages build and deployment,Deploy,deploy").split(",")]


def _ts(s: str | None) -> datetime | None:
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def runs(c: JsonClient, repo: str, since: datetime) -> list[dict]:
    out, page = [], 1
    while True:
        res = c.get(f"/repos/{repo}/actions/runs?per_page=100&page={page}&created=>={since.date().isoformat()}")
        batch = res.get("workflow_runs", [])
        out += batch
        if len(batch) < 100 or page >= 10:
            return out
        page += 1


def deploys_from_runs(repo: str, workflow_runs: list[dict]) -> list[Deploy]:
    out = []
    for r in workflow_runs:
        if r.get("name") not in DEPLOY_WORKFLOWS or r.get("status") != "completed":
            continue
        if r.get("conclusion") not in ("success", "failure"):
            continue                                    # cancelled or skipped runs are not deploys
        head = r.get("head_commit") or {}
        at = _ts(r.get("updated_at")) or _ts(r.get("created_at"))
        if at is None:
            continue
        out.append(Deploy(service=repo.split("/")[-1], at=at,
                          ok=r["conclusion"] == "success", commit_at=_ts(head.get("timestamp")),
                          source="github-actions"))
    return out


def collect(repos: list[str], days: int = 28, c: JsonClient | None = None) -> dict:
    until = datetime.now(UTC)
    since = until - timedelta(days=days)
    token = os.environ.get("GITHUB_TOKEN")
    c = c or JsonClient("https://api.github.com", bearer=token)
    deploys = [d for repo in repos for d in deploys_from_runs(repo, runs(c, repo, since))]
    return four_keys(deploys, failures_from_deploys(deploys), since, until)


if __name__ == "__main__":
    print(json.dumps(collect(sys.argv[1:] or ["ferdinandozcc/pmo-data-foundation"]), indent=1))
