# FRICTIONAL: honest log, Job-Search Agent 5

> The event rows below were written by Claude on 2026-12-13 from the session record. Each one happened and is traceable.
> **The "what I understood" column and the sections at the end are mine to write.** Claude left them blank.

| # | When (ET) | What happened | Trace | What I checked / changed / learned (mine) | Accepted / modified / rejected from Claude (mine) |
|---|---|---|---|---|---|
| 1 | 12-11 ~12:30 | I pasted the assignment. Claude found my JS1–JS4 in `JOB_Agent/` and read JS4's plan, code and sign-off before writing anything | — |  I didn't know my earlier folders could be reused directly; Claude found them ‡ | Accepted ‡ |
| 2 | 12-11 | Claude asked me 4 gate questions. I picked the recommended option each time (me + advisor, 48 h, 5 items, "dead posting, valid yes") | `config/gate.json`, APPROVAL §9 |  I took the recommended option each time; the 48 h expiry turned out to matter ‡ | Accepted ‡ |
| 3 | 12-11 | APPROVAL.md and the failure prediction were committed before any gate code | 62c2cc4 |  Writing the gate rules before the code meant the code had to match them ‡ | Accepted ‡ |
| 4 | 12-11 | Probe: JS4 marked every Boston-area formlabs posting "unclear" on sponsorship, because of the false match "sponsored professional development" | APPROVAL §5 |  JS4's sponsorship reader was wrong for almost every posting ‡ | Accepted the stricter reader ‡ |
| 5 | 12-11 12:43 | The spotify Lever board returned `[]` (110 postings on 12-06). Claude made the proposal warn instead of treating it as "all gone" | `evidence/06`, CLAIMS C5 |  An empty list can mean the board moved, not that every job is gone ‡ | Accepted the warning ‡ |
| 6 | 12-11 12:43 | The evaluation set embarrassed the agent: 9 cases with the screen off; with the screen on, 3, **one of them a bug in Claude's own screen** (R-KW-3, the degree window read "Warehouse Management" from the next sentence). Fixed in 1.0.1 with a regression test; F-STUFF and F-ITAR still fool it | `evidence/02/03/05`, b86c72f..22c6e83 |  The test set caught a bug in the screen itself, not just in the job data ‡ | Accepted the fix ‡ |
| 7 | 12-11 12:44 | Controlled failure: predicate held, live check got 404 for 8311099, nothing published. 8311099 is the same posting JS1 judged on 2026-10-31 | `evidence/07`, CONTROLLED-FAILURE §2 |  The approval alone didn't catch a dead job; the separate live check did ‡ | Accepted ‡ |
| 8 | 12-11 | Claude's claim "3 simulated approvals" was contradicted by its own checker (there are 2), and the claim was corrected | CLAIMS C15 |  A checker that recomputes claims caught a wrong number in the write-up ‡ | Accepted the correction ‡ |
| 9 | 12-11 → 12-13 | I answered the audit-prediction question 48 h later, and the recovery proposal expired at 12:43 before I reviewed it. The gate refused it on the real clock; live run 2 made a new proposal | `evidence/11`, `evidence/12` |  I took 2 days to answer, and my own 48 h expiry refused my proposal ‡ | Accepted the rebuild ‡ |
| 10 | 12-13 | My predictions: duplicate on the list, misleading skip rate. Committed before the review | e8ab197 |  I predicted only 2 of the findings, and both only partly ‡ | — ‡ |
| 11 | 12-13 13:10 | `claude -p` failed ("OAuth session expired"); the reviewer ran as a fresh Claude subagent on the same saved prompt | `review/` |  When the CLI failed, a fresh Claude instance reviewed the same saved prompt ‡ | Accepted the substitute reviewer ‡ |
| 12 | 12-13 ~13:20 | The reviewer raised 10 findings. Claude checked each against the files: finding 6 was a real bug (a favorable sponsorship sentence read as a refusal), so screen 1.0.2; findings 4 and 9 were fixed with tests; finding 2 was not reachable as configured. The recovery proposal was rebuilt on 1.0.2 → `52006546d05f` | `review/`, audit-note §9.2, `evidence/13-15` |  The reviewer found a real sponsorship bug I would not have caught ‡ | Accepted the fixes; the verdicts are mine (‡) ‡ |
| 13 | 12-13 15:12 | My first real approval: at the fingerprint question I pasted the whole "fingerprint: …" line. The gate refused it ("typed fingerprint prefix does not match") | `evidence/16`, `approvals/52006546d05f-2026-12-13T151228.json` | I didn't understand "first 12 characters" until Claude explained it; my own gate caught my own mistake | — |
| 14 | 12-13 15:14 | Second attempt: typed `52006546d05f`, approved all 3 after reading them; act → APPROVED, 3/3 HTTP 200, shortlist published | `evidence/17`, `approved/SHORTLIST-52006546d05f-2026-12-13T151408.md` | The approval only counted once the fingerprint matched exactly | Claude ran `act` at my request |

