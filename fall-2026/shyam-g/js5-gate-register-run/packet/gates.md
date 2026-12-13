# 5. Gates

Design: [APPROVAL.md](../APPROVAL.md) (written before the code). Code: `js5/gate.py` (the predicate),
`js5/livecheck.py` (the independent act-time check), `agent.py act`.

| Gate | Binds | Responsible decision | Evidence it needs | Effect if passed | Rollback limit | Expiry | While pending |
|---|---|---|---|---|---|---|---|
| **Shortlist approval** | the exact `proposal.json`, by sha256 fingerprint | owner (only listed approver) | proposal shown in full; fingerprint prefix typed | predicate verdict `PREDICATE_HOLDS`, which is necessary but not sufficient | none needed: nothing has happened yet | 48 h after the earliest fetch | DEFERRED: nothing published |
| **Act-time live check** | each approved item's `content_sha256` | none. It is a mechanical check, independent of the builder | fresh 200 and the same hash from the posting's own endpoint | `approved/SHORTLIST-<fp12>.md` written | delete the file; nobody was contacted | the approval's expiry | 404/changed → REFUSED; anything else → DEFERRED |
| **Escalation** | one item + the exact sentence | an advisor (a role), reached by a person | the sentence quoted in `escalations/<fp12>.md` | the item can be re-proposed only in a later proposal | n/a | none | the item is never approvable here |
| **Pause** | the whole agent | owner (listed pausers) | — | every command refuses | `resume` | none | — |

The four answers (APPROVED, REFUSED, DEFERRED, ESCALATED) and the ten predicate conditions are in
[APPROVAL §2 and §4](../APPROVAL.md). The tests for each condition are in [test_gate.py](../tests/test_gate.py).

**What was observed (2026-12-11):** the predicate held for a proposal with a dead posting, and the live check
refused it ([CONTROLLED-FAILURE §2](../CONTROLLED-FAILURE.md)). A changed posting changed the fingerprint, and the
old yes was refused. A posting changed at the source was refused by the live check as "changed" (APPROVAL §10).
No act on a simulated approval published anything ([CLAIMS C14](../CLAIMS.md)).

**Earlier gate:** JS2's run gate ([GATE.md](../../js2-loop-tools-diff/GATE.md)) gated *how a run ends*
(finished ≠ succeeded). JS5 gates *what a run's output may be used for*.

## Links

| link | claim | phrase in target |
|---|---|---|
| ../APPROVAL.md | ten predicate conditions | The approval predicate |
| ../tests/test_gate.py | tests for refuse/defer/escalate | test_refuse_defer_escalate_never_count |
| ../CONTROLLED-FAILURE.md | predicate held, live check refused | PREDICATE_HOLDS |
| ../CLAIMS.md | simulated acts published nothing | No act run on a simulated approval published anything |
| ../../js2-loop-tools-diff/GATE.md | JS2 gate: finished is not succeeded | finished |
