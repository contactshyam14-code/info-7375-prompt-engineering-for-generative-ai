# Evaluation: heldout / rules

- Run at: 2026-12-16T20:40:28+00:00 · mode: rules (no model) · model: none (rules)
- Seal: seal verified
- Cases: 10 · completed: 10/10
- **Recall:** 12/12 planted issues found (100.0%, 95% CI 76–100%); target ≥ 0.8
- **False flags:** 0 of 76 lines checked (0.00 per case, 95% CI per line 0–5%); target ≤ 1.0 per case
- Meets both targets: **yes**
- **Claims refused by the arithmetic check** (run stopped before any letter): 0 case(s)
  (Accepted false flags above count only claims that passed the check; a refused claim ends the case.)
- Lines cleared against the arithmetic (disagreements): 0
- Tokens: 0
- Time per case: mean 0.0 s, median 0.0 s, max 0.0 s (wall clock on this computer)
- Exits: complete=10

| Rule | Found / planted |
|---|---|
| balance_billing | 2/2 |
| duplicate_charge | 2/2 |
| not_on_eob | 2/2 |
| possible_surprise_bill | 2/2 |
| total_mismatch | 2/2 |
| units_mismatch | 2/2 |

| Case | Exit | Found/expected | False-flag lines | Steps | Tokens |
|---|---|---|---|---|---|
| case-heldout-001 | complete | 0/0 | - | 14 | 0 |
| case-heldout-002 | complete | 2/2 | - | 18 | 0 |
| case-heldout-003 | complete | 0/0 | - | 10 | 0 |
| case-heldout-004 | complete | 2/2 | - | 14 | 0 |
| case-heldout-005 | complete | 1/1 | - | 16 | 0 |
| case-heldout-006 | complete | 2/2 | - | 12 | 0 |
| case-heldout-007 | complete | 1/1 | - | 20 | 0 |
| case-heldout-008 | complete | 2/2 | - | 18 | 0 |
| case-heldout-009 | complete | 2/2 | - | 14 | 0 |
| case-heldout-010 | complete | 0/0 | - | 16 | 0 |

Synthetic cases only. See packet/04-plan.md 'What this sample can and cannot show'.
