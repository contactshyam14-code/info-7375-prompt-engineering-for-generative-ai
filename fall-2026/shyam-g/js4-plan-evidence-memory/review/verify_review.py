"""One-command verification of Claude's first review of PLAN.md v0.1 (R1, R2a, R2b, R4).

Written by Claude (Opus 5.5) on 2026-12-06. The owner runs it; the owner's run is the evidence.
Standard library only. Network: GET only, to the two allow-listed hosts in JS2's policy, no redirects
followed (a redirect is recorded as its status code, not followed).

Writes:  review/evidence/verify-review-<local timestamp>.txt   (also printed)
Run from anywhere:  python review/verify_review.py
"""
from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import platform
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent              # .../js4-plan-evidence-memory/review
JS2_RAW = HERE.parent.parent / "js2-loop-tools-diff" / "jobs" / "runs" / "2026-11-10T213906-after-patch" / "raw"
ALLOWED_HOSTS = {"boards-api.greenhouse.io", "api.lever.co"}
UA = "js4-job-agent review check (course project; read-only)"
LINES: list[str] = []


def out(s: str = "") -> None:
    print(s, flush=True)
    LINES.append(s)


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None                                          # surface 30x as an HTTPError


OPENER = urllib.request.build_opener(_NoRedirect)


def get(url: str) -> tuple[int, bytes, str]:
    host = urllib.parse.urlsplit(url).hostname
    if host not in ALLOWED_HOSTS:
        raise SystemExit(f"REFUSED: {host} is not on the allow-list")
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="GET")
    try:
        with OPENER.open(req, timeout=15) as r:
            return r.status, r.read(), r.headers.get("Location") or ""
    except urllib.error.HTTPError as e:
        return e.code, e.read() or b"", e.headers.get("Location") or ""


# ---------------------------------------------------------------- R1
def r1(trials: int = 5) -> None:
    out("=== R1: is PLAN v0.1's check-then-os.replace write atomic? ===")
    out("Design copied from PLAN.md v0.1 section 6: read version, compare, write temp, os.replace.")
    lost = crashed = caught = 0
    for t in range(1, trials + 1):
        d = pathlib.Path(tempfile.mkdtemp(prefix="js4-r1-"))
        p = d / "state.json"
        p.write_text(json.dumps({"version": 7, "writer": None}))
        results: dict[str, str] = {}

        def write(name: str) -> None:
            try:
                seen = json.loads(p.read_text())["version"]              # read
                time.sleep(0.2)                                          # the other watcher runs here
                if json.loads(p.read_text())["version"] != seen:         # compare
                    results[name] = "StaleWrite raised"
                    return
                tmp = d / f"{name}.tmp"
                tmp.write_text(json.dumps({"version": seen + 1, "writer": name}))
                os.replace(tmp, p)                                       # swap
                results[name] = f"wrote version {seen + 1}"
            except Exception as e:                                       # e.g. WinError 5 on a colliding replace
                results[name] = f"CRASHED {type(e).__name__}: {e}"

        ts = [threading.Thread(target=write, args=(n,)) for n in ("W-A", "W-B")]
        [x.start() for x in ts]
        [x.join() for x in ts]
        final = p.read_text()
        vals = list(results.values())
        if all(v.startswith("wrote") for v in vals):
            verdict = "both wrote v8 -> one write LOST, no error"
            lost += 1
        elif any(v.startswith("CRASHED") for v in vals):
            verdict = "a writer CRASHED with an OS error, not StaleWrite (design did not catch the conflict)"
            crashed += 1
        else:
            verdict = "conflict caught as StaleWrite"
            caught += 1
        out(f"  trial {t}: W-A {results.get('W-A')}; W-B {results.get('W-B')}; final {final}  -> {verdict}")
        shutil.rmtree(d, ignore_errors=True)
    out(f"  RESULT: of {trials} trials: {lost} lost a write silently, {crashed} crashed with an OS error, "
        f"{caught} raised StaleWrite.")
    out("")


