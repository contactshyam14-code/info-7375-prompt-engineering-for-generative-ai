# 09 — Audit note

**Status:** failed cases and the Gap Account drafted by Claude on 2026-12-16/17 from traces, reports and commits. The builder's predictions, an independent review and the judgements were **not done** (see below). The controlled failure is complete except the builder's signed review.
**Previous:** [08-artifact.md](08-artifact.md) · **Next:** [10-transfer-reflection.md](10-transfer-reflection.md)

## How this audit was meant to run (steps 1–4 not done, see below)
1. The builder writes predictions (next section), dated, and commit them **before** anyone reviews.
2. A reviewer reads the code and packet **without being given your predictions or Claude's conclusions**. Suggested reviewer: a classmate, a TA, or a fresh Claude session given only the repository and the question "what is wrong or unproven here?" Record who or what it was.
3. The builder judges each finding as genuine or false positive, with a reason.
4. Compare the findings with your predictions: what you saw coming, and what you didn't.

## Predictions before critique
*Not done: on 2026-12-17 the builder chose not to answer further questions, so there are no builder predictions, no independent review, and no judgements. Left empty rather than written by Claude.*

## Reviewer's findings (each judged genuine or false positive)
*Not done: on 2026-12-17 the builder chose not to answer further questions, so there are no builder predictions, no independent review, and no judgements. Left empty rather than written by Claude.*

### Comparison with the predictions
Not applicable: no predictions or review were done.

## Failed cases
These are failures that actually happened during building and testing, from the traces and commits. None is hypothetical.

| # | What failed | How it showed up | What caught it | Recovery (commit) | Reviewed by |
|---|---|---|---|---|---|
| 1 | **Local model confused a tool with a rule.** On its first live run, qwen2.5:7b called `flag_issue` with rule `"mark_clean"` 16 times | 33 steps on `case-dev-011`, stopped only by the 120 s time budget ([trace](../evidence/model/local-2026-12-16-first-run/trace.html)) | The **policy** refused all 16 calls, so nothing wrong was recorded. The **3-identical-calls check missed it**, because the model alternated two calls | A no-progress stop (8 steps), facts kept across refused steps, and denial messages listing the valid rules (`f2fe0dc`), with the regression test `test_alternating_calls_without_progress_stop_as_loop_detected` | not yet reviewed by the builder |
| 2 | **Local model raised false alarms on clean lines.** On the dev set it claimed issues the arithmetic did not support | 18 of 20 cases ended in `reconciliation_mismatch`: 17 flagged a clean line, 1 named the wrong rule ([report](../evidence/eval/eval-dev-local-20261216T145008Z.md)) | **`reconcile.verify_claim`**, the independent arithmetic check. No unsupported claim reached a letter | Not "fixed". This is the model's measured performance, reported as is. Prompt tuning stopped after 4 tries on one dev case | not yet reviewed by the builder |
| 3 | **Model argument format.** The model passed a whole EOB record as `eob_line` | Run 2 of `case-dev-011`: right rule and amount, refused by the check | `verify_claim` (EOB line comparison) | Argument formats spelled out in the prompt and tool schema (`f2fe0dc`) | not yet reviewed by the builder |
| 4 | **Windows console crash.** `billright eval` crashed with `UnicodeEncodeError` on "≥" | The first real run of `billright eval` on the builder's laptop | A **human-run command**, not the tests | `cli.entry` reconfigures the output, with the regression test `test_console_output_survives_a_cp1252_windows_console` (`a520686`) | not yet reviewed by the builder |
| 5 | **A new check reused an old approval.** The web UI showed "Approved" for a check the person had never approved | Browser walkthrough: the draft ID depended only on the case and issues, so it matched an earlier CLI approval | **Manual browser check** | Draft IDs include the run (`04bd56e`), with the regression test `test_a_second_check_of_the_same_bill_needs_its_own_approval` | not yet reviewed by the builder |
| 6 | **Scan missed the place of service, then kept its brackets** | B7 audited as `balance_billing` instead of `possible_surprise_bill` after a PDF scan | Comparison with the case's ground truth | Extraction prompt asks for it, a G0 warning when it's empty, and loader normalisation (`e8bf854`). After the fix, the scan-to-audit result matched the ground truth | not yet reviewed by the builder |
| 7 | **Scan skipped the bill total** | 15 rows, no `bill_total`, so the total check silently could not run | Manual inspection of the extracted rows | The G0 page warns when no total was read (`e8bf854`). The model still skips it | not yet reviewed by the builder |
| 8 | **Replay crashed when a recording ended early** | Replaying `case-dev-011`, whose live run had been cut by the time budget | Running the replay | The loop ends that case with `no_recording` (`911bbab`) | not yet reviewed by the builder |
| 9 | **Personal path in committed evidence.** The home-folder path appeared in a committed results file | Found by a search for home paths before committing | A manual `git grep` | Message fixed, file regenerated (`6ac23a5`). **The earlier commit still holds the path in history** | not yet reviewed by the builder |
| 10 | **The time budget counts wall-clock time** | `case-dev-011` shows 30,817 s in the live local-model run; most likely the laptop slept | Reading the report | Not fixed. Noted in the evidence | not yet reviewed by the builder |
| 11 | **Evaluation crashed on a slow model call.** A deepseek-r1:8b request exceeded the 300 s socket timeout | The live dev run crashed on `case-dev-010` with no report ([log](../evidence/model/deepseek-2026-12-16-crash/eval.log)) | The traceback | Model errors end that case and the evaluation continues, with tests written first (`cc1cdc7`) | not yet reviewed by the builder |
| 12 | **One model call could outlast the case budget**, because the budget was only checked between steps | One DeepSeek step took about 175 s against the 120 s budget | Reading the run timings | Each model call is capped at the case budget, and a timeout is reported as `budget_time`. The catch was narrowed so BillRight bugs still raise. Tests written first (2026-12-17) | not yet reviewed by the builder |

