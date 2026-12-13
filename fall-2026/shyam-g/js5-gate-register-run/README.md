# Job-Search Agent 5: the gate, the register, and the supervised run

INFO7375 · Shyam Sundar Jayaraman Gopalakrishnan · persona: **Jordan Rivera** (fictional) · GitHub folder:
`fall-2026/shyam-g/js5-gate-register-run/`

**Builds on** my JS1–JS4 (sibling folders `../js1-contract-and-watch`, `../js2-loop-tools-diff`,
`../js3-filter-tool-score`, `../js4-plan-evidence-memory`). Copied unchanged from JS4: `js5/filter.py`,
`js5/providers.py`, `js5/policy.py`, `js5/claude_cli.py`, `FILTER.md` v1.2.0, `config/policy.json`,
`config/budgets.json`, `persona/jordan_rivera.json`. Not used: the Reallocation Engine and Madison (JS5 writes no
résumé claims and no outreach drafts).

## Toolchain
- Python 3.12.5. The agent uses the **standard library only**.
- pytest 9.2.0 (`requirements.txt`), for tests only.
- Claude Code CLI 2.1.316 (`claude -p`), used only by `review/run_review.py`. It failed to authenticate on
  2026-12-13 (see "What ran"). No API key is stored.
- git; Windows 11, PowerShell.

## Commands (PowerShell, in this folder)
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest tests -v                      # 25 tests (offline; test_cli runs agent.py locally)
.venv\Scripts\python.exe evalset\build_evalset.py                # rebuild the evaluation set (needs ..\js4-plan-evidence-memory)
.venv\Scripts\python.exe agent.py eval --no-screen               # evaluation set, JS4 behavior (live GETs for real entries)
.venv\Scripts\python.exe agent.py eval                           # evaluation set, with the screen
.venv\Scripts\python.exe agent.py run --label live               # live fetch + proposal
.venv\Scripts\python.exe agent.py review runs\<run>\proposal.json    # YOU: interactive approval (real)
.venv\Scripts\python.exe agent.py act runs\<run>\proposal.json approvals\<file>.json
.venv\Scripts\python.exe agent.py pause --by "<name>"            # and: resume --by "<name>"
.venv\Scripts\python.exe tools\plant_dead.py <live run>\raw ..\js4-plan-evidence-memory\seeded\day1-2026-11-10\greenhouse-formlabs.json 8311099 seeded\<new dir>
.venv\Scripts\python.exe tools\check_claims.py                   # claim-to-evidence graph -> CLAIMS.md
.venv\Scripts\python.exe tools\check_links.py                    # packet links + link-claims
```
A non-interactive `review` must be given `--simulated`, and its record says `simulated: true`. `act` refuses a
simulated approval unless it gets `--allow-simulated`, and then labels everything SIMULATED.

## What ran (times ET; run by Claude on my machine at my direction, unless marked "owner")

| When | What | Kind | Result | Evidence |
|---|---|---|---|---|
| 12-11, before code | APPROVAL.md + failure prediction committed | — | | commit 62c2cc4 |
| 12-11 12:43 | pytest | offline | 21 passed | `evidence/01` |
| 12-11 12:43 | evaluation set, screen off / 1.0.0 / 1.0.1 | live GETs + SEEDED | 9 / 3 / 2 embarrassments | `evidence/02`, `03`, `05` |
| 12-11 12:43 | pytest after the screen fix | offline | 22 passed | `evidence/04` |
| 12-11 12:43 | live run | **live** | 280 evaluated, 3 proposed; spotify `[]` | `evidence/06` |
| 12-11 12:44 | controlled failure | **SEEDED** plant + live check | predicate held → 404 → REFUSED | `evidence/07`, CONTROLLED-FAILURE.md |
| 12-11 12:44 | one posting changes | **SEEDED** swap + live check | new fingerprint; "changed" → REFUSED | `evidence/08` |
| 12-11 12:45 | pause switch | local | refused while paused | `evidence/09` |
| 12-13 13:10 | the recovery proposal expired (real clock), and the gate refused it | real clock | "proposal expired" | `evidence/11` |
| 12-13 13:10 | live run 2 (new recovery proposal `e5b69f75a3d2`) | **live** | 282 evaluated, 3 proposed | `evidence/12` |
| 12-13 13:10 | reviewer via `claude -p` | — | **failed**: "OAuth session expired" | `review/review-2026-12-13T131033.prompt.txt` (prompt saved, no response) |
| 12-13 ~13:20 | reviewer: the same prompt file given to a fresh Claude Code subagent (Opus 5.5), told to read only that file | model | 10 findings, in `packet/audit-note.md` §9.2 | `review/review-2026-12-13-subagent.response.txt` |
| 12-13 13:13 | after review: screen 1.0.2, CLI path check, no-overwrite publish, live-check cap; pytest | offline | 25 passed | `evidence/13` |
| 12-13 13:13 | evaluation set, screen 1.0.2 | live GETs + SEEDED | unchanged: 2 embarrassments | `evidence/14` |
| 12-13 13:14 | recovery proposal rebuilt on 1.0.2 from live run 2's fetch | local | `52006546d05f`, same 3 items | `evidence/15` |
| 12-13 15:12 | real review #1 (typed by the owner) → act | **owner** + Claude ran act | REFUSED: typed prefix wrong | `evidence/16` |
| 12-13 15:14 | real review #2 (typed by the owner) → act | **owner** + Claude ran act | **APPROVED**, 3/3 HTTP 200, shortlist published | `evidence/17`, `approved/` |

## Files
| Path | What |
|---|---|
| `APPROVAL.md`, `js5/gate.py`, `js5/livecheck.py`, `tests/test_gate.py`, `tests/test_livecheck.py` | the gate: design, predicate, independent act-time check, tests |
| `js5/screen.py`, `js5/proposal.py`, `tests/test_screen_proposal.py` | the screen, the proposal and fingerprint |
| `evalset/` | the evaluation set (real + SEEDED) and its runner |
| `REGISTER.md` | data, owners, never, people, deferral |
| `CONTROLLED-FAILURE.md`, `tools/plant_dead.py`, `tools/swap_posting.py`, `seeded/` | prediction, trigger, result |
| `CLAIMS.md`, `tools/check_claims.py` | claim-to-evidence graph |
| `packet/` (10 docs), `tools/check_links.py` | the Chapter 15 packet |
| `packet/audit-note.md`, `review/` | predictions, the review, my verdicts, the Gap Account |
| `packet/transfer-reflection.md` | the decision |
| `SIGNOFF.md`, `SOURCES.md`, `FRICTIONAL.md` | sign-off, who did what, honest log |
| `runs/`, `evidence/`, `approvals/`, `escalations/` | every run's raw responses (with sha256), proposals, act records |

## Boundaries
GET only, to `boards-api.greenhouse.io` and `api.lever.co`. No redirects. The agent never applies, emails, messages
or logs in. No real résumé, contacts, tracker or transcripts are in this folder.