# ---------------------------------------------------------------- R2b
def r2b(max_ids: int = 3) -> None:
    out("=== R2(b): what does a closed Greenhouse posting return? ===")
    saved = json.loads((JS2_RAW / "greenhouse-formlabs.json").read_text(encoding="utf-8"))
    old_ids = [str(j["id"]) for j in saved["jobs"]]
    url = "https://boards-api.greenhouse.io/v1/boards/formlabs/jobs"
    status, body, _ = get(url)
    out(f"  GET {url} -> HTTP {status}")
    if status != 200:
        out("  RESULT: list fetch failed; R2(b) not checked.")
        out("")
        return
    now_ids = {str(j["id"]) for j in json.loads(body)["jobs"]}
    missing = sorted(i for i in old_ids if i not in now_ids)
    out(f"  saved 2026-11-10 (JS2 after-patch raw): {len(old_ids)} ids; listed now: {len(now_ids)}; "
        f"in saved but not listed now: {len(missing)}")
    codes = []
    for i in missing[:max_ids]:
        u = f"https://boards-api.greenhouse.io/v1/boards/formlabs/jobs/{i}"
        s, _, loc = get(u)
        codes.append(s)
        out(f"  GET {u} -> HTTP {s}" + (f" (Location: {loc})" if loc else ""))
    if now_ids:
        ctrl = sorted(now_ids)[0]
        u = f"https://boards-api.greenhouse.io/v1/boards/formlabs/jobs/{ctrl}"
        s, _, _ = get(u)
        out(f"  control (still listed) GET {u} -> HTTP {s}")
    if not codes:
        out("  RESULT: no missing ids today, so R2(b) could not be observed.")
    else:
        out(f"  RESULT: missing ids returned {codes}. "
            + ("All 404: PLAN's '404 means gone' rule matches." if all(c == 404 for c in codes)
               else "Not all 404: R2(b) holds; S5's verdict rule needs to change."))
    out("")


# ---------------------------------------------------------------- R2a
def r2a() -> None:
    out("=== R2(a): does Lever page the postings list? ===")
    base = "https://api.lever.co/v0/postings/spotify?mode=json"
    s, body, _ = get(base)
    full = len(json.loads(body)) if s == 200 else None
    out(f"  GET {base} -> HTTP {s}, {full} postings")
    s2, body2, _ = get(base + "&limit=5")
    lim = len(json.loads(body2)) if s2 == 200 else None
    out(f"  GET {base}&limit=5 -> HTTP {s2}, {lim} postings")
    saved = json.loads((JS2_RAW / "lever-spotify.json").read_text(encoding="utf-8"))
    out(f"  saved 2026-11-10 (JS2 after-patch raw): {len(saved)} postings")
    out("  RESULT: " + ("limit is honoured, so the endpoint CAN page; whether the default response is "
                        "complete is not proven by this check (owner: read Lever's docs on the default)."
                        if lim == 5 else "limit was not honoured as expected; see numbers above."))
    out("")


# ---------------------------------------------------------------- R4
def r4() -> None:
    out("=== R4: does the source carry its own 'published' date? ===")
    saved = json.loads((JS2_RAW / "greenhouse-formlabs.json").read_text(encoding="utf-8"))
    j = saved["jobs"][0]
    out(f"  Greenhouse saved job keys: {sorted(j.keys())}")
    for k in ("updated_at", "first_published", "created_at"):
        if k in j:
            out(f"    {k} = {j[k]}")
    lev = json.loads((JS2_RAW / "lever-spotify.json").read_text(encoding="utf-8"))
    if lev:
        out(f"  Lever saved posting keys: {sorted(lev[0].keys())}")
        if "createdAt" in lev[0]:
            ms = lev[0]["createdAt"]
            out(f"    createdAt = {ms} ({dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).isoformat()})")
    out("  RESULT: owner decides what each field means; the field list above is what the source sends.")
    out("")


def main() -> None:
    now = dt.datetime.now().astimezone()
    out("verify_review.py — checks of Claude's review of PLAN.md v0.1 (written by Claude, run by the owner)")
    out(f"run at: {now.isoformat(timespec='seconds')}")
    out(f"python: {platform.python_version()} ({sys.executable})")
    out(f"saved responses: {JS2_RAW}")
    out("")
    for step in (r1, r2b, r2a, r4):
        try:
            step()
        except Exception as e:                                           # record, don't hide
            out(f"  ERROR in {step.__name__}: {type(e).__name__}: {e}")
            out("")
    ev = HERE / "evidence"
    ev.mkdir(exist_ok=True)
    f = ev / f"verify-review-{now.strftime('%Y-%m-%dT%H%M%S')}.txt"
    f.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    print(f"\nsaved: {f}")


if __name__ == "__main__":
    main()
