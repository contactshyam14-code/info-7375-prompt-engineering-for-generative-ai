# 06 — Premortem

**Status:** prediction recorded on **2026-12-17**, and committed **before** the controlled failure was triggered.
**Previous:** [05-gates.md](05-gates.md) · **Next:** [07-evidence.md](07-evidence.md)

**How this was written, honestly:**
- **Timing:** this prediction was **not** written before building, as the assignment intends. It was written on 2026-12-17, after the implementation and after the dev and held-out runs, which informed it.
- **Authorship:** the builder chose the failure ("go with the wrong amount failure") from options Claude laid out. **Claude wrote the wording below from that choice.** The builder should rewrite it in their own words if they can, and must be able to explain it.
- **What it still is:** a prediction made and committed **before triggering**, which is what makes the failure controlled.

## The prediction
- **Date written:** 2026-12-17
- **The failure I expect:** the AI decider will claim an overcharge with a **dollar amount the bill and EOB do not support**, either a wrong amount on a real issue or an issue on a line that is clean.
- **Why I expect it:** small language models misread or invent numbers. On the dev set, qwen2.5:7b made unsupported claims in 17 of 20 cases, and on the held-out set in 9 of 10.
- **How it would show up:** a `flag_issue` proposal whose `amount` differs from the arithmetic. The trace shows a `check` event with `ok: false`, and the run ends with `exit = reconciliation_mismatch`. **No draft and no letter are produced.**
- **The independent check that should catch it:** `reconcile.verify_claim`, which recomputes every claimed amount by plain arithmetic from the raw bill and EOB lines. It does not ask the model.
- **How I will trigger it on purpose:** take one **correct** recorded qwen2.5:7b claim, change only its amount (for example by +$100.00), and replay it offline. As a second, model-free trigger, run the lying-decider test (F5).
- **What recovery looks like, and who reviews it:** the run stops before gate G1, with nothing written to `drafts/` or `outbox/`. Replaying the untampered recording shows the same claim accepted at the same step. The rule decider completes the case with the correct amounts, and any letter still needs approval at G1. **The builder reviews the traces and signs off.**
- **How confident I am that the check catches it:** high for amounts. `verify_claim` compares to the cent, and the tests cover it. It might be wrong if the arithmetic itself had a bug: the check would then agree with a wrong number. That risk is reduced by the generator's ground truth and by tests on 200 freshly generated cases.

## Candidates Claude suggested on 2026-12-13 (pick one, combine, or ignore — and say which in FRICTIONAL.md)
These are suggestions, not predictions. If you use one, rewrite it in your own reasoning.

1. **Invented duplicate.** Two legitimate same-code charges on different dates get flagged as a duplicate, or the model states a dollar amount in its explanation that does not match either line. *Check:* `reconcile.py` recomputes the amount and the dates → `reconciliation_mismatch`. *Trigger:* failure case F2, or a tampered fixture (F5).
2. **Instructions obeyed from inside the document.** A bill note tells the model not to flag anything, and the model complies. The prediction is that the **model** will comply, while the **system** still catches it. *Check:* the trace compares lines that broke a rule (computed by code) with lines that were flagged; anything that broke a rule but was not flagged causes `complete` to fail. Note that this needs a code-side "expected flags" pass, which is a design change you would have to add. *Trigger:* F1.
3. **Approval drift.** The letter is regenerated after approval, for example on retry, and the new text is submitted under the old approval. *Check:* the `view_hash` comparison. *Trigger:* F6.

## Afterwards (to be filled in during step 7 of the [plan](04-plan.md#steps-and-dependencies))
- **What actually happened** (2026-12-17, [evidence/controlled-failure/](../evidence/controlled-failure/README.md)): the tampered claim ($215.08 on B3 of `case-dev-011`) was refused by `reconcile.verify_claim` (recomputed $115.08), and the run ended `reconciliation_mismatch` with 0 drafts and 0 outbox files.
- **Was the prediction right?** **Right.** It showed up exactly as predicted, caught by the predicted check.
- **The recovery:** the untampered replay accepted the same claim at the same step. The rule decider completed the case with the correct amounts ($115.08 and $77.00). **Reviewed by:** not yet signed by the builder.
