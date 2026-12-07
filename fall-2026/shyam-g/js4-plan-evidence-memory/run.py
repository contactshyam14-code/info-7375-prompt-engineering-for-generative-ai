"""Run both watchers (two threads, one process) against ONE shared state file and ONE notes file.

  python run.py --label live                      # day 2: real fetch today
  python run.py --seeded-day1 --label SEEDED-day1-2026-11-10   # day 1: JS2's saved 2026-11-10 responses
  python run.py --label live-interleave --interleave           # premortem trigger: both read, then both write
  python run.py ... --no-claude                   # skip S7 (the report says "not run")
  python run.py ... --state DIR                   # use another state/notes folder (default: .)

Writes runs/<timestamp>-<label>/{W-A,W-B}/..., REPORT.md, and updates state/seen.json, notes/NOTES.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import threading

from js4 import notes
from js4.memory import VersionedStore
from js4.policy import Policy
from js4.watcher import Watcher

ROOT = pathlib.Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--seeded-day1", action="store_true")
    ap.add_argument("--interleave", action="store_true")
    ap.add_argument("--no-claude", action="store_true")
    ap.add_argument("--state", default=".")
    ap.add_argument("--seeded-dir", help="SEEDED run from <dir>/<ats>-<board>.json instead of day-1 files; "
                    "watchers without a file there are skipped")
    a = ap.parse_args()
    if a.seeded_dir:
        a.seeded_day1 = True
    if a.seeded_day1 and "SEEDED" not in a.label:
        raise SystemExit("a seeded run must have SEEDED in its label")

    started = dt.datetime.now().astimezone()
    run_name = f"{started.strftime('%Y-%m-%dT%H%M%S')}-{a.label}"
    run_dir = ROOT / "runs" / run_name
    run_dir.mkdir(parents=True)
    sroot = (ROOT / a.state).resolve()
    state = VersionedStore(sroot / "state" / "seen.json", default={"postings": {}})
    nstore = notes.notes_store(sroot / "notes" / "NOTES.json")
    cfg = json.loads((ROOT / "config" / "watchers.json").read_text())
    budgets = json.loads((ROOT / "config" / "budgets.json").read_text())["per_watcher"]
    policy = Policy.from_file(ROOT / "config" / "policy.json", ROOT)

    barrier = threading.Barrier(2) if a.interleave else None
    trace, lock = [], threading.Lock()

    def after_read(writer, version):
        with lock:
            trace.append(f"{dt.datetime.now().astimezone().isoformat(timespec='milliseconds')} {writer} read v{version}")
        if barrier:
            barrier.wait(30)        # premortem trigger: nobody writes until both have read

    reports = {}

    def go(spec):
        w = Watcher(spec, run_dir, run_name, state, nstore, budgets, policy, seeded=a.seeded_day1,
                    seeded_fetched_at=cfg["seeded_day1_fetched_at"], use_claude=not a.no_claude,
                    live_checks=not a.seeded_day1, after_read=after_read,
                    raw_override=seeded_path(spec))
        try:
            reports[spec["name"]] = w.run()
        except Exception as e:                      # record, never hide
            reports[spec["name"]] = {"watcher": spec["name"], "crash": f"{type(e).__name__}: {e}"}

    def seeded_path(spec):
        if a.seeded_dir:
            return ROOT / a.seeded_dir / f"{spec['ats']}-{spec['board']}.json"
        return ROOT / spec["seeded_day1"] if a.seeded_day1 else None

    specs = [s for s in cfg["watchers"] if not a.seeded_dir or seeded_path(s).exists()]
    if a.interleave and len(specs) != 2:
        raise SystemExit("--interleave needs both watchers")
    threads = [threading.Thread(target=go, args=(s,)) for s in specs]
    [t.start() for t in threads]
    [t.join() for t in threads]

    (run_dir / "interleave-trace.txt").write_text("\n".join(trace) + "\n", encoding="utf-8")
    md = render(run_name, a, started, reports, state, nstore, trace)
    (run_dir / "REPORT.md").write_text(md, encoding="utf-8")
    (sroot / "notes").mkdir(parents=True, exist_ok=True)
    (sroot / "notes" / "NOTES.md").write_text(notes.render_markdown(nstore.read()[1]), encoding="utf-8")
    print(md)


def render(run_name, a, started, reports, state, nstore, trace) -> str:
    sv, sdata = state.read()
    nv, ndata = nstore.read()
    L = [f"# Run {run_name}", "",
         f"- started: {started.isoformat(timespec='seconds')}",
         f"- kind: {('SEEDED fixture from ' + a.seeded_dir + ' (fabricated test input; no network)') if a.seeded_dir else 'SEEDED (saved 2026-11-10 responses from JS2; no network)' if a.seeded_day1 else 'live fetch'}"
         + (" + INTERLEAVE trigger" if a.interleave else ""),
         f"- Claude (S7): {'not run (--no-claude)' if a.no_claude else 'claude -p, tool-less'}",
         f"- state/seen.json now v{sv} ({len(sdata.get('postings', {}))} postings); notes now v{nv} "
         f"({len(ndata.get('entries', []))} entries)", ""]
    for name, r in sorted(reports.items()):
        L.append(f"## {name} ({r.get('source', '?')})")
        if "crash" in r:
            L += [f"- CRASH: {r['crash']}", ""]
            continue
        res = r.get("result") or {}
        L.append(f"- memory version read: v{r.get('memory_version_read')}")
        L.append(f"- summary (claims, checked below): `{json.dumps(res.get('summary'))}`")
        L.append(f"- diff sizes: `{json.dumps(res.get('diff_sizes'))}`")
        mw, nw = r.get("memory_write") or {}, r.get("notes_write") or {}
        L.append(f"- memory write: {mw.get('attempts')}")
        L.append(f"- notes write: {nw.get('attempts')}")
        L.append(f"- budget used: {r.get('budget_used')}")
        for k in ("stops", "refusals", "not_run"):
            for x in r.get(k, []):
                L.append(f"- {x}")
        counts = {}
        for c in res.get("checks", []):
            key = (c["claim"]["type"], c["verdict"])
            counts[key] = counts.get(key, 0) + 1
        if counts:
            L.append("- checks (claim type, verdict: n): " + "; ".join(f"{t} {v}: {n}" for (t, v), n in sorted(counts.items())))
        for c in res.get("checks", []):
            if c["verdict"] != "supported":
                cl = c["claim"]
                L.append(f"  - {c['verdict'].upper()}: {cl['type']} id={cl.get('id', '-')} "
                         f"claimed={json.dumps(cl.get('value'))} :: {c['evidence'][:160]}")
        L.append("")
    if trace:
        L += ["## Interleave trace (S9/S10 reads)", "```", *trace, "```", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
