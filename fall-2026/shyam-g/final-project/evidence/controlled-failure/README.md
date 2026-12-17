# Controlled failure: a wrong-amount claim

**Predicted** in [packet/06-premortem.md](../../packet/06-premortem.md), committed as `5a97c2a` **before** this run. **Triggered** on 2026-12-17 by `python scripts/controlled_failure.py`, run by Claude in the builder's environment. Offline: no model and no network.

## Trigger
- **Source:** a **correct** recorded claim by qwen2.5:7b on `case-dev-011`: balance billing on line B3, **$115.08**. The arithmetic agrees with it.
- **Tamper:** in a copy of the recording ([tampered-case-dev-011.jsonl](tampered-case-dev-011.jsonl)), **only the amount was changed, to $215.08**. The original recording in `fixtures/` is untouched.
- **Run:** the tampered copy was replayed through the normal loop.

## What caught it
`reconcile.verify_claim`, the independent arithmetic check, which doesn't consult the model. The trace's `check` event reads: claimed `215.08`, recomputed `115.08`, `ok: false`.

## Observed result
| Run | Exit | Detail | Trace |
|---|---|---|---|
| 1. Tampered claim | `reconciliation_mismatch` | The claim was refused at B3. **0 new drafts, 0 new outbox files**: the run never reached gate G1 | [run-1-tampered/trace.html](run-1-tampered/trace.html) |
| 2. Recovery: untampered recording | `no_recording` | The **same claim at the same step ($115.08) was accepted** (`ok: true`). The replay then ends where the original live run was cut off by the time budget, so this shows the check accepts the true amount. It does **not** show a full qwen completion | [run-2-untampered-replay/trace.html](run-2-untampered-replay/trace.html) |
| 3. Recovery: rule decider | `complete` | Issues: balance billing B3 **$115.08** and not on EOB B4 **$77.00**, matching the case's ground truth. A letter would still need the person's approval at G1 | [run-3-rules-recovery/trace.html](run-3-rules-recovery/trace.html) |

Machine-readable summary: [result.json](result.json). Model-free version of the same failure (the lying decider, F5): [f5-pytest.txt](f5-pytest.txt), 2 tests passed.

## Prediction vs. outcome
**The prediction held.** The wrong amount showed up as a refused `check`, the run ended `reconciliation_mismatch`, and nothing was drafted or sent.

## Review
**Not yet signed by the builder.** To sign: open the three trace pages, confirm what they show, and add your name, the date, and anything you disagree with.
