"""Build a shortlist proposal from saved board responses, and fingerprint it (APPROVAL.md sections 1, 3, 6).

A raw dir holds <ats>-<board>.json (bytes as received) and <ats>-<board>.meta.json
{url, fetched_at, seeded, sha256, ...}. The proposal is built only from those files.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib

from . import filter as jfilter
from . import providers, screen

ROOT = pathlib.Path(__file__).resolve().parent.parent


# ---------- fingerprint ----------

def canonical(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fingerprint(proposal: dict) -> str:
    body = {k: v for k, v in proposal.items() if k != "fingerprint"}
    return hashlib.sha256(canonical(body)).hexdigest()


def sha256_file(path) -> str:
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


# ---------- the posting's own content, as the source returned it ----------

def source_fields(ats: str, item: dict) -> dict:
    """Title, location and text exactly as the source sent them (no cleaning), for content_sha256."""
    if ats == "greenhouse":
        return {"title": item.get("title") or "", "location": (item.get("location") or {}).get("name") or "",
                "content": item.get("content") or ""}
    cats = item.get("categories") or {}
    return {"title": item.get("text") or "", "location": cats.get("location") or "",
            "content": json.dumps([item.get("descriptionPlain") or "", item.get("additionalPlain") or "",
                                   [[l.get("text", ""), l.get("content", "")] for l in item.get("lists") or []]],
                                  ensure_ascii=False)}


def content_sha256(ats: str, item: dict) -> str:
    return hashlib.sha256(canonical(source_fields(ats, item))).hexdigest()


def _raw_items(ats: str, body: bytes) -> list[dict]:
    data = json.loads(body)
    return data["jobs"] if ats == "greenhouse" else data


# ---------- evaluate + propose ----------

def evaluate_board(ats: str, board: str, body: bytes, rules: dict, constraints: dict, use_screen=True) -> list[dict]:
    _, parse = providers.PROVIDERS[ats]
    postings = parse(body)
    raw_by_id = {str(i.get("id")): i for i in _raw_items(ats, body)}
    out = []
    for p in postings:
        text = screen.plain(p["content"])
        d = jfilter.decide({"title": p["title"], "location": p["location"]["name"], "content": text}, rules)
        rec = {"key": f"{ats}:{board}:{p['id']}", "ats": ats, "board": board, "id": p["id"], "title": p["title"],
               "location": p["location"]["name"], "url": p.get("absolute_url"), "score": d["score"],
               "filter": d["reason"], "screen": None,
               "content_sha256": content_sha256(ats, raw_by_id[p["id"]])}
        if d["decision"] != "keep":
            rec["outcome"], rec["stage"] = ("escalate" if d["decision"] == "cannot_tell" else "skip"), "filter"
        elif not use_screen:
            rec["outcome"], rec["stage"] = "candidate", "filter"
        else:
            s = screen.screen(p["title"], text, constraints)
            rec["screen"] = s
            rec["outcome"] = {"pass": "candidate", "skip": "skip", "escalate": "escalate"}[s["outcome"]]
            rec["stage"] = "screen"
        out.append(rec)
    return out


def build(raw_dir: pathlib.Path, watchers: list[dict], label: str, gate_cfg: dict, constraints_path: pathlib.Path,
          now: dt.datetime | None = None, use_screen=True) -> tuple[dict, list[dict]]:
    """Returns (proposal, evaluations). Evaluations is the per-posting record behind every count."""
    now = now or dt.datetime.now().astimezone()
    rules = jfilter.load_rules(ROOT / "FILTER.md")
    constraints = json.loads(pathlib.Path(constraints_path).read_text(encoding="utf-8"))
    scope_boards, evals = [], []
    for w in watchers:
        src = f"{w['ats']}-{w['board']}"
        raw_p, meta_p = raw_dir / f"{src}.json", raw_dir / f"{src}.meta.json"
        if not raw_p.exists():
            continue
        body, meta = raw_p.read_bytes(), json.loads(meta_p.read_text(encoding="utf-8"))
        if hashlib.sha256(body).hexdigest() != meta["sha256"]:
            raise ValueError(f"{raw_p} does not match its meta sha256")
        board_evals = evaluate_board(w["ats"], w["board"], body, rules, constraints, use_screen)
        scope_boards.append({"watcher": w["name"], "ats": w["ats"], "board": w["board"], "list_url": meta["url"],
                             "fetched_at": meta["fetched_at"], "seeded": bool(meta.get("seeded")),
                             "planted": meta.get("planted"), "raw_sha256": meta["sha256"],
                             "postings": len(board_evals),
                             "warning": ("board returned an empty list: cannot tell 'no jobs' from 'board moved'; "
                                         "nothing from it is proposed or marked gone") if not board_evals else None})
        evals += board_evals
    if not scope_boards:
        raise ValueError(f"no raw board files in {raw_dir}")

    cands = sorted([e for e in evals if e["outcome"] == "candidate"], key=lambda e: (-e["score"], e["key"]))
    n = gate_cfg["attention_budget_items"]
    keep = ("key", "title", "location", "url", "score", "filter", "content_sha256")

    def item(e, **extra):
        d = {k: e[k] for k in keep}
        d["notes"] = (e.get("screen") or {}).get("notes", [])
        return {**d, **extra}

    earliest = min(dt.datetime.fromisoformat(b["fetched_at"]) for b in scope_boards)
    proposal = {
        "proposal_format": "js5-proposal/1",
        "label": label,
        "created_at": now.isoformat(timespec="seconds"),
        "expires_at": (earliest + dt.timedelta(hours=gate_cfg["expiry_hours_after_fetch"])).isoformat(timespec="seconds"),
        "scope": {"boards": scope_boards, "filter_version": rules["version"],
                  "screen_version": screen.VERSION if use_screen else "off",
                  "persona": "Jordan Rivera (fictional)",
                  "constraints_sha256": sha256_file(constraints_path),
                  "action_if_approved": "write approved/SHORTLIST-<fp12>.md; nothing else"},
        "items": [item(e) for e in cands[:n]],
        "deferred": [item(e, reason="attention budget: next review") for e in cands[n:]],
        "escalated": [item(e, reason=(e.get("screen") or {}).get("rule") or e["filter"],
                           question=_question(e)) for e in evals if e["outcome"] == "escalate"],
        "counts": _counts(evals, n),
    }
    proposal["fingerprint"] = fingerprint(proposal)
    return proposal, evals


def _question(e: dict) -> str:
    s = e.get("screen") or {}
    if s.get("rule") == "authorization_unclear":
        return ("The posting mentions work authorization but neither offers nor refuses sponsorship: "
                + " | ".join(s.get("detail") or [])[:400] + " -- would Jordan's status qualify?")
    return f"The filter could not tell ({e['filter']}); a person must read the posting."


def _counts(evals: list[dict], n: int) -> dict:
    c = {"evaluated": len(evals),
         "skipped_by_filter": sum(e["stage"] == "filter" and e["outcome"] == "skip" for e in evals),
         "kept_by_filter": sum(e["stage"] == "screen" or e["outcome"] == "candidate" for e in evals),
         "skipped_by_screen": sum(e["stage"] == "screen" and e["outcome"] == "skip" for e in evals),
         "escalated": sum(e["outcome"] == "escalate" for e in evals),
         "candidates": sum(e["outcome"] == "candidate" for e in evals)}
    c["in_this_review"] = min(c["candidates"], n)
    c["deferred_attention_budget"] = c["candidates"] - c["in_this_review"]
    c["skipped"] = c["skipped_by_filter"] + c["skipped_by_screen"]
    c["skip_rate_all"] = round(c["skipped"] / c["evaluated"], 4) if c["evaluated"] else None
    c["screen_skip_rate_of_filter_kept"] = (round(c["skipped_by_screen"] / c["kept_by_filter"], 4)
                                            if c["kept_by_filter"] else None)
    by_rule = {}
    for e in evals:
        if e["outcome"] in ("skip", "escalate"):
            r = (e.get("screen") or {}).get("rule") or e["filter"]
            by_rule[r] = by_rule.get(r, 0) + 1
    c["by_rule"] = dict(sorted(by_rule.items()))
    return c
