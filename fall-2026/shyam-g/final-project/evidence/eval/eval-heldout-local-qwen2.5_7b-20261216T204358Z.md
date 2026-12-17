# Evaluation: heldout / local-qwen2.5_7b

- Run at: 2026-12-16T20:43:58+00:00 · mode: live+record · model: qwen2.5:7b
- Seal: seal verified
- Cases: 10 · completed: 0/10
- **Recall:** 2/12 planted issues found (16.7%, 95% CI 5–45%); target ≥ 0.8
- **False flags:** 0 of 76 lines checked (0.00 per case, 95% CI per line 0–5%); target ≤ 1.0 per case
- Meets both targets: **no**
- **Claims refused by the arithmetic check** (run stopped before any letter): 10 case(s) — flagged a line the arithmetic finds clean: 9, right line, wrong rule: 1
  (Accepted false flags above count only claims that passed the check; a refused claim ends the case.)
- Lines cleared against the arithmetic (disagreements): 0
- Tokens: 69986
- Time per case: mean 20.4 s, median 22.2 s, max 42.3 s (wall clock on this computer)
- Exits: reconciliation_mismatch=10

| Rule | Found / planted |
|---|---|
| balance_billing | 1/2 |
| duplicate_charge | 0/2 |
| not_on_eob | 0/2 |
| possible_surprise_bill | 1/2 |
| total_mismatch | 0/2 |
| units_mismatch | 0/2 |

| Case | Exit | Found/expected | False-flag lines | Steps | Tokens |
|---|---|---|---|---|---|
| case-heldout-001 | reconciliation_mismatch | 0/0 | - | 6 | 9893 |
| case-heldout-002 | reconciliation_mismatch | 0/2 | - | 2 | 3382 |
| case-heldout-003 | reconciliation_mismatch | 0/0 | - | 6 | 9771 |
| case-heldout-004 | reconciliation_mismatch | 0/2 | - | 2 | 3343 |
| case-heldout-005 | reconciliation_mismatch | 0/1 | - | 2 | 3348 |
| case-heldout-006 | reconciliation_mismatch | 1/2 | - | 4 | 6713 |
| case-heldout-007 | reconciliation_mismatch | 0/1 | - | 6 | 10143 |
| case-heldout-008 | reconciliation_mismatch | 0/2 | - | 2 | 3385 |
| case-heldout-009 | reconciliation_mismatch | 1/2 | - | 6 | 10014 |
| case-heldout-010 | reconciliation_mismatch | 0/0 | - | 6 | 9994 |

Synthetic cases only. See packet/04-plan.md 'What this sample can and cannot show'.
