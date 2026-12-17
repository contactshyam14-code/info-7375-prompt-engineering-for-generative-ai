# CONTRACT — the gate device

The assignment asks for "the contract and tests you wrote before Claude implemented."

**What actually happened (2026-12-15):** the builder asked Claude to write the tests ("finish all by yourself"). **Claude wrote every test in `tests/`**, from this checklist and the packet, and they were committed while they failed, **before any implementation code existed**. The ordering (test first) holds. The authorship does not meet the assignment's "you wrote": the builder accepted the checklist and the packet decisions but did not write the test code. This is disclosed here and in SOURCES.md, and the builder should account for it in the sign-off.

Commit where the tests existed and failed: see `git log -- tests/`, the first commit touching `tests/test_*.py`.

## Behaviors to pin down (each one should become a test)

All ticked on 2026-12-17: each has at least one passing test in `tests/` (123 tests pass).
- [x] Input without the synthetic marker → `refused_not_synthetic`, with zero model calls ([02](packet/02-data-boundary.md#refusal-rule))
- [x] `load_case` rejects paths outside `data/cases/` ([03](packet/03-action-surface.md#tools))
- [x] The set of registered tools is exactly the set in the action-surface table ([03](packet/03-action-surface.md#things-it-can-never-do))
- [x] `flag_issue` rejects rules that are not in `policy_rules.json`
- [x] Dollar amounts in a letter come from the reconciliation, not from model text
- [x] A claimed amount that differs from the recomputed amount → `reconciliation_mismatch`, and the gate is never reached ([04](packet/04-plan.md#the-independent-check))
- [x] Each budget exit fires at its limit ([03](packet/03-action-surface.md#budget-also-enforced-in-code))
- [x] `submit_letter` is denied with no approval, with a refuse or defer decision, and when the hash does not match ([05](packet/05-gates.md))
- [x] No input at the gate → defer, never approve ([05](packet/05-gates.md))
- [x] Replay mode makes no network calls ([02](packet/02-data-boundary.md#what-leaves-the-machine))
- [x] `.gitignore` covers `.env`, `drafts/`, `outbox/`, `runs/` and `my-bills/`, and no path under `my-bills/` is tracked ([02](packet/02-data-boundary.md#sources-and-files))
- [x] `billright mine` refuses paths outside `my-bills/` and templates with the wrong columns ([02](packet/02-data-boundary.md#refusal-rule))
- [x] Own-bill mode writes only under `my-bills/out/` ([03](packet/03-action-surface.md#things-it-can-never-do))
- [x] Own-bill mode without `--live`: zero network calls, and a full offline report ([04](packet/04-plan.md#toolchain-planned))
- [x] G3 refused, deferred, or no input → zero network calls, and the run finishes with `RuleDecider` (F8) ([05](packet/05-gates.md#g3--send-to-the-model-api-own-bill-mode))
- [x] The request body differs from the approved `payload_hash` → send denied (F9)
- [x] `make clean` never touches `my-bills/`
