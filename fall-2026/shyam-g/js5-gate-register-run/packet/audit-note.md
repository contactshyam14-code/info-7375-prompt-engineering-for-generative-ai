# 9. Audit note

## 9.1 Predictions (recorded 2026-12-13, before the review ran; the commit that adds this section has no `review/` output)

**Owner's predictions** (chosen from four candidate findings Claude listed; the owner did not add any under "Other"):
- P1. The reviewer will point out that the shortlist has the **same job twice** (Materials Sourcing Lead, Boston and
  Somerville), and the agent does not merge them.
- P2. The reviewer will say the **98.9% skip rate is misleading**: it comes mostly from location and role mismatch,
  not judgment.

Candidates the owner did **not** predict: "a typed name is not authentication"; "escalation and attention-budget
deferral never ran on real data".

## 9.2 The review

**Reviewer.** `claude -p` failed at 13:10 with "OAuth session expired" (prompt saved:
`review/review-2026-12-13T131033.prompt.txt`, 17 files, 88 KB). The same saved prompt was then given to a fresh
Claude Code subagent (Claude Opus 5.5, no access to this conversation), told to read only that file and use no other
tools. Its answer, received 2026-12-13 about 13:20 ET, is saved verbatim in `review/review-2026-12-13-subagent.response.txt`.
One limit: the reviewer saw the code and documents but not `config/`, `evidence/` or `runs/`. Some findings therefore
ask for records that exist.

**How to read the table.** "What the record shows" is Claude's check of each finding against the files, done on
2026-12-13. **The genuine / false-positive verdict is the owner's** (blank until filled in). "Response" says what was
changed. A change is not an admission: the owner may still judge a finding to be a false positive.

| # | Finding (short) | What the record shows (Claude's check) | Response | Owner's verdict |
|---|---|---|---|---|
| 1 | No real approval; the window closed | True. The first recovery proposal expired 12:43 and was refused on the real clock (`evidence/11`). Still no real approval | rebuilt twice (`evidence/12`, `15`); the owner approved `52006546d05f` on 12-13 15:14 after one refused attempt (`evidence/16`, `17`) | genuine: I missed the 48 h window and the gate refused it, which is what I designed it to do ‡ |
| 2 | Live-check cap below the attention budget | Not reachable as configured: `max_act_live_checks` is **10**, the budget is 5. The reviewer could not see `config/gate.json`. The latent KeyError path was real if the cap were lowered | fixed: `act` now defers if there are more approved items than the cap | false positive as configured (cap 10, budget 5); the fix is still sensible ‡ |
| 3 | Typed name and `simulated` flag are honor-system | True. Approvals are unsigned JSON; a hand edit passes the predicate; a pseudo-terminal counts as interactive | not fixed. C15 restated as "2 records carry simulated: true", and APPROVAL §2 already says a name is not authentication | genuine: approval files are plain JSON and can be hand-edited; accepted as a stated limit ‡ |
| 4 | `propose --from-raw` reads outside the project | True. Before the fix, `..` or `private` would have been copied | fixed + `tests/test_cli.py` (4 refused paths) | genuine: `--from-raw private` would have copied private files; fixed and tested ‡ |
| 5 | SEEDED label is self-declared | True. A raw file + a regenerated meta without flags passes as "live" | not fixed; recorded as a limit | genuine: the SEEDED label is only as honest as whoever writes the meta file; not fixed ‡ |
| 6 | Favorable sponsorship sentence read as a refusal; the evaluation set both fixes and judges | **Confirmed by running it**: "Candidates not currently authorized to work will be considered for sponsorship" → `no_sponsorship` under 1.0.1. 8319126: `degree_field`, with no authorization term matched (`evaluations.json`). The evaluation set is used for both: true | screen **1.0.2** + regression test; evaluation set re-run unchanged (`evidence/14`). The held-out set is not built | genuine: a posting offering sponsorship would have been skipped; fixed in screen 1.0.2 ‡ |
| 7 | Claims and links show recomputation, not support; C13 misplaced; G1 count | True. C13 was shown as the recovery proposal's live check; G1 said 22 for `evidence/01` (21). Link phrases are single words in places | C13 reworded in artifact.md; G1 fixed; the link-phrase weakness is recorded, not fixed | genuine: the live-check time was shown for the wrong proposal and one test count was wrong; fixed ‡ |
| 8 | Retention contradicts itself; 8319126 kept indefinitely; terms not read | True. Rows said both "indefinitely" and "deleted with the semester folder" | contradiction fixed. **Redacting 8319126 and reading the terms are the owner's decisions; neither is done** | genuine: the retention rows contradicted each other; fixed. Posting 8319126 is still my open decision ‡ |
| 9 | Duplicate publish can overwrite; two distinct jobs, not three | True. The file name depended only on the fingerprint | fixed (time in the name, exclusive create); artifact.md now says two distinct jobs | genuine: a second approval could overwrite the first shortlist; fixed ‡ |
| 10 | The decision rests on self-chosen, mostly SEEDED tests and one employer | True as a description of the evidence (APPROVAL §10 says the same) | goes to the decision ([transfer-reflection](transfer-reflection.md)) | genuine: most tests are cases we chose, and only one board works ‡ |