### Controlled failure (assignment requirement) — done 2026-12-17
**Predicted** in 06 (committed `5a97c2a` before triggering; written after the dev and held-out runs, as 06 states). **Triggered:** a correct recorded qwen claim with only its amount changed, $115.08 → $215.08. **Caught:** `reconcile.verify_claim` → `reconciliation_mismatch`, with no draft or letter. **Recovered:** the untampered replay accepts the true amount, and the rule decider completes the case correctly. Evidence: [evidence/controlled-failure/](../evidence/controlled-failure/README.md). **Reviewed by:** not yet signed by the builder.

<details><summary>Earlier guidance (kept for the record)</summary>

> (Earlier note:) the assignment needs a failure **you predicted in the premortem (06) before building**, then triggered on purpose, caught by an independent check, and recovered with review. Failure 2 above (the AI claiming unsupported issues, caught by `verify_claim`) matches premortem candidate 1, but **it only counts as predicted if your premortem was written and committed before it happened.** It was not: 06 is still a template. Options:
> - **(a) Write your prediction now and trigger a fresh failure on purpose.** For example, run `tests/test_loop.py::test_a_wrong_claimed_amount_stops_the_run_before_any_gate` (the lying decider, F5), or replay a tampered fixture. Then save the output under `evidence/controlled-failure/`.
> - **(b) Report failure 2 honestly** as an observed failure that was *not* predicted in advance, and accept the lower credit.

</details>

## Gap Account (what a reviewer of this kind could never reach)
What a code-and-document reviewer, human or AI, reading this repository cannot establish:

- **Real bills.** Every number comes from synthetic cases and two synthetic PDFs. No reviewer of this repository can see how BillRight does on a real bill, a scanned bill, or a real coding system (CPT).
- **Claude.** The Claude decider was never run live (no API key). Reading `LLMDecider` shows what it would send, not how Claude would behave.
- **Whether people read before approving.** The G1 and G0 hashes prove what was *shown* and what was *confirmed*, not what was understood. There is no approver authentication.
- **Whose bill it is.** G3 and own-bill mode cannot check that the bill belongs to the person or that they have permission.
- **Privacy beyond accidents.** The synthetic marker and the `my-bills/` folder check guard against mistakes. They don't stop someone copying real data into `data/cases/`.
- **Whether a letter would work.** Nothing here measures whether a provider would correct a bill.
- **Circularity of the baseline.** The rule decider and the case generator encode the same rules, so the rules' 24/24 says little on its own. A reviewer can see this from the code, but cannot measure how much it inflates confidence.
- **Model behaviour over time.** Results are for `qwen2.5:7b` (Ollama ID 845dbda0ea48) at temperature 0 on one laptop. A different model version or machine may behave differently.
- **Whose work it is.** Claude wrote the tests and the implementation at the builder's request (SOURCES.md, CONTRACT.md). A reviewer can read that disclosure but cannot verify the builder's understanding. Only questioning the builder can.
