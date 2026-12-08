"""DORA's four keys from deployment and change events, whatever system they came from.

Connectors turn GitHub Actions runs, Jenkins builds and LaunchDarkly flag changes into the events below;
this module only does the arithmetic, so the definitions live in one place and are tested once.

  deployment frequency   successful production deploys per week
  lead time for changes  commit -> running in production (median and P85)
  change failure rate    share of deploys followed by a failure (failed deploy, rollback or kill switch)
                         before the next good deploy
  time to restore        failure -> next good deploy or flag restored (median)

These are team and system measures. They are never broken down by person (docs/adr/0004).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Deploy:
    service: str
    at: datetime                 # when it finished
    ok: bool
    commit_at: datetime | None   # oldest commit it shipped, for lead time
    source: str


@dataclass(frozen=True)
class Failure:                   # something that broke production and needed a fix
    service: str
    at: datetime
    restored_at: datetime | None
    source: str
    reason: str


def _hours(td: timedelta) -> float:
    return round(td.total_seconds() / 3600, 1)


def _p(values: list[float], q: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    return s[min(len(s) - 1, int(q * len(s)))]


def failures_from_deploys(deploys: list[Deploy]) -> list[Failure]:
    """A failed deploy is a failure; it is restored by the next good deploy of the same service."""
    out = []
    by_service: dict[str, list[Deploy]] = {}
    for d in sorted(deploys, key=lambda d: d.at):
        by_service.setdefault(d.service, []).append(d)
    for service, ds in by_service.items():
        for i, d in enumerate(ds):
            if d.ok or (i > 0 and not ds[i - 1].ok):
                continue                                # count a run of failures once
            nxt = next((x for x in ds[i + 1:] if x.ok), None)
            out.append(Failure(service, d.at, nxt.at if nxt else None, d.source, "failed deploy"))
    return out


def four_keys(deploys: list[Deploy], failures: list[Failure], since: datetime, until: datetime) -> dict:
    window = [d for d in deploys if since <= d.at <= until]
    good = sorted((d for d in window if d.ok), key=lambda d: d.at)
    fails = [f for f in failures if since <= f.at <= until]
    weeks = max((until - since).days / 7, 1)

    lead = [_hours(d.at - d.commit_at) for d in good if d.commit_at and d.at >= d.commit_at]
    # a good deploy "caused" a failure if the next event for that service is a failure
    caused = 0
    for d in good:
        nxt_good = next((x.at for x in good if x.service == d.service and x.at > d.at), until)
        if any(f.service == d.service and d.at < f.at <= nxt_good for f in fails):
            caused += 1
    restore = [_hours(f.restored_at - f.at) for f in fails if f.restored_at]

    return {
        "window": {"from": since.date().isoformat(), "to": until.date().isoformat()},
        "services": sorted({d.service for d in window}),
        "deploys": len(good),
        "deploys_per_week": round(len(good) / weeks, 1),
        "lead_time_hours": {"p50": _p(lead, 0.5), "p85": _p(lead, 0.85), "n": len(lead)},
        "change_failure_rate_pct": round(100 * caused / len(good), 1) if good else None,
        "failures": len(fails),
        "time_to_restore_hours": {"p50": _p(restore, 0.5), "open": sum(1 for f in fails if not f.restored_at)},
        "sources": sorted({d.source for d in window} | {f.source for f in fails}),
    }
