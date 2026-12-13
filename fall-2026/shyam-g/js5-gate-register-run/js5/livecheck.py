"""The independent act-time check (APPROVAL.md section 3; CONTROLLED-FAILURE.md).

For each approved item: a fresh GET to the posting's OWN endpoint (not the board list the proposal came from),
hash the returned title/location/text with this module's own code, compare with the proposal's content_sha256.

Deliberately self-contained: it imports nothing from js5 (not the proposal builder, filter, screen or providers),
so a bug in the code that built the proposal cannot also make this check agree with it. The hashing rule is
written out again here on purpose; tests/test_livecheck.py checks both copies agree on saved responses.

Verdicts per item: live (200 + same hash) | changed (200 + different hash) | dead (404) | unknown (anything else).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import urllib.error
import urllib.parse
import urllib.request

ALLOWED_HOSTS = ("boards-api.greenhouse.io", "api.lever.co")
UA = "js5-job-agent livecheck (course project; read-only)"


def posting_url(key: str) -> str:
    ats, board, pid = key.split(":", 2)
    q = urllib.parse.quote
    if ats == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{q(board)}/jobs/{q(pid)}"
    if ats == "lever":
        return f"https://api.lever.co/v0/postings/{q(board)}/{q(pid)}"
    raise ValueError(f"unknown ats in {key!r}")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def http_get(url: str, timeout: float = 15) -> tuple[int, bytes]:
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS:
        raise PermissionError(f"livecheck refused: {url} is not on the allow-list")
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="GET")
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, b""


def own_hash(ats: str, obj: dict) -> str:
    if ats == "greenhouse":
        f = {"title": obj.get("title") or "", "location": (obj.get("location") or {}).get("name") or "",
             "content": obj.get("content") or ""}
    else:
        c = obj.get("categories") or {}
        f = {"title": obj.get("text") or "", "location": c.get("location") or "",
             "content": json.dumps([obj.get("descriptionPlain") or "", obj.get("additionalPlain") or "",
                                    [[x.get("text", ""), x.get("content", "")] for x in obj.get("lists") or []]],
                                   ensure_ascii=False)}
    return hashlib.sha256(json.dumps(f, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def check_item(key: str, expected_sha256: str, get=http_get) -> dict:
    url = posting_url(key)
    at = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    try:
        status, body = get(url)
    except Exception as e:                                   # timeout, DNS, refused
        return {"key": key, "url": url, "checked_at": at, "http_status": None, "verdict": "unknown",
                "why": f"{type(e).__name__}: {e}"[:200]}
    rec = {"key": key, "url": url, "checked_at": at, "http_status": status}
    if status == 404:
        return {**rec, "verdict": "dead", "why": "HTTP 404 from the posting's own endpoint"}
    if status != 200:
        return {**rec, "verdict": "unknown", "why": f"HTTP {status}"}
    try:
        got = own_hash(key.split(":", 1)[0], json.loads(body))
    except (json.JSONDecodeError, AttributeError) as e:
        return {**rec, "verdict": "unknown", "why": f"body not a posting: {e}"[:200]}
    rec.update(observed_sha256=got, expected_sha256=expected_sha256)
    if got != expected_sha256:
        return {**rec, "verdict": "changed", "why": "content hash differs from the approved proposal"}
    return {**rec, "verdict": "live", "why": "HTTP 200 and the same content hash"}
