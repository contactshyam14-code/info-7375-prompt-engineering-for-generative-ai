# SOURCES: who and what contributed

## Claude (Opus 5.5, in Claude Code desktop, 2026-12-06)
Claude wrote all of the following at my direction, and ran the commands marked "Claude ran":
- **PLAN.md v0.1** draft (from my brief and my JS2/JS3 code), and the first review
  `review/REVIEW-claude-2026-12-06.md` (R1–R8).
- `review/verify_review.py` (I ran it; my output is in `review/evidence/`).
- The **option lists** for each §8 decision. I chose; Claude typed my choices into §8/§9.
- **Code:** `js4/checks.py`, `js4/memory.py`, `js4/notes.py`, `js4/watcher.py`, `run.py`, `plant_error.py`,
  `diff_report.py`, `prompts/claims.txt`, config files, and all tests.
- The SEEDED injection fixture `seeded/injection/greenhouse-formlabs.json` (fabricated posting).
- **Claude ran:** pytest, the SEEDED day 1, live day 2, planted error, premortem trigger, injection run and two-day diff
  (`evidence/01`–`07`), and wrote the commits.
- **Docs:** README.md, EVIDENCE-MATRIX.md, premortem/RESULT.md, INDEPENDENCE.md (facts only), this file, and the
  *templates* for SIGNOFF.md and FRICTIONAL.md.
- **SIGNOFF.md and FRICTIONAL.md:** Claude wrote them from my answers in chat. The sentences marked ‡ (withholding
  reason, independence reasoning and conclusion, R1 sentence, the three §9 decisions, "what I learned") are Claude's
  sample wording, which I adopted unchanged. My premortem prediction and §8 decisions were my choices from Claude's options.
- **Claude ran** the 404 re-check in `evidence/09`. I ran `verify_review.py` and the pytest in `evidence/08`.

## Claude as a model inside the agent (S7)
- `claude -p` (Claude Code CLI 2.1.316, tool-less, neutral cwd) made 3 + 3 + 1 calls on 2026-12-06. Every prompt and
  response is saved in `runs/*/W-A/claude/`.

## Reused from my earlier work
- JS2 (`js2-loop-tools-diff`): `providers.py`, `policy.py`, allow-list, and the saved 2026-11-10 raw responses (SEEDED day 1).
- JS3 (`js3-filter-tool-score`): FILTER.md v1.2.0, `filter.py`, `claude_cli.py`.
- JS1: the fictional persona Jordan Rivera.

## Me (Shyam)
- Ran `review/verify_review.py` (18:11) and pytest from a fresh venv (19 passed, ~19:15).
- Chose: the §8 decisions, R1 as the counterexample that changed the plan, the premortem prediction, the two
  watchers, withholding the sign-off, and adopting Claude's sample wording (‡).
- Did not: review Claude's code line by line, or compare any Claude claim with my own reading of a posting.
