"""GitHub Issues for the early-warning check: find, create, update and comment, over the REST API.

Uses the workflow's GITHUB_TOKEN. Issues are matched by label and by a marker in the body, never by
title, so a title that changes every day still updates the same issue.
"""
from __future__ import annotations

import os
from typing import Any

from pmo.early_warning import ALERT_LABEL, WATCH_LABEL, initiative_of

from .http import JsonClient

WATCH_TITLE = "Forecast watch (daily)"


class Issues:
    def __init__(self, repo: str, client: JsonClient | None = None):
        self.repo = repo
        self.c = client or JsonClient("https://api.github.com", bearer=os.environ["GITHUB_TOKEN"])

    def _open(self, label: str) -> list[dict[str, Any]]:
        got = self.c.get(f"/repos/{self.repo}/issues?state=open&labels={label}&per_page=100") or []
        return [i for i in got if "pull_request" not in i]

    def watch(self) -> dict[str, Any] | None:
        found = self._open(WATCH_LABEL)
        return found[0] if found else None

    def alerts(self) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for i in self._open(ALERT_LABEL):
            iid = initiative_of(i.get("body"))
            if iid:
                out[iid] = i
        return out

    def create(self, title: str, body: str, label: str) -> dict[str, Any]:
        return self.c.post(f"/repos/{self.repo}/issues", {"title": title, "body": body, "labels": [label]})

    def update(self, number: int, title: str, body: str) -> dict[str, Any]:
        return self.c.request("PATCH", f"/repos/{self.repo}/issues/{number}", {"title": title, "body": body})

    def comment(self, number: int, body: str) -> dict[str, Any]:
        return self.c.post(f"/repos/{self.repo}/issues/{number}/comments", {"body": body})
