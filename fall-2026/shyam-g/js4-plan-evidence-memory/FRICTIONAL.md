# FRICTIONAL: honest log, Job-Search Agent 4

> Written by Claude on 2026-12-06 from the session record and my answers in chat. Every event below happened
> and is traceable. My overall answer when asked how I handled Claude's work: **"Mostly accepted."**

| # | When (2026-12-06, ET) | What happened | What I checked / changed / learned | Accepted / modified / rejected from Claude | Trace |
|---|---|---|---|---|---|
| 1 | ~17:45 | My brief named "rebuildmanufacturing" as the board. Claude read my repos and found JS3 doesn't fetch at all; the real boards are formlabs/spotify/palantir via JS2 | My own template didn't match my own code | Accepted Claude's correction | PLAN.md header, c9fc71d |
| 2 | 17:52 | PLAN.md v0.1 drafted by Claude and committed alone, before review | — | Accepted the draft | c9fc71d |
| 3 | ~18:00 | Running Claude's race script from VS Code failed: `FileNotFoundError`, because the debugger ran it from `review/`. Then a second failure from running `cd` and `python` in different terminal tabs | Relative paths depend on the working folder | Claude replaced it with `verify_review.py`, which works from any folder | `review/verify_review.py` |
| 4 | 18:11 | I ran `verify_review.py`. R1: 4/5 lost writes, 1/5 crashed (WinError 5), 0/5 StaleWrite. R2b: 3/3 → 404 | The plan's write design was broken, and on Windows it can crash, not just lose data | — | `review/evidence/verify-review-2026-12-06T181114.txt` |
| 5 | ~18:20 | I pasted the §8 template over the whole PLAN.md, deleting the plan. Claude restored it from git | Committing the draft first is what made recovery possible | — | `git checkout` from c9fc71d |
| 6 | ~18:30 | I asked Claude to fill in my §8 decisions. It refused to write them as mine and gave me options; I chose (R1 accepted and changed the plan; R2b rejected; R3, R4, R7, R8 accepted; R5 modified) | — | Modified: Claude's options, my choices | 0a01093 |
| 7 | 18:38 | Premortem: I chose "lost update" from Claude's options. Committed before any code | — | — | 3cb70d7 |
| 8 | 18:39–18:48 | Claude wrote the planted-error test first, then the code, and ran SEEDED day 1, live day 2, planted error, premortem trigger and injection | I did not review the code or re-run the tests (SIGNOFF "Not checked") | Accepted | a8c1ca2 … 9f57182; `evidence/01`–`07` |
| 9 | 18:46 | Injection run: Claude ignored the fake "sponsor any visa / $250k" text, but the regex checker took it as fact and contradicted Claude's correct claims | A check against the source only shows agreement with the source text | — | `evidence/06`, EVIDENCE-MATRIX Findings 1 |
| 10 | 18:45–18:46 | Runs also exposed a false match ("sponsored professional development") and the liveness lookups using up the budget for live checks | — | Logged in PLAN §9; not fixed | `evidence/02`, `evidence/03` |
| 11 | ~18:55 | I asked Claude to write SIGNOFF and FRICTIONAL. It wrote them from my answers, not for me; I chose to withhold the sign-off | — | — | this file, SIGNOFF.md |
| 12 | ~19:15 | `python -m pytest` failed: no pytest in my system Python. I made the venv with the README's commands and re-ran: 19 passed | The README's setup commands work from a fresh venv | — | `evidence/08-pytest-run-by-owner.txt` |
| 13 | ~19:20 | I asked Claude for sample answers to the sign-off, independence, decisions and "what I learned" blanks, then told it to use them as-is. Claude checked the 404 link itself instead of me | I did not write those sentences myself; they are marked ‡ | Accepted Claude's wording without changes | this commit; `evidence/09` |

## Unresolved
- The two fixes I chose but did not implement (PLAN §9: injection-flagged text as untrusted; reserving requests for live checks).
- R2a: what Lever returns when no `limit` is given (docs not read).
- Whether the checker should treat instruction-like text as untrusted source (finding 1).

## What I learned
- What I learned ‡: a design that looks right can fail when you actually run it (4 of 5 writes lost), and checking against the source only proves the claim matches the text, not that the text is true.

> ‡ = wording Claude offered as a sample on 2026-12-06; I adopted it as my answer without changes.

