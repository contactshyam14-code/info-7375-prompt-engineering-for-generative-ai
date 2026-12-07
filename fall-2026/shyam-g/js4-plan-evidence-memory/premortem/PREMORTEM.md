# PREMORTEM — shared memory, two watchers

Recorded: 2026-12-06 18:38 EST — **before** any JS4 code exists and before the failure is triggered.
Git commit timestamp of this file is the proof of order.

**Prediction (owner's choice, from three options Claude listed; recorded in chat 2026-12-06):**
Lost update. Both watchers read state version N and both try to write N+1.
- With the PLAN v0.1 design (check, then `os.replace`), one write vanishes with no error
  (already seen in review/evidence/verify-review-2026-12-06T181114.txt for the state file).
- With the revised design (PLAN §9, R1), the second writer gets `StaleWrite` and must re-read
  and rebase on the newer version; a second conflict stops it without saving.

**How it will be triggered:** both watchers (formlabs/Greenhouse, spotify/Lever) are pointed at the
same `notes/` and `state/` and forced to interleave: each reads version N, then pauses until the other
has read too, then both write.

**What would prove the prediction wrong:** both entries present with no StaleWrite raised (the
interleave did not happen), or a write lost even with the lock.

**Owner's own words (optional, add before the trigger commit):** ___
