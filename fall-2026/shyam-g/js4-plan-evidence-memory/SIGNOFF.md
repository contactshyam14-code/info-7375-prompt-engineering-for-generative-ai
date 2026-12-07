# Sign-off: Job-Search Agent 4

> Written by Claude on 2026-12-06 from my answers to its questions in chat (what I checked, sign or withhold).
> ‡ = wording Claude offered as a sample on 2026-12-06; I adopted it as my answer without changes.
> Items marked † follow from my answer that the only check I did myself was running `verify_review.py`.

**Checked:** which properties, by which of my own tests
- PLAN v0.1's compare-and-swap loses writes (R1), a closed Greenhouse posting returns 404 (R2b), and the sources
  carry publish dates (R4). I ran `review/verify_review.py` myself on 2026-12-06 at 18:11 ET and read the output
  (`review/evidence/verify-review-2026-12-06T181114.txt`): 4/5 lost writes, 1/5 WinError 5, 0/5 StaleWrite;
  3/3 missing ids → 404, control → 200.
- All 19 tests pass when I run them myself: I made the venv from the README's commands and ran pytest on
  2026-12-06 (~19:15 ET): 19 passed (`evidence/08-pytest-run-by-owner.txt`). Claude wrote the tests.

**How:** with Claude's help. Claude wrote `verify_review.py`; I ran it and read the output. I chose each PLAN §8
decision from options Claude listed. Claude wrote and ran all other code, tests and runs.

**Not checked:**
- † That the planted-error test file says what Claude described: I relied on Claude's explanation, not my own reading. (Claude re-checked one 404 posting itself: `evidence/09-404-recheck-by-claude.txt`.)
- The 45 (formlabs) + 9 (spotify) postings missing from day 2's lists that were never checked for liveness
  (budget). Memory still says "live" for them.
- † Claude's code (`js4/checks.py`, `memory.py`, `watcher.py`, `run.py`): I did not review it line by line.
- † Claude's S7 claims against my own reading of the postings: no claim was compared with a human judgment.
- † The stale-lock breaker in `js4/memory.py`: a crash while holding the lock never happened in any run.

**Not claiming:**
- That a "supported" verdict means a claim is true. The checks test agreement with the posting text, and the
  injection run (`evidence/06`) showed a checker can be fooled by text the model correctly ignored.
- That the two watchers are two independent opinions (`INDEPENDENCE.md`).
- Anything about whether an employer will actually sponsor a visa.

**Signed or withheld:** **Withheld**: Shyam Sundar Jayaraman Gopalakrishnan, 2026-12-06.
Reason ‡: I only verified a few things myself (the review script and a pytest re-run). Claude wrote the code, and the injection run showed the checker itself can be wrong, so I can't vouch for it.

---

## Driver's seat

| Decision / task | What Claude should do | What I should do | Why |
|---|---|---|---|
| Drafting the plan and finding counterexamples | Draft, attack its own draft, write checks I can run | Run the checks and judge the results | A reviewer's criticism isn't evidence until I verify it |
| Verifying the counterexamples | Provide the script | Run it and read the output myself | That is what I did for R1/R2/R4 |
| Writing and running code and tests | Write, run, commit with honest labels | Re-run the tests (I did: 19 passed) and review the code (I did not; see Not checked) | |
| Deciding which check counts as independent | List what is shared and what differs (`INDEPENDENCE.md`) | Make the call | ‡ Claude wrote both the prompt that makes the claims and the code that checks them. If it also decides they're independent, it's grading its own work. |
| Choosing budgets | Propose numbers | Approve or change them via PLAN §9 | |
| The premortem prediction | Offer options | Choose before the trigger | I chose "lost update" |
| Signing off | Nothing | Sign or withhold | It is my statement of what I verified |
