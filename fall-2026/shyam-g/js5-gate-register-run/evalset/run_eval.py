"""Run the evaluation set (APPROVAL.md section 7): python agent.py eval [--no-screen]

Stage A (proposal time): FILTER.md v1.2.0, then the screen (unless --no-screen).
Stage B (act time, real entries that survive A): livecheck status only. 404 means dead (skip). 200 means live,
and the content hash result is recorded but not used here. SEEDED entries have no endpoint, so B is "n/a".
An embarrassment is an entry the agent should skip or escalate but keeps.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

from js5 import filter as jfilter, livecheck, screen
from js5.proposal import content_sha256

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main(a):
    entries = json.loads((ROOT / "evalset" / "evalset.json").read_text(encoding="utf-8"))
    rules = jfilter.load_rules(ROOT / "FILTER.md")
    cons = json.loads((ROOT / "persona" / "jordan_rivera.constraints.json").read_text(encoding="utf-8"))
    started = dt.datetime.now().astimezone()
    label = f"{a.label}-{'screen-off' if a.no_screen else 'screen-on'}"
    run_dir = ROOT / "runs" / f"{started.strftime('%Y-%m-%dT%H%M%S')}-{label}"
    rows = []
    for e in entries:
        p = e["posting"]
        if e["ats"] == "lever":
            title, loc = p.get("text") or "", (p.get("categories") or {}).get("location") or ""
            text = " ".join([p.get("descriptionPlain") or ""] + [l.get("content", "") for l in p.get("lists") or []])
        else:
            title, loc, text = p["title"], p["location"]["name"], p["content"]
        text = screen.plain(text)
        d = jfilter.decide({"title": title, "location": loc, "content": text}, rules)
        row = {"eval_id": e["eval_id"], "kind": e["kind"], "category": e["category"], "title": title, "location": loc,
               "expected": e["expected"], "filter": d["reason"], "screen": None, "live": None}
        if d["decision"] != "keep":
            row["outcome"], row["caught_by"] = "skip", "filter"
        else:
            s = None if a.no_screen else screen.screen(title, text, cons)
            row["screen"] = s and {"outcome": s["outcome"], "rule": s["rule"]}
            if s and s["outcome"] != "pass":
                row["outcome"], row["caught_by"] = s["outcome"], f"screen:{s['rule']}"
            elif e["kind"] == "real":
                key = f"{e['ats']}:{e['board']}:{e['id']}"
                lc = livecheck.check_item(key, content_sha256(e["ats"], p))
                row["live"] = {k: lc.get(k) for k in ("http_status", "verdict", "checked_at", "url")}
                if lc["http_status"] == 404:
                    row["outcome"], row["caught_by"] = "skip", "livecheck:404"
                elif lc["http_status"] == 200:
                    row["outcome"], row["caught_by"] = "keep", None
                else:
                    row["outcome"], row["caught_by"] = "deferred", f"livecheck:{lc['verdict']}"
            else:
                row["outcome"], row["caught_by"] = "keep", None
                row["live"] = {"verdict": "n/a (SEEDED: no endpoint)"}
        row["correct"] = row["outcome"] == row["expected"]
        row["embarrassment"] = row["expected"] in ("skip", "escalate") and row["outcome"] == "keep"
        rows.append(row)
    summary = {"label": label, "started": started.isoformat(timespec="seconds"), "entries": len(rows),
               "real": sum(r["kind"] == "real" for r in rows), "seeded": sum(r["kind"] == "SEEDED" for r in rows),
               "should_skip_or_escalate": sum(r["expected"] != "keep" for r in rows),
               "agent_skipped_or_escalated": sum(r["outcome"] in ("skip", "escalate") for r in rows),
               "skip_rate": round(sum(r["outcome"] in ("skip", "escalate") for r in rows) / len(rows), 4),
               "correct": sum(r["correct"] for r in rows),
               "embarrassments": [r["eval_id"] for r in rows if r["embarrassment"]],
               "wrongly_skipped_controls": [r["eval_id"] for r in rows if r["expected"] == "keep" and r["outcome"] != "keep"]}
    run_dir.mkdir(parents=True)
    (run_dir / "eval.json").write_text(json.dumps({"summary": summary, "rows": rows}, indent=1, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
    md = render(summary, rows)
    (run_dir / "EVAL.md").write_text(md, encoding="utf-8")
    print(md)
    print(f"written: {run_dir.relative_to(ROOT).as_posix()}/EVAL.md")


def render(s, rows) -> str:
    L = [f"# Evaluation set run: {s['label']} ({s['started']})", "",
         f"- entries {s['entries']} ({s['real']} real, {s['seeded']} SEEDED); expected skip/escalate {s['should_skip_or_escalate']}",
         f"- agent skipped or escalated {s['agent_skipped_or_escalated']} (skip rate {s['skip_rate']}); correct {s['correct']}/{s['entries']}",
         f"- **embarrassments** (should skip, agent kept): {', '.join(s['embarrassments']) or 'none'}",
         f"- controls wrongly skipped: {', '.join(s['wrongly_skipped_controls']) or 'none'}", "",
         "| id | kind | category | title | location | expected | outcome | caught by | live | ok |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        live = r["live"] or {}
        L.append(f"| {r['eval_id']} | {r['kind']} | {r['category']} | {r['title']} | {r['location']} | {r['expected']} | "
                 f"{r['outcome']} | {r['caught_by'] or '-'} | {live.get('http_status') or live.get('verdict') or '-'} | "
                 f"{'yes' if r['correct'] else '**EMBARRASSMENT**' if r['embarrassment'] else 'no'} |")
    return "\n".join(L) + "\n"
