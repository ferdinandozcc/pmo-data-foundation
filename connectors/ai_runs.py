"""The real cost of the PMO's own AI: read from this repository's GitHub Actions logs.

    GITHUB_TOKEN=... python -m connectors.ai_runs ferdinandozcc/pmo-data-foundation

Claude Code prints its result at the end of every run, including `total_cost_usd` and `num_turns`. This
downloads the logs of each run of the workflows that call the model, reads those two numbers and writes
data/ai_runs.json, which feeds the AI value ledger. Reading logs needs a token with actions:read.
Standard library only.
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

MODEL_WORKFLOWS = ["Weekly steering pack", "Ask the portfolio"]
COST = re.compile(r'"total_cost_usd"\s*:\s*([0-9.]+)')
TURNS = re.compile(r'"num_turns"\s*:\s*([0-9]+)')
API = "https://api.github.com"


def _get(path: str, token: str) -> bytes:
    req = urllib.request.Request(API + path, headers={"Authorization": f"Bearer {token}",  # noqa: S310
                                                     "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 - fixed https GitHub API host
        return r.read()


def parse_log(zipped: bytes) -> tuple[float | None, int | None]:
    """Last reported cost and turns in a run's log archive; None when the model never answered."""
    cost = turns = None
    with zipfile.ZipFile(io.BytesIO(zipped)) as z:
        for name in z.namelist():
            text = z.read(name).decode("utf-8", "replace")
            for m in COST.finditer(text):
                cost = float(m.group(1))
            for m in TURNS.finditer(text):
                turns = int(m.group(1))
    return cost, turns


def collect(repo: str, token: str, workflows: list[str] = MODEL_WORKFLOWS, known: set[int] | None = None,
            pages: int = 5) -> list[dict]:
    """New completed runs of the model workflows. Runs already recorded are skipped, so their cost is kept even
    after GitHub deletes their logs (90 days)."""
    known = known or set()
    found = []
    for page in range(1, pages + 1):
        batch = json.loads(_get(f"/repos/{repo}/actions/runs?per_page=100&page={page}", token)).get("workflow_runs", [])
        found += batch
        if len(batch) < 100:
            break
    out = []
    for r in found:
        if r["name"] not in workflows or r["status"] != "completed" or r["id"] in known:
            continue
        try:
            cost, turns = parse_log(_get(f"/repos/{repo}/actions/runs/{r['id']}/logs", token))
        except Exception:  # logs expire after 90 days; keep the run without a cost
            cost, turns = None, None
        out.append({"run": r["id"], "workflow": r["name"], "date": r["created_at"][:10], "conclusion": r["conclusion"],
                    "cost_usd": round(cost, 4) if cost is not None else None, "turns": turns, "url": r["html_url"]})
    return out


def merge(old: list[dict], new: list[dict]) -> list[dict]:
    """History is kept: a run recorded once stays, newest first."""
    by_id = {r["run"]: r for r in old}
    by_id.update({r["run"]: r for r in new})
    return sorted(by_id.values(), key=lambda r: (r["date"], r["run"]), reverse=True)


def approved_packs(repo: str, token: str) -> dict:
    """Steering packs a person approved: merged pull requests opened by the weekly workflow."""
    prs = json.loads(_get(f"/repos/{repo}/pulls?state=closed&per_page=100", token))
    nums = [p["number"] for p in prs if p.get("merged_at") and p["title"].startswith("Weekly steering pack")]
    return {"count": len(nums), "evidence": "pull requests " + ", ".join(f"#{n}" for n in sorted(nums))
            + ", merged after review"}


def main(argv: list[str]) -> int:
    repo = argv[1] if len(argv) > 1 else os.environ.get("GITHUB_REPOSITORY", "")
    token = os.environ.get("GITHUB_TOKEN", "")
    if not repo or not token:
        print("usage: GITHUB_TOKEN=... python -m connectors.ai_runs owner/repo", file=sys.stderr)
        return 2
    path = Path("data/ai_runs.json")
    current = json.loads(path.read_text()) if path.exists() else {}
    old = current.get("runs", [])
    current["runs"] = merge(old, collect(repo, token, known={r["run"] for r in old}))
    current["refreshed"] = date.today().isoformat()
    try:
        approved = approved_packs(repo, token)
        if approved["count"]:
            current.setdefault("approved_outputs", {})["Weekly steering pack"] = approved
    except Exception as e:  # keep the last known count if the pull request list can't be read
        print(f"approved packs not refreshed: {e}", file=sys.stderr)
    path.write_text(json.dumps(current, indent=1) + "\n")
    print(f"{len(current['runs'])} runs written to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
