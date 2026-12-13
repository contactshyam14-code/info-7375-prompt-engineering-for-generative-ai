# Controlled failure: "dead posting, valid yes"

## 1. Prediction (written and committed 2026-12-11, before any gate code and before the trigger)

**Chosen by:** the owner, from four options Claude listed (Claude's recommended option).

**The failure I expect.** A shortlist is built from board data that is no longer current, and a posting on it has
been taken down since. The approval of that shortlist is valid in every way the gate's own bookkeeping can see:
the right approver, a fingerprint that matches, scope and expiry inside limits. If the agent trusted the approval
alone, it would hand Jordan a shortlist containing a dead job, marked "approved".

**Why the gate's own checks miss it.** The fingerprint binds the *proposal file*. The posting died at the
*source*, so the file did not change and the fingerprint still matches.

**The independent check that should catch it.** `js5/livecheck.py` at act time: a fresh GET to each approved
posting's own endpoint (`boards-api.greenhouse.io/v1/boards/<board>/jobs/<id>`, not the board list), with its own
hashing code. Expected: **HTTP 404 for the dead posting → act REFUSED, nothing published.**

**How it will be triggered (labeled SEEDED).** Into today's live formlabs board response, I insert one real
posting object from the saved 2026-11-10 response (JS2's real run, the JS4 SEEDED day 1) that is no longer listed
today. The insertion is the only fabricated part. The posting is real, and its 404 will come from Greenhouse on the
run date. The proposal is built from that planted response, approved with a **SIMULATED** approval (labeled; my real
approval is reserved for the recovery), and acted on with `--allow-simulated`.

**Expected recovery, with review.** The agent rebuilds the proposal from the unplanted live response. This gives a
new fingerprint, and the old approval is shown to be refused against it. I review the new proposal and approve it
myself (a real approval, not simulated). The act then runs its live check again and publishes only if every item
returns 200 with a matching hash.

**What would count as the prediction being wrong:** the act publishes the dead posting, or the live check returns
something other than 404 for it (then the plant was not dead, and the trigger did not happen).

## 2. Result (2026-12-11, run by Claude; `evidence/07-controlled-failure.txt`)

| Step | Time (ET) | What happened | Record |
|---|---|---|---|
| prediction committed | before 12:43 | this file's §1, in the same commit as APPROVAL.md and before any gate code | commit 62c2cc4 |
| live fetch | 12:43:37 | formlabs 280 postings; 8311099 not among them | `runs/2026-12-11T124336-live/raw/` |
| plant (SEEDED) | 12:44:05 | real posting 8311099 "Strategy & Operations Analyst", copied from the saved 2026-11-10 response, appended to today's list | `seeded/planted-2026-12-11/` (meta records the plant and both file hashes) |
| proposal | 12:44:06 | 4 items, including 8311099; fingerprint `689392e0cd0f` | `runs/2026-12-11T124406-SEEDED-planted-dead/proposal.json` |
| **SIMULATED** yes | 12:44:13 | all 4 items | `approvals/689392e0cd0f-2026-12-11T124413-SIMULATED.json` |
| act, gate | 12:44:14 | **PREDICATE_HOLDS**: fingerprint, approver, typed prefix, expiry, items and budget all passed. The gate's own bookkeeping did not see the dead posting, as predicted | `act-2026-12-11T124414.json` → `gate` |
| act, independent check | 12:44:14 | 8311099 → **HTTP 404**; the other 3 → 200, same hash | same file → `livecheck` |
| outcome | 12:44:14 | **REFUSED**, nothing published (no `approved/` folder existed afterwards) | evidence/07 §5 |
| recovery: rebuild | 12:44:22 | new proposal from the unplanted live response: 3 items, fingerprint `a7eb82b7446a` | `runs/2026-12-11T124422-recovery/proposal.json` |
| recovery: old yes vs new proposal | 12:44:23 | **REFUSED** for three reasons: fingerprint mismatch, approval older than the proposal, and approved item 8311099 not in this review | `runs/2026-12-11T124422-recovery/act-2026-12-11T124423.json` |
| recovery proposal expired | 12-13 12:43 | I did not review it within 48 h. At 13:10 the gate refused it on the real clock ("proposal expired"). The expiry rule worked on real time, not a test clock | `evidence/11-expiry-real-clock.txt` |
| recovery: rebuild again | 12-13 13:10 | new live fetch → proposal `e5b69f75a3d2`, same 3 items, same hashes | `runs/2026-12-13T131006-live-recovery/`, `evidence/12` |
| recovery: rebuilt on screen 1.0.2 | 12-13 13:14 | same fetch, current code (after review finding 6) → `52006546d05f`, same 3 items | `evidence/15` |
| recovery: **review by the owner** | 12-13 15:12 / 15:14 | the owner reviewed in a terminal (interactive, `simulated: false`). The first record was refused (wrong typed prefix); the second was approved, and the act's live check passed 3/3 → published | `evidence/16`, `evidence/17`, `approved/SHORTLIST-52006546d05f-2026-12-13T151408.md` |

**Prediction vs. outcome:** matched. The fingerprint and the rest of the predicate held for a proposal containing a
dead posting. The independent live check caught it with a real 404, and nothing was published. The prediction would
have been wrong if the plant had returned 200. It returned 404.

**What this does not show:** the dead posting was put in by hand (SEEDED), so this is not a case of the agent
finding, on its own, a posting that died between approval and act. The approval was simulated, so no person's
judgment was tested here. And the check proves a 404 at 12:44:14, not that the posting is closed for good.
