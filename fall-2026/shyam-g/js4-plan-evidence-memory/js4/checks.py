"""S8: the checks behind the tool evidence matrix (EVIDENCE-MATRIX.md).

Every check here looks at the SOURCE, never at what the generator said about it:
  - count / new_to_memory: recount from the saved raw response file on disk + the memory snapshot
  - live: a fresh per-posting GET to the ATS (a different endpoint from the list fetch)
  - location / remote / work_auth / pay / recently_published: read the posting's own fields and text
    in the saved raw file

Deliberately self-contained (R3): it does not import the watcher, the diff, the report or the
providers, so a bug in the code that wrote a claim cannot also make the check agree with it.
Verdicts: supported / contradicted / insufficient.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import pathlib
import re
import urllib.error
import urllib.request

ALLOWED_HOSTS = ("boards-api.greenhouse.io", "api.lever.co")
UA = "js4-job-agent check (course project; read-only)"


def _v(verdict, claim, evidence, **extra):
    return {"verdict": verdict, "claim": claim, "evidence": evidence, **extra}


# ---------- reading the raw file with its own minimal parser ----------

def _raw_items(run_dir: pathlib.Path, source: str):
    p = pathlib.Path(run_dir) / "raw" / f"{source}.json"
    if not p.exists():
        return None, f"raw/{source}.json (missing)"
    data = json.loads(p.read_text(encoding="utf-8"))
    items = data["jobs"] if isinstance(data, dict) and "jobs" in data else data
    return items, f"raw/{source}.json"


def _raw_posting(run_dir, source, pid):
    items, ev = _raw_items(run_dir, source)
    if items is None:
        return None, ev
    for it in items:
        if str(it.get("id")) == str(pid):
            return it, f"{ev} id={pid}"
    return None, f"{ev} id={pid} (not in file)"


def _text(item: dict) -> str:
    """Plain text of a posting, from the raw fields (Greenhouse content is HTML-escaped HTML)."""
    if "content" in item:                                   # Greenhouse
        t = html.unescape(html.unescape(item.get("content") or ""))
    else:                                                   # Lever
        parts = [item.get("descriptionPlain") or "", item.get("additionalPlain") or ""]
        for lst in item.get("lists") or []:
            parts.append(lst.get("text", "") + "\n" + (lst.get("content") or ""))
        t = "\n".join(parts)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"[ \t\r\f\v]+", " ", html.unescape(t))


def _location(item: dict) -> str:
    if "content" in item:
        return (item.get("location") or {}).get("name") or ""
    return (item.get("categories") or {}).get("location") or ""


# ---------- count claims (the planted-error check) ----------

def check_count_claim(claim: dict, run_dir) -> dict:
    run_dir = pathlib.Path(run_dir)
    items, ev = _raw_items(run_dir, claim["source"])
    if items is None:
        return _v("insufficient", claim, ev, claimed=claim["value"], recomputed=None)
    ids = [str(i.get("id")) for i in items]
    if claim["field"] == "listed":
        n = len(ids)
    elif claim["field"] == "new_to_memory":
        mem = json.loads((run_dir / "memory_before.json").read_text(encoding="utf-8"))
        n = len(set(ids) - set(mem["ids"]))
        ev += " + memory_before.json"
    else:
        return _v("insufficient", claim, f"unknown count field {claim['field']!r}",
                  claimed=claim["value"], recomputed=None)
    verdict = "supported" if n == claim["value"] else "contradicted"
    return _v(verdict, claim, ev, claimed=claim["value"], recomputed=n)


# ---------- live (fresh lookup at the source) ----------

def posting_url(source: str, pid: str) -> str:
    ats, board = source.split("-", 1)
    if ats == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{pid}"
    return f"https://api.lever.co/v0/postings/{board}/{pid}"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def http_status(url: str, timeout: float = 15) -> int:
    host = url.split("/")[2]
    if host not in ALLOWED_HOSTS or not url.startswith("https://"):
        raise PermissionError(f"check refused: {host} not allow-listed")
    req = urllib.request.Request(url, headers={"User-Agent": UA}, method="GET")
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def check_live(claim: dict, get_status=http_status) -> dict:
    """claim: {"type":"live","source":..,"id":..,"value": True|False}. 404 = gone; 200 = live; else unknown."""
    url = posting_url(claim["source"], claim["id"])
    at = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    try:
        code = get_status(url)
    except Exception as e:                                  # timeout, refused, DNS
        return _v("insufficient", claim, f"GET {url} failed: {type(e).__name__}", checked_at=at)
    observed = True if code == 200 else False if code == 404 else None
    if observed is None:
        return _v("insufficient", claim, f"GET {url} -> HTTP {code}", checked_at=at, http_status=code)
    verdict = "supported" if observed == claim["value"] else "contradicted"
    return _v(verdict, claim, f"GET {url} -> HTTP {code}", checked_at=at, http_status=code)


# ---------- claims about the posting's content ----------

def check_location(claim: dict, run_dir) -> dict:
    """claim value: a place string, e.g. "Somerville, MA". Supported if the source's location field contains
    its first component (city), case-insensitive."""
    item, ev = _raw_posting(run_dir, claim["source"], claim["id"])
    if item is None:
        return _v("insufficient", claim, ev)
    loc = _location(item)
    if not loc:
        return _v("insufficient", claim, ev + " location field empty")
    city = (claim.get("value") or "").split(",")[0].strip().lower()
    if not city:
        return _v("insufficient", claim, ev + " claim has no place")
    verdict = "supported" if city in loc.lower() else "contradicted"
    return _v(verdict, claim, f"{ev} location={loc!r}")


def check_remote(claim: dict, run_dir) -> dict:
    """claim value: True (remote) / False (not remote). Source: Lever workplaceType, else 'remote' in the
    location field. Text-only mentions do not count (they are often 'not remote')."""
    item, ev = _raw_posting(run_dir, claim["source"], claim["id"])
    if item is None:
        return _v("insufficient", claim, ev)
    wt = item.get("workplaceType")
    loc = _location(item).lower()
    if wt in ("remote", "hybrid", "onsite", "on-site"):
        src = wt == "remote"
        src_ev = f"workplaceType={wt!r}"
    elif loc:
        src = "remote" in loc
        src_ev = f"location={loc!r}"
    else:
        return _v("insufficient", claim, ev + " no workplaceType or location")
    return _v("supported" if src == claim["value"] else "contradicted", claim, f"{ev} {src_ev}")


AUTH_SENT = re.compile(r"[^.\n]*\b(sponsor\w*|visa\w*|work authori[sz]ation|authori[sz]ed to work|"
                       r"immigration|right to work)\b[^.\n]*", re.I)
NEG = re.compile(r"\b(unable to|not able to|will not|won't|cannot|can't|does not|do not|don't|not)\b"
                 r"[^.\n]{0,60}\bsponsor|\bwithout (the need for )?(visa )?sponsorship|\bno (visa )?sponsorship", re.I)
POS = re.compile(r"\b(will|can|able to|happy to|may)\s+(provide\s+|offer\s+)?sponsor|"
                 r"\bsponsorship (is )?(available|provided|offered)", re.I)


def work_auth_in_source(text: str) -> tuple[str, list[str]]:
    sents = [m.group(0).strip() for m in AUTH_SENT.finditer(text)]
    if not sents:
        return "not_stated", []
    if any(NEG.search(s) for s in sents):
        return "no_sponsorship", sents
    if any(POS.search(s) for s in sents):
        return "sponsors", sents
    return "unclear", sents


def check_work_auth(claim: dict, run_dir) -> dict:
    """claim value: "sponsors" | "no_sponsorship" | "not_stated". Optional "quote" must be verbatim."""
    item, ev = _raw_posting(run_dir, claim["source"], claim["id"])
    if item is None:
        return _v("insufficient", claim, ev)
    text = _text(item)
    src, sents = work_auth_in_source(text)
    q = (claim.get("quote") or "").strip()
    if q and re.sub(r"\s+", " ", q).lower() not in re.sub(r"\s+", " ", text).lower():
        return _v("contradicted", claim, f"{ev} quote not found verbatim in source", source_reading=src)
    if src == "unclear":
        return _v("insufficient", claim, f"{ev} source mentions it but neither grants nor denies: {sents[:2]}",
                  source_reading=src)
    verdict = "supported" if src == claim["value"] else "contradicted"
    return _v(verdict, claim, f"{ev} source={src} {sents[:2]}", source_reading=src)


MONEY = re.compile(r"\$\s?(\d{2,3}(?:,\d{3})+|\d{2,3}(?:\.\d+)?\s?[kK])")


def _money(s: str) -> int:
    s = s.replace(",", "").replace(" ", "")
    return int(float(s[:-1]) * 1000) if s[-1] in "kK" else int(s)


def check_pay(claim: dict, run_dir) -> dict:
    """claim value: {"min": int, "max": int} or None (= no pay stated)."""
    item, ev = _raw_posting(run_dir, claim["source"], claim["id"])
    if item is None:
        return _v("insufficient", claim, ev)
    amounts = sorted({_money(m) for m in MONEY.findall(_text(item))})
    val = claim.get("value")
    if not amounts:
        return _v("supported" if val is None else "contradicted", claim, f"{ev} no $ amount in source")
    if val is None:
        return _v("contradicted", claim, f"{ev} source states amounts {amounts}")
    ok = val.get("min") in amounts and val.get("max") in amounts
    return _v("supported" if ok else "contradicted", claim, f"{ev} source amounts {amounts}")


def check_recently_published(claim: dict, run_dir) -> dict:
    """claim value: "YYYY-MM-DD" the generator says the posting was first published. Source: Greenhouse
    first_published, Lever createdAt (epoch ms)."""
    item, ev = _raw_posting(run_dir, claim["source"], claim["id"])
    if item is None:
        return _v("insufficient", claim, ev)
    if item.get("first_published"):
        src = item["first_published"][:10]
        field = "first_published"
    elif item.get("createdAt"):
        src = dt.datetime.fromtimestamp(item["createdAt"] / 1000, dt.timezone.utc).date().isoformat()
        field = "createdAt"
    else:
        return _v("insufficient", claim, ev + " source has no publish date field")
    if not claim.get("value"):
        return _v("insufficient", claim, f"{ev} {field}={src}; claim gave no date")
    return _v("supported" if claim["value"][:10] == src else "contradicted", claim, f"{ev} {field}={src}")


def check_new_to_memory(claim: dict, run_dir) -> dict:
    mem = json.loads((pathlib.Path(run_dir) / "memory_before.json").read_text(encoding="utf-8"))
    if mem["version"] == 0:
        return _v("insufficient", claim, "memory_before.json version 0 (baseline): nothing can be new")
    was = str(claim["id"]) in set(mem["ids"])
    return _v("supported" if (not was) == claim["value"] else "contradicted", claim,
              f"memory_before.json v{mem['version']} {'contains' if was else 'lacks'} id")


DISPATCH = {"count": check_count_claim, "location": check_location, "remote": check_remote,
            "work_auth": check_work_auth, "pay": check_pay, "recently_published": check_recently_published,
            "new_to_memory": check_new_to_memory}


def run_check(claim: dict, run_dir, get_status=http_status) -> dict:
    if claim["type"] == "live":
        return check_live(claim, get_status)
    fn = DISPATCH.get(claim["type"])
    if fn is None:
        return _v("insufficient", claim, f"no check for claim type {claim['type']!r}")
    return fn(claim, run_dir)