## Every change to the scripts, by commit (from `git log`; written by Claude, 2026-12-13)

| Commit | When (ET) | Script(s) | What changed and why |
|---|---|---|---|
| 62c2cc4 | 12-11 12:37 | `js5/filter.py`, `providers.py`, `policy.py` | copied unchanged from JS4, in the same commit as APPROVAL.md, before any gate code |
| b86c72f | 12-11 12:42 | `js5/gate.py`, `livecheck.py`, `proposal.py`, `screen.py`, `agent.py`, `evalset/*.py`, `tests/*` | first version of the gate, the independent live check, the fingerprint, screen 1.0.0, the CLI, the evaluation set; 21 tests |
| beab9c0 | 12-11 12:43 | `js5/screen.py`, `tests/test_screen_proposal.py` | screen **1.0.0 → 1.0.1**: the degree window stops at the end of its sentence. Found by evaluation entry R-KW-3; regression test added |
| fbc2166 | 12-11 12:44 | `agent.py`, `tools/plant_dead.py` | proposals warn on an empty board (spotify `[]`); plant tool for the controlled failure, committed before the trigger |
| 22c6e83 | 12-11 12:45 | `tools/swap_posting.py` | the "one posting changes" demo |
| bbaffba | 12-11 12:47 | `tools/check_claims.py` | claim-to-evidence checker. It contradicted claim C15 ("3" simulated approvals → there were 2), and the claim was corrected |
| e8ab197 | 12-13 13:10 | `tools/check_links.py` | packet link checker (each link-claim's phrase must appear in its target) |
| 39a78ee | 12-13 13:12 | `review/run_review.py`, `js5/claude_cli.py`, `tools/check_claims.py` | reviewer script (its `claude -p` call then failed: OAuth expired); claims C18–C19 |
| e90b2b8 | 12-13 13:15 | `js5/screen.py`, `agent.py`, `tests/test_cli.py`, `tests/test_screen_proposal.py`, `make_zip.py`, `tools/check_claims.py` | **after review:** screen **1.0.2** (finding 6: a favorable sponsorship sentence was read as a refusal); `propose --from-raw` refuses paths outside the project or in `private/` (finding 4); a shortlist file is never overwritten (finding 9); `act` defers if the approved items exceed the live-check cap (finding 2); 25 tests |
| acfed70 | 12-13 15:15 | `tools/check_claims.py` | claim C20 for my two real approvals (15:12 refused, 15:14 approved) |

No script changed after acfed70. The GitHub branch `shyam-g-js5` holds the same files.

## What I accepted, modified or rejected from Claude (mine)
- ‡ Accepted the gate design, code and tests; I chose all four gate values, the failure prediction and the audit predictions.
- ‡ Accepted the fixes after review; the genuine / false-positive verdicts are recorded in audit-note §9.2.

## What I learned (mine)
- ‡ A valid approval is not the same as a safe action: the dead posting passed every approval check.
- ‡ A 98.9% skip rate sounds good but mostly reflects the board, not judgment.

## Unresolved (mine; candidates from the record: F-STUFF, F-ITAR, the possible false skip, the empty spotify board)
- ‡ F-STUFF and F-ITAR still fool the screen.
- ‡ Why Spotify's board is empty.
- ‡ Whether to remove posting 8319126 from the saved data.
> ‡ = wording Claude offered as a sample on 2026-12-13; the owner adopted it as their answer without changes.