**Predictions scored** (owner's P1, P2; match judged by Claude, owner may re-score):
- P1 (duplicate on the list): **partly matched**. Raised only as the last sentence of finding 9, not as a finding of its own.
- P2 (98.9% skip rate misleading): **partly matched**. Raised inside finding 7 ("a headline claim the packet itself
  says reflects board composition"), not as a finding of its own.
- Not predicted, but raised: the honor-system approval (3). This was one of the candidates the owner did not pick.
  Also not predicted: the path read (4), the self-declared SEEDED label (5), the sponsorship negation bug (6), the
  retention contradiction (8) and the overwrite (9).
- Did the reviewer overlook the controlled failure? No. It cited it (findings 1 and 10), but it did not check the
  404 itself; it could not open `runs/`.
- A plausible but unsupported concern: finding 2, which depended on a config value it could not see.

## 9.3 Gap Account

What this review did **not** reach, and whether a better review could:

| Gap | Contingent (a better prompt, a second run, more evidence closes it) or not? | Who can close it |
|---|---|---|
| Whether the 404 at 12:44:14 and the live counts really happened | contingent: the reviewer could not open `runs/` or `evidence/`. A review with file access, or a re-run of the commands, closes it | any reviewer with the folder |
| Whether `52006546d05f`'s two jobs are worth Jordan's time | partly contingent for a fictional persona; **not** for a real job seeker, whose stake, constraints and judgment are the point | the person searching |
| Whether keeping 8319126 (a worker's immigration-case notice) in a public repo is acceptable | not closable by a reviewer: it is a judgment about another person's interests, and I am the one accountable for publishing it | owner, possibly with an advisor |
| Whether Greenhouse's and Lever's terms allow storing and republishing | contingent: reading the terms closes it. I have not | owner |
| Whether my own approval meant I read the postings | not closable from records: a fingerprint and a typed name cannot show attention | owner (only by saying so honestly in SIGNOFF) |
| Whether the two jobs fit a real person's career goals ‡ | not closable by a reviewer ‡ | the job seeker ‡ |

What a reviewer of this kind could never reach (owner's sentence): ‡ Whether I actually read the postings before approving. The record shows I typed the fingerprint, not that I paid attention.
> ‡ = wording Claude offered as a sample on 2026-12-13; the owner adopted it as their answer without changes.


## 9.5 Contradiction pass (Chapter 15, before handoff; Claude, 2026-12-13)
- The brief's success condition vs. the artifact: **not met yet** (no real approval). Both documents say so.
- The action map vs. the trace: no act record contains anything except a local file write or a refusal (C14).
- Retention promise vs. deletion evidence: now consistent (indefinite; no deletion claimed).
- Proposal named in each doc: artifact.md, CONTROLLED-FAILURE.md and README name `52006546d05f`. The
  `a7eb82b7446a` and `e5b69f75a3d2` proposals are described as expired or superseded, never as current.

## 9.4 Sign-off

See [SIGNOFF.md](../SIGNOFF.md).
