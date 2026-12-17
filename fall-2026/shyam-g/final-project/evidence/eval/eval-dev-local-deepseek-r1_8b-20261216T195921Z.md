# Evaluation: dev / local-deepseek-r1_8b

- Run at: 2026-12-16T19:59:21+00:00 · mode: replay · model: deepseek-r1:8b
- Seal: not required (dev split)
- Cases: 20 · completed: 0/20
- **Recall:** 0/24 planted issues found (0.0%, 95% CI 0–14%); target ≥ 0.8
- **False flags:** 0 of 138 lines checked (0.00 per case, 95% CI per line 0–3%); target ≤ 1.0 per case
- Meets both targets: **no**
- **Claims refused by the arithmetic check** (run stopped before any letter): 0 case(s)
  (Accepted false flags above count only claims that passed the check; a refused claim ends the case.)
- Lines cleared against the arithmetic (disagreements): 0
- Tokens: 63943
- Time per case: mean 0.0 s, median 0.0 s, max 0.0 s (wall clock on this computer)
- Exits: loop_detected=4, no_recording=16

| Rule | Found / planted |
|---|---|
| balance_billing | 0/4 |
| duplicate_charge | 0/4 |
| not_on_eob | 0/4 |
| possible_surprise_bill | 0/4 |
| total_mismatch | 0/4 |
| units_mismatch | 0/4 |

| Case | Exit | Found/expected | False-flag lines | Steps | Tokens |
|---|---|---|---|---|---|
| case-dev-001 | no_recording | 0/2 | - | 2 | 3551 |
| case-dev-002 | loop_detected | 0/0 | - | 3 | 4594 |
| case-dev-003 | no_recording | 0/1 | - | 3 | 4921 |
| case-dev-004 | no_recording | 0/0 | - | 3 | 4839 |
| case-dev-005 | no_recording | 0/0 | - | 3 | 4904 |
| case-dev-006 | loop_detected | 0/2 | - | 3 | 4705 |
| case-dev-007 | loop_detected | 0/1 | - | 3 | 4407 |
| case-dev-008 | loop_detected | 0/1 | - | 3 | 5001 |
| case-dev-009 | no_recording | 0/2 | - | 2 | 3416 |
| case-dev-010 | no_recording | 0/2 | - | 0 | 0 |
| case-dev-011 | no_recording | 0/2 | - | 1 | 3389 |
| case-dev-012 | no_recording | 0/2 | - | 1 | 3307 |
| case-dev-013 | no_recording | 0/2 | - | 1 | 3042 |
| case-dev-014 | no_recording | 0/2 | - | 1 | 3371 |
| case-dev-015 | no_recording | 0/2 | - | 1 | 3429 |
| case-dev-016 | no_recording | 0/0 | - | 1 | 3243 |
| case-dev-017 | no_recording | 0/1 | - | 0 | 0 |
| case-dev-018 | no_recording | 0/0 | - | 0 | 0 |
| case-dev-019 | no_recording | 0/2 | - | 2 | 3824 |
| case-dev-020 | no_recording | 0/0 | - | 0 | 0 |

Synthetic cases only. See packet/04-plan.md 'What this sample can and cannot show'.
