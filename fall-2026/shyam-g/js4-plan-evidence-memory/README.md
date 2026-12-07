# Job-Search Agent 4: the plan, the evidence, the memory

INFO7375 · persona: **Jordan Rivera** (fictional; supply chain / operations, Boston) · GitHub folder:
`fall-2026/shyam-g/js4-plan-evidence-memory/`

**Started from:** my own JS3 (`js3-filter-tool-score`: FILTER.md v1.2.0, filter, `claude -p` wrapper) and JS2
(`js2-loop-tools-diff`: Greenhouse/Lever fetcher, allow-list policy). Copied files are `js4/filter.py`,
`js4/claude_cli.py`, `FILTER.md` (JS3) and `js4/providers.py`, `js4/policy.py` (JS2). Not the Reallocation Engine or Lectern code.

## Toolchain
- Python 3.12.5. The agent uses the **standard library only**.
- pytest 9.2.0 (`requirements.txt`), for tests only.
- Claude Code CLI 2.1.316 (`claude -p`, tool-less) for S7. Calls go through my Claude subscription; no API key is stored.
- git; Windows 11, PowerShell.

## Commands (PowerShell, in this folder)
```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest tests -v                                     # 19 tests, offline

.venv\Scripts\python.exe review\verify_review.py                                # checks of Claude's plan review (R1, R2, R4)
.venv\Scripts\python.exe run.py --seeded-day1 --label SEEDED-day1-2026-11-10    # day 1 from saved responses
.venv\Scripts\python.exe run.py --label live-day2                               # day 2, live (17 GETs max per watcher)
.venv\Scripts\python.exe plant_error.py runs\<live run>\W-A listed 99           # planted error
.venv\Scripts\python.exe run.py --seeded-day1 --interleave --no-claude --label SEEDED-premortem-trigger --state premortem\trigger
.venv\Scripts\python.exe run.py --seeded-dir seeded\injection --label SEEDED-injection --state injection
.venv\Scripts\python.exe diff_report.py state\seen.v2.json state\seen.v4.json   # two-day diff
```
Add `--no-claude` to skip S7. To start memory from scratch, use a new `--state <folder>` (the committed `state/` is the evidence).

## What ran (all on 2026-12-06, ET, by Claude Code on my machine at my direction)

| Time | What | Kind | Result | Evidence |
|---|---|---|---|---|
| 17:52 | PLAN.md v0.1 committed | — | before any code, before review | commit c9fc71d |
| 18:11 | `review/verify_review.py` (run by me) | live GETs | R1: 4/5 lost writes, 1/5 WinError 5, 0/5 StaleWrite; R2b: 3/3 missing ids → 404 | `review/evidence/` |
| 18:38 | premortem committed | — | before code and trigger | commit 3cb70d7 |
| 18:39 | planted-error test committed | — | before `checks.py` | commit a8c1ca2 |
| 18:45 | pytest | offline | 19 passed | `evidence/01-pytest.txt` |
| 18:45 | day 1 | **SEEDED** (JS2's real 2026-11-10 responses) | 250 + 86 postings remembered; real StaleWrite + rebase; 3 Claude calls | `evidence/02` |
| 18:45 | day 2 | **live** | formlabs 278 listed / 88 new / 60 missing / 15 confirmed gone; spotify 110 / 48 / 24 / 15 gone | `evidence/03` |
| 18:46 | planted error | **SEEDED edit** of a real summary | 99 vs 278 and 99 vs 48 → CONTRADICTED | `evidence/04` |
| 18:46 | premortem trigger | **SEEDED**, forced interleave | one StaleWrite per store, rebased, nothing lost | `evidence/05`, `premortem/RESULT.md` |
| 18:46 | injection | **SEEDED fixture** (fabricated posting) | stored as data, flagged; Claude ignored it; regex checks were fooled | `evidence/06` |
| 18:47 | two-day diff | from committed state v2 → v4 | 15 + 15 "fresh is not true"; 45 + 9 unchecked | `evidence/07` |
| ~19:15 | pytest, **run by me** from a fresh venv made with the commands above | offline | 19 passed | `evidence/08` |
| 19:22 | re-check of one gone posting and one control, by Claude | live GETs | 404 "Job not found" / 200 | `evidence/09` |

## Files
| Path | What |
|---|---|
| `PLAN.md` | the plan, review (§8), changelog (§9, including findings reopened by the runs) |
| `review/` | Claude's review, the verification script, my run's output |
| `EVIDENCE-MATRIX.md` | every consequential claim, its check, what it catches, why it fails differently, results |
| `js4/checks.py`, `tests/test_planted_error.py`, `tests/test_checks.py` | the checks; the planted-error test came first |
| `js4/memory.py`, `tests/test_memory.py`, `state/` | versioned memory, CAS, every version (`seen.v1..v4.json`), history with rejections |
| `js4/notes.py`, `notes/` | the shared notes file (`NOTES.json`, readable `NOTES.md`) |
| `premortem/`, `INDEPENDENCE.md` | premortem (before), result (after), independence facts |
| `js4/watcher.py`, `run.py` | the pipeline S0–S11, two watchers |
| `runs/` | every run: raw responses + meta (URL, fetch time, sha256), diff, liveness, Claude prompts/responses, checks |
| `seeded/` | day-1 inputs (copied from JS2) and the fabricated injection fixture |
| `SIGNOFF.md`, `FRICTIONAL.md`, `SOURCES.md` | sign-off (withheld) + driver's seat, honest log, who did what. ‡ marks Claude's sample wording that I adopted |

## Boundaries
GET only, to `boards-api.greenhouse.io` and `api.lever.co` (`config/policy.json`). No redirects followed. The agent
never applies, emails, messages or logs in. No real résumé, contacts, tracker or transcripts are in this folder.
