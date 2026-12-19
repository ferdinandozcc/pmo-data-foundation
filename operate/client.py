"""One TOML file per client team, in clients/. Read before every run; a bad file stops the run, it is never guessed.

The file holds where the data comes from, who approves, when the day starts, and the success and stop criteria agreed
before the first run. It never holds secrets (those live in the repository's secrets) and never a per-person field
(docs/adr/0004).
"""
from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

CLIENTS = Path(__file__).resolve().parent.parent / "clients"
FORBIDDEN = ("assignee", "per_person", "per_engineer", "individual")
REQUIRED = ("name", "timezone", "day_starts", "approver_role", "jira_projects", "jobs", "success", "stop")


class ClientConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Client:
    name: str
    timezone: str
    day_starts: str            # "09:00": a daily job must have run by then, local time
    approver_role: str         # a role, not a name; the name lives in the client's own records
    jira_projects: tuple[str, ...]
    jobs: dict[str, dict]
    success: dict[str, float]
    stop: dict[str, float]

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)


def _walk_keys(d: dict, prefix: str = ""):
    for k, v in d.items():
        yield f"{prefix}{k}"
        if isinstance(v, dict):
            yield from _walk_keys(v, f"{prefix}{k}.")


def parse(raw: dict) -> Client:
    missing = [k for k in REQUIRED if k not in raw]
    if missing:
        raise ClientConfigError(f"missing: {', '.join(missing)}")
    bad = [k for k in _walk_keys(raw) if any(f in k.lower() for f in FORBIDDEN)]
    if bad:
        raise ClientConfigError(f"per-person fields are not allowed (docs/adr/0004): {', '.join(bad)}")
    secrets = [k for k in _walk_keys(raw) if any(s in k.lower() for s in ("token", "password", "secret", "api_key"))]
    if secrets:
        raise ClientConfigError(f"secrets go in repository secrets, not in the client file: {', '.join(secrets)}")
    hh, _, mm = str(raw["day_starts"]).partition(":")
    if not (hh.isdigit() and mm.isdigit() and 0 <= int(hh) < 24 and 0 <= int(mm) < 60):
        raise ClientConfigError(f"day_starts must be HH:MM, got {raw['day_starts']!r}")
    ZoneInfo(raw["timezone"])   # raises on an unknown zone
    if not raw["jira_projects"]:
        raise ClientConfigError("at least one Jira project key")
    for name, job in raw["jobs"].items():
        if "schedule_utc" not in job:
            raise ClientConfigError(f"job {name} has no schedule_utc")
    return Client(raw["name"], raw["timezone"], str(raw["day_starts"]), raw["approver_role"],
                  tuple(raw["jira_projects"]), dict(raw["jobs"]), dict(raw["success"]), dict(raw["stop"]))


def load(name: str, folder: Path = CLIENTS) -> Client:
    path = folder / f"{name}.toml"
    with path.open("rb") as f:
        return parse(tomllib.load(f))
