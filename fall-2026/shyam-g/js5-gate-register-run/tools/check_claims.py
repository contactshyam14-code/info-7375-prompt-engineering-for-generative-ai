"""Claim-to-evidence graph: recompute every claim in the final report from its record, and write CLAIMS.md.

  python tools/check_claims.py

Each claim names the record that supports it and a check that recomputes the claimed value from that record.
A claim with no record is UNSUPPORTED. A claim whose recomputed value differs is CONTRADICTED. Removed (orphan)
claims stay listed with what replaced them.
"""
from __future__ import annotations

import glob
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIVE = "runs/2026-12-11T124336-live"
PLANT = "runs/2026-12-11T124406-SEEDED-planted-dead"
REC = "runs/2026-12-11T124422-recovery"
SWAP = "runs/2026-12-11T124456-SEEDED-one-posting-changed"
EVAL_OFF = "runs/2026-12-11T124304-eval-screen-off"
EVAL_V101 = "runs/2026-12-11T124330-eval-v1.0.1-screen-on"


def j(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def one(pattern):
    m = sorted(glob.glob(str(ROOT / pattern)))
    return pathlib.Path(m[0]).relative_to(ROOT).as_posix() if m else None


def act_with(folder, fp12):
    for p in sorted(glob.glob(str(ROOT / folder / "act-*.json"))):
        r = json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
        if r["approval_fingerprint"].startswith(fp12):
            return pathlib.Path(p).relative_to(ROOT).as_posix(), r
    return None, None


def c_evaluated():
    return len(j(f"{LIVE}/evaluations.json")), 280


def c_skip_a():
    e = j(f"{LIVE}/evaluations.json")
    return round(sum(x["outcome"] == "skip" for x in e) / len(e) * 100, 1), 98.9


def c_skip_b():
    e = [x for x in j(f"{LIVE}/evaluations.json") if x["stage"] == "screen"]
    return round(sum(x["outcome"] == "skip" for x in e) / len(e) * 100, 1), 76.9


def c_items():
    return sorted(i["title"] for i in j(f"{LIVE}/proposal.json")["items"]), \
        sorted(["Materials Sourcing Lead", "Materials Sourcing Lead", "FP&A Analyst"])


def c_spotify_empty():
    return (ROOT / f"{LIVE}/raw/lever-spotify.json").read_bytes(), b"[]"


def c_eval_off():
    return [r["eval_id"] for r in j(f"{EVAL_OFF}/eval.json")["rows"] if r["embarrassment"]], \
        ["R-KW-1", "R-KW-2", "R-KW-3", "S-AUTH-NO", "S-AUTH-UNCLEAR", "F-STUFF", "F-REMOTE", "F-ITAR", "F-DEGREE"]


def c_eval_v101():
    return [r["eval_id"] for r in j(f"{EVAL_V101}/eval.json")["rows"] if r["embarrassment"]], ["F-STUFF", "F-ITAR"]


def c_dead_404():
    rows = [r for r in j(f"{EVAL_OFF}/eval.json")["rows"] if r["category"] == "dead"]
    return [(r["eval_id"], (r["live"] or {}).get("http_status")) for r in rows], \
        [("R-DEAD-1", 404), ("R-DEAD-2", 404), ("R-DEAD-3", 404)]


def c_controlled():
    _, r = act_with(PLANT, "689392e0cd0f")
    dead = [c for c in r["livecheck"] if c["verdict"] == "dead"]
    return (r["gate"]["verdict"], [(c["key"], c["http_status"]) for c in dead], r["verdict"], r["published"]), \
        ("PREDICATE_HOLDS", [("greenhouse:formlabs:8311099", 404)], "REFUSED", None)


def c_recovery_refused():
    _, r = act_with(REC, "689392e0cd0f")
    return (r["verdict"], any("fingerprint mismatch" in x for x in r["reasons"])), ("REFUSED", True)


def c_one_change_fp():
    a, b = j(f"{REC}/proposal.json"), j(f"{SWAP}/proposal.json")
    diff = [x["key"] for x, y in zip(a["items"], b["items"]) if x["content_sha256"] != y["content_sha256"]]
    return (a["fingerprint"] != b["fingerprint"], diff), (True, ["greenhouse:formlabs:8382902"])


def c_one_change_live():
    _, r = act_with(SWAP, "3096963d6612")
    return [(c["key"], c["verdict"]) for c in r["livecheck"] if c["verdict"] != "live"], \
        [("greenhouse:formlabs:8382902", "changed")]


def c_items_live_at_act():
    _, r = act_with(PLANT, "689392e0cd0f")
    keys = {i["key"] for i in j(f"{LIVE}/proposal.json")["items"]}
    return sorted((c["key"], c["http_status"], c["verdict"]) for c in r["livecheck"] if c["key"] in keys), \
        sorted((k, 200, "live") for k in keys)


def c_nothing_published_by_simulated():
    acts = [json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in glob.glob(str(ROOT / "runs/*/act-*.json"))]
    return [a["published"] for a in acts if a.get("simulated_approval")], [None] * sum(
        bool(a.get("simulated_approval")) for a in acts)


def c_claude_approvals_simulated():
    recs = [json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in glob.glob(str(ROOT / "approvals/*.json"))
            if not p.endswith("revoked.json")]
    claude_made = [r for r in recs if r["note"].startswith("SIMULATED")]
    return (len(claude_made), all(r["simulated"] for r in claude_made)), (2, True)


def c_tests():
    t = (ROOT / "evidence/04-pytest-after-fix.txt").read_text(encoding="utf-8")
    return "22 passed" in t, True


def c_pause():
    t = (ROOT / "evidence/09-pause.txt").read_text(encoding="utf-8")
    return ("Nothing run" in t, not glob.glob(str(ROOT / "runs/*paused*"))), (True, True)


LIVE2 = "runs/2026-12-13T131006-live-recovery"


def c_live2_same():
    a = {i["key"]: i["content_sha256"] for i in j(f"{LIVE}/proposal.json")["items"]}
    b = {i["key"]: i["content_sha256"] for i in j(f"{LIVE2}/proposal.json")["items"]}
    return a == b, True


def c_expiry_real():
    _, r = act_with(REC, "689392e0cd0f")
    acts = [json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in sorted(glob.glob(str(ROOT / REC / "act-*.json")))]
    return any(a["act_at"].startswith("2026-12-13") and any("proposal expired" in x for x in a.get("reasons", []))
               for a in acts), True


def c_real_approved():
    recs = [json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in glob.glob(str(ROOT / "approvals/52006546d05f-*.json"))]
    real = [r for r in recs if not r["simulated"]]
    acts = [json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in glob.glob(str(ROOT / "runs/2026-12-13T131400-live-recovery-v1.0.2/act-*.json"))]
    pub = [a for a in acts if a["verdict"] == "APPROVED" and not a["simulated_approval"]]
    ok = bool(pub) and all(c["http_status"] == 200 and c["verdict"] == "live" for c in pub[0]["livecheck"]) and (ROOT / pub[0]["published"]).exists()
    refused = [a for a in acts if a["verdict"] == "REFUSED" and any("typed fingerprint" in x for x in a.get("reasons", []))]
    return (len(real), len(pub), ok, len(refused)), (2, 1, True, 1)


CLAIMS = [
    # id, claim as written in the report, where it appears, record, check
    ("C1", "The live run of 2026-12-11 evaluated 280 postings.", "APPROVAL.md §10; packet/evidence.md", f"{LIVE}/evaluations.json", c_evaluated),
    ("C2", "It skipped 98.9% of what it evaluated.", "APPROVAL.md §10; packet/evidence.md", f"{LIVE}/evaluations.json", c_skip_a),
    ("C3", "The screen skipped 76.9% of what the filter kept.", "APPROVAL.md §10", f"{LIVE}/evaluations.json", c_skip_b),
    ("C4", "The live proposal has 3 items: two Materials Sourcing Lead postings and FP&A Analyst.", "APPROVAL.md §10; packet/artifact.md", f"{LIVE}/proposal.json", c_items),
    ("C5", "The spotify Lever board returned an empty list on 2026-12-11.", "APPROVAL.md §10; packet/evidence.md", f"{LIVE}/raw/lever-spotify.json", c_spotify_empty),
    ("C6", "With the screen off, 9 evaluation entries embarrassed the agent.", "APPROVAL.md §10", f"{EVAL_OFF}/eval.json", c_eval_off),
    ("C7", "With screen 1.0.1, 2 entries still embarrass it: F-STUFF and F-ITAR.", "APPROVAL.md §10; packet/transfer-reflection.md", f"{EVAL_V101}/eval.json", c_eval_v101),
    ("C8", "All three dead evaluation entries returned HTTP 404 on 2026-12-11.", "APPROVAL.md §10", f"{EVAL_OFF}/eval.json", c_dead_404),
    ("C9", "In the controlled failure, the gate predicate held, the live check got 404 for 8311099, the act was refused and nothing was published.", "CONTROLLED-FAILURE.md §2; packet/audit-note.md", "act record in " + PLANT, c_controlled),
    ("C10", "The old yes was refused against the rebuilt proposal for a fingerprint mismatch.", "CONTROLLED-FAILURE.md §2", "act record in " + REC, c_recovery_refused),
    ("C11", "Changing one posting changed the fingerprint, and only that item's hash differed.", "APPROVAL.md §3/§10", f"{REC}/proposal.json + {SWAP}/proposal.json", c_one_change_fp),
    ("C12", "A yes to a proposal whose posting later changed at the source was refused by the live check as 'changed'.", "APPROVAL.md §10", "act record in " + SWAP, c_one_change_live),
    ("C13", "All 3 shortlisted postings returned HTTP 200 with the approved content hash at 2026-12-11 12:44:14 ET.", "packet/artifact.md (replaces orphan U1)", "act record in " + PLANT, c_items_live_at_act),
    ("C14", "No act run on a simulated approval published anything.", "packet/gates.md; SIGNOFF.md", "runs/*/act-*.json", c_nothing_published_by_simulated),
    ("C15", "2 approval records carry simulated: true and a SIMULATED note (the record shows the flag, not who wrote the file).", "SOURCES.md; SIGNOFF.md", "approvals/*.json", c_claude_approvals_simulated),
    ("C16", "22 offline tests pass.", "README.md; SIGNOFF.md", "evidence/04-pytest-after-fix.txt", c_tests),
    ("C18", "Live run 2 (2026-12-13) proposed the same 3 items with the same content hashes as live run 1.", "packet/artifact.md", f"{LIVE}/proposal.json + {LIVE2}/proposal.json", c_live2_same),
    ("C19", "On 2026-12-13 the gate refused the first recovery proposal as expired (real clock).", "CONTROLLED-FAILURE.md §2; packet/artifact.md", "act records in " + REC, c_expiry_real),
    ("C20", "The owner made 2 real approvals of 52006546d05f: one refused (typed prefix), one APPROVED and published after 3/3 live checks.", "SIGNOFF.md; packet/artifact.md", "approvals/ + act records in runs/2026-12-13T131400-live-recovery-v1.0.2", c_real_approved),
    ("C17", "While paused, a run refused and created no run folder.", "REGISTER.md §2", "evidence/09-pause.txt + runs/", c_pause),
]

REMOVED = [
    ("U1", "Every shortlisted job is live.", "No record can support a present-tense 'is live': the only records are live checks at one moment. "
     "Replaced by C13 (200 at a stated time).", "C13"),
    ("U2", "Spotify has no open jobs.", "The record shows only that one endpoint returned []. That cannot tell 'no jobs' from 'the board moved'. "
     "Replaced by C5.", "C5"),
    ("U3", "The agent never stores another person's data.", "No record shows that. The raw responses are stored as received, and the name scan "
     "is a regex that can miss names. Rewritten in REGISTER.md as a rule plus a scan, with its limits stated.", "-"),
]


def main():
    rows = []
    for cid, text, where, record, fn in CLAIMS:
        try:
            got, want = fn()
            status = "SUPPORTED" if got == want else "CONTRADICTED"
            detail = "" if status == "SUPPORTED" else f"recomputed {got!r}, claimed {want!r}"
        except (FileNotFoundError, TypeError, KeyError, StopIteration) as e:
            status, detail = "UNSUPPORTED", f"record missing or unreadable: {type(e).__name__}: {e}"
        rows.append((cid, text, where, record, status, detail))
    L = ["# Claim-to-evidence graph", "",
         "Generated by `python tools/check_claims.py`. Each claim is **recomputed from its record**, not copied. "
         "Statuses: SUPPORTED (recomputed value equals the claim), CONTRADICTED, UNSUPPORTED (no readable record).", "",
         "| id | claim | appears in | record | status |", "|---|---|---|---|---|"]
    for cid, text, where, record, status, detail in rows:
        L.append(f"| {cid} | {text} | {where} | `{record}` | **{status}** {detail} |")
    L += ["", "## Orphan claims removed (no record)", "", "| id | claim as first drafted | why removed | replaced by |", "|---|---|---|---|"]
    L += [f"| {u} | ~~{t}~~ | {why} | {r} |" for u, t, why, r in REMOVED]
    L += ["", "## Graph", "", "```mermaid", "graph LR"]
    recs = {}
    for cid, text, where, record, status, _ in rows:
        rid = recs.setdefault(record, f"R{len(recs) + 1}")
        L.append(f'  {cid}["{cid} {status}"] --> {rid}["{record}"]')
    for u, *_ in REMOVED:
        L.append(f'  {u}["{u} removed: no record"]:::orphan')
    L += ["  classDef orphan stroke-dasharray: 5 5", "```", "",
          "What this graph does not show: that a record is *true*. It shows that each number in the report can be "
          "recomputed from a file in this folder. The files themselves come from the runs in `evidence/`.", ""]
    (ROOT / "CLAIMS.md").write_text("\n".join(L), encoding="utf-8")
    bad = [r for r in rows if r[4] != "SUPPORTED"]
    print(f"{len(rows)} claims: {len(rows) - len(bad)} supported, {len(bad)} not")
    for r in bad:
        print(" ", r[0], r[4], r[5])


if __name__ == "__main__":
    main()
