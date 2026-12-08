"""Jenkins as a deploy source (adapter tested against example responses in the documented format).

Reads a deploy job's builds from
  GET {JENKINS_URL}/job/{job}/api/json?tree=builds[number,result,timestamp,duration,changeSets[items[timestamp]]]
Timestamps in the Jenkins API are epoch milliseconds; a build finishes at timestamp + duration.
"""
from __future__ import annotations

from datetime import UTC, datetime

from pmo.dora import Deploy

TREE = "builds[number,result,timestamp,duration,changeSets[items[timestamp]]]"


def _ms(v: int) -> datetime:
    return datetime.fromtimestamp(v / 1000, tz=UTC)


def deploys_from_builds(service: str, job: dict) -> list[Deploy]:
    out = []
    for b in job.get("builds", []):
        if b.get("result") not in ("SUCCESS", "FAILURE"):
            continue                                    # ABORTED, UNSTABLE, in progress: not a deploy
        commits = [i["timestamp"] for cs in b.get("changeSets", []) for i in cs.get("items", [])]
        out.append(Deploy(service=service, at=_ms(b["timestamp"] + b.get("duration", 0)),
                          ok=b["result"] == "SUCCESS", commit_at=_ms(min(commits)) if commits else None,
                          source="jenkins"))
    return out
