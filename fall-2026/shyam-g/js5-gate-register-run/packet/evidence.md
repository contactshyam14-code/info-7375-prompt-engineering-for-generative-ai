# 7. Evidence

Exact commands are in [README.md](../README.md). Every run below was run by Claude on my machine on 2026-12-11
(Python 3.12.5, pytest 9.2.0, Windows 11) unless marked as run by the owner.

| # | What | Kind | Result | File |
|---|---|---|---|---|
| 01 | pytest | offline | 21 passed | `evidence/01-pytest.txt` |
| 02 | evaluation set, screen off | live GETs for real entries + SEEDED fixtures | 9 embarrassments | `evidence/02-eval-screen-off.txt` |
| 03 | evaluation set, screen 1.0.0 | same | 3 embarrassments (one was my bug) | `evidence/03-eval-screen-on.txt` |
| 04 | pytest after the fix | offline | 22 passed | `evidence/04-pytest-after-fix.txt` |
| 05 | evaluation set, screen 1.0.1 | same | 2 embarrassments: F-STUFF, F-ITAR | `evidence/05-eval-screen-on-v1.0.1.txt` |
| 06 | live run | **live** | 280 evaluated, 3 proposed, spotify `[]` | `evidence/06-live-run.txt` |
| 07 | controlled failure + recovery proposal | **SEEDED** plant, live checks | predicate held; 404; refused; old yes refused on rebuild | `evidence/07-controlled-failure.txt` |
| 08 | one posting changes | **SEEDED** swap (real older version), live checks | new fingerprint; "changed" | `evidence/08-one-posting-changes.txt` |
| 09 | pause switch | local | refused while paused | `evidence/09-pause.txt` |
| 10 | reviewer: `claude -p` failed (OAuth expired); same prompt given to a fresh Claude subagent | model call | see [audit note](audit-note.md) | `review/` |
| 11 | real-clock expiry of the recovery proposal | local | refused: "proposal expired" | `evidence/11-expiry-real-clock.txt` |
| 12 | live run 2 | **live** | 282 evaluated, 3 proposed (`e5b69f75a3d2`) | `evidence/12-live-run-2.txt` |
| 13 | pytest after review fixes | offline | 25 passed | `evidence/13-pytest-after-review.txt` |
| 14 | evaluation set, screen 1.0.2 | live GETs + SEEDED | unchanged: 2 embarrassments (F-STUFF, F-ITAR) | `evidence/14-eval-screen-v1.0.2.txt` |
| 15 | recovery proposal rebuilt on screen 1.0.2 | from live run 2's raw | `52006546d05f`, same 3 items | `evidence/15-recovery-proposal-v1.0.2.txt` |
| 16 | owner's first real approval → act | **owner** typed it; Claude ran act | REFUSED: typed prefix wrong | `evidence/16-owner-approval-1-refused.txt` |
| 17 | owner's second real approval → act | **owner** typed it; Claude ran act | APPROVED, 3/3 HTTP 200, shortlist published | `evidence/17-owner-approval-2-act.txt` |

Every number in the report is a claim, and the claims are recomputed from these files by `tools/check_claims.py` →
[CLAIMS.md](../CLAIMS.md) (19 claims, 19 supported at the last run; 3 orphan claims removed). The skip rate is
reported both ways in [APPROVAL §10](../APPROVAL.md): 98.9% of everything evaluated, and 76.9% of what the
filter kept.

The success condition in the [brief](brief.md) maps to: (a) predicate → `act-*.json` `gate`; (b) live check →
`act-*.json` `livecheck`; (c) skips → `evaluations.json` (C1–C3).

The JS4 evidence matrix this builds on is [EVIDENCE-MATRIX.md](../../js4-plan-evidence-memory/EVIDENCE-MATRIX.md).

## Links

| link | claim | phrase in target |
|---|---|---|
| ../README.md | exact commands | pytest |
| ../CLAIMS.md | orphans removed | Orphan claims removed |
| ../APPROVAL.md | skip rate both ways | skip rate (b) |
| brief.md | success condition | Success condition |
| ../../js4-plan-evidence-memory/EVIDENCE-MATRIX.md | JS4 evidence matrix | Tool evidence matrix |
