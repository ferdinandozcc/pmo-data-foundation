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


def collect(repo: str, token: str, workflows: list[str] = MODEL_WORKFLOWS) -> list[dict]:
    res = json.loads(_get(f"/repos/{repo}/actions/runs?per_page=100", token))
    out = []
    for r in res.get("workflow_runs", []):
        if r["name"] not in workflows or r["status"] != "completed":
            continue
        try:
            cost, turns = parse_log(_get(f"/repos/{repo}/actions/runs/{r['id']}/logs", token))
        except Exception:  # logs expire after 90 days; keep the run without a cost
            cost, turns = None, None
        out.append({"run": r["id"], "workflow": r["name"], "date": r["created_at"][:10], "conclusion": r["conclusion"],
                    "cost_usd": round(cost, 4) if cost is not None else None, "turns": turns, "url": r["html_url"]})
    return out


def main(argv: list[str]) -> int:
    repo = argv[1] if len(argv) > 1 else os.environ.get("GITHUB_REPOSITORY", "")
    token = os.environ.get("GITHUB_TOKEN", "")
    if not repo or not token:
        print("usage: GITHUB_TOKEN=... python -m connectors.ai_runs owner/repo", file=sys.stderr)
        return 2
    path = Path("data/ai_runs.json")
    current = json.loads(path.read_text()) if path.exists() else {}
    current.update(runs=collect(repo, token), refreshed=date.today().isoformat())
    path.write_text(json.dumps(current, indent=1) + "\n")
    print(f"{len(current['runs'])} runs written to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
