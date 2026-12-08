"""A small JSON-over-HTTPS client: timeouts, retries with backoff on 429/5xx, and no secrets in errors."""
from __future__ import annotations

import base64
import json
import time
import urllib.error
import urllib.request
from typing import Any


class HttpError(RuntimeError):
    def __init__(self, status: int, url: str, body: str):
        super().__init__(f"HTTP {status} from {url}: {body[:300]}")
        self.status = status


class JsonClient:
    def __init__(self, base_url: str, *, basic: tuple[str, str] | None = None, bearer: str | None = None,
                 timeout: float = 20, retries: int = 3, opener: Any = None):
        self.base_url = base_url.rstrip("/")
        self.headers = {"Accept": "application/json", "Content-Type": "application/json",
                        "User-Agent": "pmo-data-foundation"}
        if basic:
            token = base64.b64encode(f"{basic[0]}:{basic[1]}".encode()).decode()
            self.headers["Authorization"] = f"Basic {token}"
        if bearer:
            self.headers["Authorization"] = f"Bearer {bearer}"
        self.timeout, self.retries = timeout, retries
        self._open = opener or urllib.request.urlopen   # injectable, so tests never touch the network

    def request(self, method: str, path: str, body: Any = None, timeout: float | None = None) -> Any:
        url = path if path.startswith("http") else self.base_url + path
        data = json.dumps(body).encode() if body is not None else None
        for attempt in range(self.retries + 1):
            req = urllib.request.Request(url, data=data, method=method, headers=self.headers)
            try:
                with self._open(req, timeout=timeout or self.timeout) as resp:
                    raw = resp.read()
                    return json.loads(raw) if raw else None
            except urllib.error.HTTPError as e:
                retryable = e.code == 429 or e.code >= 500
                if not retryable or attempt == self.retries:
                    raise HttpError(e.code, url, e.read().decode("utf-8", "replace")) from None
                wait = float(e.headers.get("Retry-After") or 2 ** attempt)
                time.sleep(min(wait, 30))
        raise AssertionError("unreachable")

    def get(self, path: str) -> Any:
        return self.request("GET", path)

    def post(self, path: str, body: Any, timeout: float | None = None) -> Any:
        return self.request("POST", path, body, timeout)

    def put(self, path: str, body: Any) -> Any:
        return self.request("PUT", path, body)
