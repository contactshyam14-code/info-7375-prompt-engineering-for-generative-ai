# SOURCES: who and what contributed

## Claude (Opus 5.5, in Claude Code desktop, 2026-12-11 and 2026-12-13)
At my direction, Claude:
- read my JS1–JS4 folders and the course's Chapter 13–15 text, and asked me four design questions. I chose an option
  for each (each was the option Claude marked recommended): approver + escalation, 48 h expiry, attention budget 5,
  and the predicted failure "dead posting, valid yes";
- wrote **APPROVAL.md** and the **CONTROLLED-FAILURE.md** prediction from those answers, and committed them before
  any gate code (62c2cc4);
- wrote all code: `js5/screen.py`, `js5/proposal.py`, `js5/gate.py`, `js5/livecheck.py`, `agent.py`,
  `evalset/build_evalset.py`, `evalset/run_eval.py`, `tools/plant_dead.py`, `tools/swap_posting.py`,
  `tools/check_claims.py`, `tools/check_links.py`, `review/run_review.py`, and all 22 tests;
- **fabricated** the 9 SEEDED evaluation postings and `persona/jordan_rivera.constraints.json` (assumptions about a
  fictional person);
- **ran** every command in README "What ran", except the rows marked "owner", and made the commits;
- made **2 SIMULATED approvals** (`approvals/*-SIMULATED.json`). Claude cannot make a non-simulated one: a
  non-interactive review is forced to `simulated: true` (CLAIMS C15);
- drafted REGISTER.md, CLAIMS.md, README.md, this file, packet docs 1–8 and 10 (with my decision left blank), the
  facts in the audit note, and the templates for SIGNOFF.md and FRICTIONAL.md.

## Claude as reviewer (audit note)
- `claude -p` (CLI 2.1.316) failed on 2026-12-13 13:10 ET with "OAuth session expired". The prompt is saved.
- The same prompt file was then given to a fresh Claude Code subagent (Opus 5.5, no access to this conversation),
  told to read only that file and use no tools. Its answer is saved verbatim in `review/`.

## Reused from my earlier work
- JS4 (`js4-plan-evidence-memory`): `filter.py`, `providers.py`, `policy.py`, `claude_cli.py`, FILTER.md v1.2.0,
  configs; the saved 2026-11-10 and 2026-12-06 responses (evaluation set, plant, swap).
- JS2/JS3/JS1: through JS4 (allow-list, filter rules, the fictional persona).

## Me (Shyam)
- Chose: the four gate values, the predicted failure, my two audit predictions (P1 duplicate, P2 skip rate), and
  indefinite retention of the run data.
- On 2026-12-13 I asked Claude to fill in my remaining blanks (the reviewer verdicts, the Gap Account sentences, the
  decision, SIGNOFF, and my FRICTIONAL columns), and I adopted its sample wording without changes. Every such sentence is
  marked **‡**. SIGNOFF is **withheld**, because I checked little myself.
- Typed both real approvals of `52006546d05f` myself in the terminal (15:12 refused, 15:14 approved), after answering
  Claude's questions about my decision and reading the 3 postings. Claude ran `act` on each record at my request.

## Not used
Reallocation Engine, Madison (no résumé claims, no outreach drafts).
