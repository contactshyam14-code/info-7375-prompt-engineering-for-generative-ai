"""JS5 agent CLI: propose -> review (human gate) -> act (gate + independent live check).

  python agent.py run --label live                      # live fetch of both boards, then propose
  python agent.py propose --from-raw DIR --label L      # propose from saved responses (SEEDED unless DIR is a live run's raw/)
  python agent.py review PROPOSAL                       # interactive: shows the items, asks the decision (real approval)
  python agent.py review PROPOSAL --simulated --decision approve --approver NAME   # non-interactive: always SIMULATED
  python agent.py act PROPOSAL APPROVAL [--allow-simulated]
  python agent.py eval [--no-screen]                    # the evaluation set
  python agent.py pause --by NAME   /   python agent.py resume --by NAME

The agent never applies, emails, messages or logs in. The only thing a yes lets it do is write
approved/SHORTLIST-<fp12>.md.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import shutil
import sys

from js5 import gate, livecheck, providers, proposal as prop
from js5.policy import Policy

ROOT = pathlib.Path(__file__).resolve().parent
CFG = json.loads((ROOT / "config" / "gate.json").read_text(encoding="utf-8"))
WATCHERS = json.loads((ROOT / "config" / "watchers.json").read_text(encoding="utf-8"))["watchers"]
CONSTRAINTS = ROOT / "persona" / "jordan_rivera.constraints.json"


def now() -> dt.datetime:
    return dt.datetime.now().astimezone()


def stamp() -> str:
    return now().strftime("%Y-%m-%dT%H%M%S")


def dump(path: pathlib.Path, obj) -> pathlib.Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def refuse_if_paused():
    p = gate.paused(ROOT)
    if p:
        sys.exit(f"PAUSED by owner: {p}. Nothing run. (python agent.py resume --by NAME)")


# ---------------------------------------------------------------- run / propose
def cmd_run(a):
    refuse_if_paused()
    run_dir = ROOT / "runs" / f"{stamp()}-{a.label}"
    raw_dir = run_dir / "raw"
    policy = Policy.from_file(ROOT / "config" / "policy.json", ROOT)
    timeout = json.loads((ROOT / "config" / "budgets.json").read_text())["per_watcher"]["request_timeout_seconds"]
    log = []
    for w in WATCHERS:
        url_fn, _ = providers.PROVIDERS[w["ats"]]
        url = url_fn(w["board"])
        d = policy.check_request(url, "GET")
        if not d.allowed:
            log.append(f"REFUSED {url}: {d.reason}")
            continue
        try:
            body = providers.http_get(url, timeout)
        except (providers.Transient, providers.Permanent) as e:
            log.append(f"STOPPED {url}: {e}")
            continue
        src = f"{w['ats']}-{w['board']}"
        raw_dir.mkdir(parents=True, exist_ok=True)
        (raw_dir / f"{src}.json").write_bytes(body)
        dump(raw_dir / f"{src}.meta.json", {"url": url, "http_status": 200, "fetched_at": now().isoformat(timespec="seconds"),
                                             "seeded": False, "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)})
        log.append(f"GET {url} -> 200, {len(body)} bytes")
    (run_dir / "fetch-log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log))
    write_proposal(raw_dir, run_dir, a.label, use_screen=True)


def cmd_propose(a):
    refuse_if_paused()
    raw = (ROOT / a.from_raw).resolve()
    if not raw.is_relative_to(ROOT) or raw.is_relative_to(ROOT / "private") or not raw.is_dir():
        sys.exit(f"refused: --from-raw must be a folder inside this project and not in private/ ({raw})")
    metas = [json.loads(p.read_text(encoding="utf-8")) for p in raw.glob("*.meta.json")]
    if any(m.get("seeded") or m.get("planted") for m in metas) and "SEEDED" not in a.label:
        sys.exit("raw data is SEEDED/planted: the label must contain SEEDED")
    run_dir = ROOT / "runs" / f"{stamp()}-{a.label}"
    shutil.copytree(raw, run_dir / "raw")
    (run_dir / "raw" / "COPIED-FROM.txt").write_text(f"{a.from_raw}\n", encoding="utf-8")
    write_proposal(run_dir / "raw", run_dir, a.label, use_screen=not a.no_screen)


def write_proposal(raw_dir, run_dir, label, use_screen):
    p, evals = prop.build(raw_dir, WATCHERS, label, CFG, CONSTRAINTS, use_screen=use_screen)
    dump(run_dir / "evaluations.json", evals)
    path = dump(run_dir / "proposal.json", p)
    print(render_proposal(p, path))
    (run_dir / "PROPOSAL.md").write_text(render_proposal(p, path), encoding="utf-8")
    if p["escalated"]:
        esc = ROOT / "escalations" / f"{p['fingerprint'][:12]}.md"
        esc.parent.mkdir(exist_ok=True)
        esc.write_text(render_escalations(p), encoding="utf-8")
        print(f"escalations written: {esc.relative_to(ROOT)}")


def render_proposal(p, path) -> str:
    c = p["counts"]
    L = [f"# Proposal {p['fingerprint'][:12]} ({p['label']})", "",
         f"- file: `{pathlib.Path(path).relative_to(ROOT).as_posix()}`",
         f"- fingerprint: `{p['fingerprint']}`",
         f"- created {p['created_at']}; **expires {p['expires_at']}**",
         "- scope: " + "; ".join(f"{b['ats']}/{b['board']} fetched {b['fetched_at']}"
                                 + (" **SEEDED**" if b['seeded'] else "") + (" **PLANTED**" if b.get('planted') else "")
                                 for b in p["scope"]["boards"]),
         *[f"- **WARNING** {b['ats']}/{b['board']}: {b['warning']}" for b in p["scope"]["boards"] if b.get("warning")],
         f"- filter {p['scope']['filter_version']}, screen {p['scope']['screen_version']}",
         f"- counts: evaluated {c['evaluated']}, skipped {c['skipped']} (filter {c['skipped_by_filter']}, screen "
         f"{c['skipped_by_screen']}), escalated {c['escalated']}, candidates {c['candidates']}, "
         f"in this review {c['in_this_review']}, deferred {c['deferred_attention_budget']}",
         f"- skip rate: {c['skip_rate_all']} of all evaluated; screen skipped {c['screen_skip_rate_of_filter_kept']} "
         f"of what the filter kept", "", "## Items in this review (a yes covers only these)", ""]
    for i, it in enumerate(p["items"], 1):
        L += [f"{i}. **{it['title']}** ({it['location']}), score {it['score']}, `{it['key']}`",
              f"   {it['url']}", f"   notes: {', '.join(it['notes']) or '-'}; content sha256 {it['content_sha256'][:12]}"]
    if not p["items"]:
        L.append("_none_")
    L += ["", "## Deferred (not covered by a yes)", ""]
    L += [f"- {d['title']} ({d['location']}) `{d['key']}`: {d['reason']}" for d in p["deferred"]] or ["_none_"]
    L += ["", "## Escalated (needs someone else; never approvable here)", ""]
    L += [f"- {d['title']} ({d['location']}) `{d['key']}`: {d['reason']}" for d in p["escalated"]] or ["_none_"]
    return "\n".join(L) + "\n"


def render_escalations(p) -> str:
    L = [f"# Escalations from proposal {p['fingerprint'][:12]}", "",
         f"To: {CFG['escalate_to']['work_authorization_unclear']}. The agent cannot send this; a person must.", ""]
    for d in p["escalated"]:
        L += [f"## {d['title']} ({d['location']})", f"- `{d['key']}` {d['url']}", f"- question: {d['question']}", ""]
    return "\n".join(L)


# ---------------------------------------------------------------- review (the human gate)
def cmd_review(a):
    refuse_if_paused()
    ppath = pathlib.Path(a.proposal)
    p = json.loads(ppath.read_text(encoding="utf-8"))
    n = CFG["fingerprint_prefix_to_type"]
    interactive = sys.stdin.isatty() and not a.simulated
    print(render_proposal(p, ppath.resolve()))
    if interactive:
        decision = input("Decision [approve/refuse/defer/escalate]: ").strip().lower()
        approver = input("Your full name: ").strip()
        typed = input(f"Type the first {n} characters of the fingerprint: ").strip()
        approved = []
        if decision == "approve":
            for it in p["items"]:
                if input(f"  approve '{it['title']}' ({it['location']})? [y/n]: ").strip().lower() == "y":
                    approved.append(it["key"])
        note = input("Note (why): ").strip()
        simulated = False
    else:
        if not a.simulated:
            sys.exit("no terminal: a non-interactive review must be marked --simulated")
        decision, approver, note = a.decision, a.approver, a.note or "SIMULATED approval for a test or demo"
        typed = a.typed if a.typed is not None else p["fingerprint"][:n]
        approved = a.items.split(",") if a.items else [i["key"] for i in p["items"]]
        simulated = True
    rec = gate.make_approval(p, approver, decision, typed, approved, note, simulated)
    out = dump(ROOT / "approvals" / f"{rec['fingerprint'][:12]}-{stamp()}{'-SIMULATED' if simulated else ''}.json", rec)
    print(f"approval record: {out.relative_to(ROOT).as_posix()} (decision={decision}, simulated={simulated})")


# ---------------------------------------------------------------- act
def cmd_act(a):
    ppath, apath = pathlib.Path(a.proposal).resolve(), pathlib.Path(a.approval).resolve()
    p = json.loads(ppath.read_text(encoding="utf-8"))
    ap = json.loads(apath.read_text(encoding="utf-8"))
    g = gate.evaluate(p, ap, CFG, ROOT, allow_simulated=a.allow_simulated)
    record = {"act_at": now().isoformat(timespec="seconds"), "proposal": ppath.relative_to(ROOT).as_posix(),
              "approval": apath.relative_to(ROOT).as_posix(), "proposal_fingerprint_now": prop.fingerprint(p),
              "approval_fingerprint": ap["fingerprint"], "simulated_approval": ap.get("simulated"),
              "gate": g, "livecheck": [], "verdict": None, "published": None}
    if g["verdict"] == "PREDICATE_HOLDS":
        items = {i["key"]: i for i in p["items"]}
        if len(ap["approved_items"]) > CFG["max_act_live_checks"]:
            record["verdict"] = "DEFERRED"
            record["reasons"] = [f"{len(ap['approved_items'])} approved items but max_act_live_checks is "
                                 f"{CFG['max_act_live_checks']}: every item must be checked, so nothing is published"]
            bad = None
        else:
            record["livecheck"] = [livecheck.check_item(k, items[k]["content_sha256"]) for k in ap["approved_items"]]
            bad = [c for c in record["livecheck"] if c["verdict"] != "live"]
        if bad is None:
            pass
        elif any(c["verdict"] in ("dead", "changed") for c in bad):
            record["verdict"] = "REFUSED"
            record["reasons"] = [f"{c['verdict']}: {c['key']} ({c['why']})" for c in bad] + [
                "an approval is a yes to postings that were open as approved; nothing published. "
                "Recovery: build a new proposal (new fingerprint) and review it again."]
        elif bad:
            record["verdict"] = "DEFERRED"
            record["reasons"] = [f"unknown: {c['key']} ({c['why']})" for c in bad]
        else:
            record["verdict"] = "APPROVED"
            record["published"] = publish(p, ap, record).relative_to(ROOT).as_posix()
    else:
        record["verdict"], record["reasons"] = g["verdict"], g["reasons"]
    out = dump(ppath.parent / f"act-{stamp()}.json", record)
    print(json.dumps({k: record[k] for k in ("verdict", "reasons", "published") if k in record}, indent=1))
    for c in record["livecheck"]:
        print(f"  livecheck {c['verdict']:8} HTTP {c['http_status']} {c['key']}")
    print(f"act record: {out.relative_to(ROOT).as_posix()}")


def publish(p, ap, record) -> pathlib.Path:
    fp12 = p["fingerprint"][:12]
    sim = ap.get("simulated")
    lc = {c["key"]: c for c in record["livecheck"]}
    L = [f"# Shortlist for Jordan Rivera (fictional), proposal {fp12}" + (" (SIMULATED APPROVAL)" if sim else ""), "",
         f"- approved by {ap['approver']} at {ap['decided_at']}" + (" (SIMULATED)" if sim else ""),
         f"- valid until {p['expires_at']}; live-checked at {record['act_at']}",
         "- this list is for a person to read. The agent applies to nothing and contacts no one.", ""]
    for k in ap["approved_items"]:
        it = next(i for i in p["items"] if i["key"] == k)
        L += [f"## {it['title']} ({it['location']})", f"- {it['url']}",
              f"- live check: HTTP {lc[k]['http_status']} at {lc[k]['checked_at']}, content unchanged since proposal",
              f"- notes: {', '.join(it['notes']) or '-'}", ""]
    when = ap["decided_at"][:19].replace(":", "")
    out = ROOT / "approved" / f"SHORTLIST-{fp12}-{when}{'-SIMULATED' if sim else ''}.md"
    out.parent.mkdir(exist_ok=True)
    with open(out, "x", encoding="utf-8") as f:          # never overwrite an earlier shortlist (review finding 9)
        f.write("\n".join(L))
    return out


# ---------------------------------------------------------------- pause
def cmd_pause(a):
    if a.by not in CFG["pausers"]:
        sys.exit(f"{a.by!r} is not in config/gate.json pausers")
    (ROOT / "PAUSE").write_text(f"paused by {a.by} at {now().isoformat(timespec='seconds')}\n", encoding="utf-8")
    print("paused")


def cmd_resume(a):
    if a.by not in CFG["pausers"]:
        sys.exit(f"{a.by!r} is not in config/gate.json pausers")
    (ROOT / "PAUSE").unlink(missing_ok=True)
    print("resumed")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run"); r.add_argument("--label", required=True); r.set_defaults(f=cmd_run)
    r = sp.add_parser("propose"); r.add_argument("--from-raw", required=True); r.add_argument("--label", required=True)
    r.add_argument("--no-screen", action="store_true"); r.set_defaults(f=cmd_propose)
    r = sp.add_parser("review"); r.add_argument("proposal"); r.add_argument("--simulated", action="store_true")
    r.add_argument("--decision", default="approve", choices=gate.DECISIONS); r.add_argument("--approver", default="SIMULATED")
    r.add_argument("--typed"); r.add_argument("--items"); r.add_argument("--note"); r.set_defaults(f=cmd_review)
    r = sp.add_parser("act"); r.add_argument("proposal"); r.add_argument("approval")
    r.add_argument("--allow-simulated", action="store_true"); r.set_defaults(f=cmd_act)
    r = sp.add_parser("eval"); r.add_argument("--no-screen", action="store_true"); r.add_argument("--label", default="eval")
    r.set_defaults(f=lambda a: __import__("evalset.run_eval", fromlist=["main"]).main(a))
    r = sp.add_parser("pause"); r.add_argument("--by", required=True); r.set_defaults(f=cmd_pause)
    r = sp.add_parser("resume"); r.add_argument("--by", required=True); r.set_defaults(f=cmd_resume)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
