"""LaunchDarkly as a failure source (adapter tested against example responses in the documented format).

A release flag switched off in production is a kill switch: a change failed even though the deploy
succeeded. Switching it back on restores service. Reads the audit log:
  GET /api/v2/auditlog?spec=proj/{project}:env/production:flag/*
Entries carry `date` (epoch ms), `target.resources`, and `accesses[].action` (updateOn for on/off).
The new on/off state is in `currentVersion.environments.production.on` when present.
"""
from __future__ import annotations

from datetime import UTC, datetime

from pmo.dora import Failure


def _ms(v: int) -> datetime:
    return datetime.fromtimestamp(v / 1000, tz=UTC)


def failures_from_audit(entries: list[dict], service_for_flag: dict[str, str]) -> list[Failure]:
    """Pair each production kill switch with the next time the same flag is turned back on."""
    toggles = []
    for e in sorted(entries, key=lambda e: e["date"]):
        if not any(a.get("action") == "updateOn" for a in e.get("accesses", [])):
            continue
        flag = e.get("key") or e.get("name")
        state = (e.get("currentVersion", {}).get("environments", {}).get("production", {}) or {}).get("on")
        if flag is None or state is None:
            continue
        toggles.append((flag, _ms(e["date"]), bool(state)))
    out = []
    for i, (flag, at, on) in enumerate(toggles):
        if on:
            continue
        back = next((t for f, t, s in toggles[i + 1:] if f == flag and s), None)
        out.append(Failure(service=service_for_flag.get(flag, flag), at=at, restored_at=back,
                           source="launchdarkly", reason=f"kill switch: {flag}"))
    return out
