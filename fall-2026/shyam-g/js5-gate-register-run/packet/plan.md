# 4. Plan

JS5 adds one stage to the JS4 pipeline: the gate. The JS4 plan (steps S0–S11, dependency graph, budgets, stop
conditions) is [PLAN.md](../../js4-plan-evidence-memory/PLAN.md), and it is not repeated here. JS5's steps:

| # | Step | Produces (evidence) | Depends on | Stop / replan trigger |
|---|---|---|---|---|
| G0 | write [APPROVAL.md](../APPROVAL.md) and the failure prediction ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md)) | commit 62c2cc4, before any gate code | owner's 4 decisions | n/a |
| G1 | code + offline tests | `evidence/01` (21 passed), `evidence/04` (22), `evidence/13` (25, after review) | G0 | a failing test stops the runs |
| G2 | evaluation set, screen off then on | `evidence/02`, `03`, `05` | G1 | an embarrassment caused by a bug → fix + regression test + re-run (happened: screen 1.0.1) |
| G3 | live run: fetch both boards, filter, screen, propose | `runs/2026-12-11T124336-live/` | G1 | a board error or an empty list → warning in the proposal, nothing proposed from it (happened: spotify) |
| G4 | controlled failure (SEEDED plant), act, recovery proposal | `evidence/07` | G3 | prediction wrong → record it, do not re-run until it passes |
| G5 | **owner** reviews the recovery proposal and acts | `approvals/*` (not simulated), `approved/SHORTLIST-*.md` | G4 | expiry → a new live run is required (happened: the first recovery proposal expired 2026-12-13 12:43; live run 2 at 13:10) |
| G6 | claim graph, packet links, reviewer audit | [CLAIMS.md](../CLAIMS.md), `tools/check_links.py`, [audit-note](audit-note.md) | G2–G4 | an unsupported or contradicted claim → fix the claim, not the record (happened: C15) |
| G7 | **owner**: decision, sign-off, FRICTIONAL | [transfer-reflection](transfer-reflection.md), [SIGNOFF.md](../SIGNOFF.md) | G5, G6 | |

**Budgets** (unchanged from JS4, [config/budgets.json](../config/budgets.json)): 17 requests per watcher. JS5 used 2
list GETs for the live run, ≤4 live checks per act, and ≤8 for an evaluation run. One review holds at most 5 items
([APPROVAL §6](../APPROVAL.md)).

Every step that could change the world passes through the [gates](gates.md).

## Links

| link | claim | phrase in target |
|---|---|---|
| ../../js4-plan-evidence-memory/PLAN.md | JS4 has the S0–S11 plan and budgets | Dependency graph |
| ../APPROVAL.md | the gate design came first | before any gate code existed |
| ../CONTROLLED-FAILURE.md | the prediction is in its own section | Prediction (written and committed 2026-12-11 |
| ../CLAIMS.md | claims are recomputed | recomputed from its record |
| ../config/budgets.json | 17 requests per watcher | "max_requests": 17 |
