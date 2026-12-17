# 07 — Evidence

**Status:** partly written, 2026-12-16. It holds only what has actually run. Every entry says who ran it.
**Previous:** [06-premortem.md](06-premortem.md) · **Next:** [08-artifact.md](08-artifact.md)

## Code inspection
- The registered tools equal the tools table in [03](03-action-surface.md#tools). This is checked by `tests/test_policy.py::test_registered_tools_match_the_action_surface_table`.
- No tool can pay, email or fax (`billright/policy.py`, `REGISTERED_TOOLS`). The only network access is in `billright/llm.py::_default_transport`, which is reached only in live mode after the G3 checks.

## Fixture output (rule decider, no model) — run by Claude on 2026-12-15 in the builder's environment
| Command | Observed |
|---|---|
| `pytest -q` | 64 passed |
| `billright eval --split dev --decider rules` | 20/20 complete; 24/24 planted issues found (95% CI 86–100%); 0 false flags in 138 lines (95% CI 0–3% per line). Saved as [evidence/eval/eval-dev-rules-20261216T051419Z.md](../evidence/eval/eval-dev-rules-20261216T051419Z.md) |
| `billright case data/cases/dev/case-dev-011.json`, answering `a` | Exit `complete`. Flags: balance_billing on B3 ($115.08) and not_on_eob on B4 ($77.00). G1 recorded "approve" with a view hash, and the letter was written to `outbox/`. Trace: 37 events |
| `billright eval` on a cp1252 console, before the fix | Crashed with `UnicodeEncodeError` on "≥". Fixed in `cli.entry`, with the regression test `test_console_output_survives_a_cp1252_windows_console` |

**What the dev result does and does not show:** the rule decider uses the same rules the generator used to plant errors, so a perfect score on synthetic cases is expected. It confirms that the loop, policy, arithmetic and scoring fit together. It says nothing about real bills, and nothing about Claude.

## Model output (live, with date and model ID) — run by Claude on 2026-12-16 in the builder's environment
**Model:** `qwen2.5:7b` (Apache-2.0) served by Ollama 0.40.22 on this laptop (Ryzen 7 4800H, GTX 1660 Ti, 16 GB RAM). Temperature 0, seed 7. **Claude was not run live**: no API key was available.

| Run | Observed |
|---|---|
| First live case (`case-dev-011`) | 33 steps, stopped by the 120 s time budget. The model called `flag_issue` with rule `"mark_clean"` 16 times, and policy refused every one. It alternated two calls, so the 3-identical-calls check never fired. Trace kept: [evidence/model/local-2026-12-16-first-run/trace.html](../evidence/model/local-2026-12-16-first-run/trace.html) |
| Fixes (dev tuning, before any held-out run) | A no-progress stop (8 steps), facts kept across refused steps, denial messages that list the valid rules, and prompt and schema wording for argument formats. Commit `f2fe0dc` |
| Reruns of `case-dev-011` | Run 2: `reconciliation_mismatch` (right rule and amount on B3, but the whole EOB record passed as `eob_line`). Run 3: B3 found, B4 cleared (reported as a disagreement). Run 4: both issues found, then `loop_detected` on TOTAL. Tuning stopped there |
| `billright eval --split dev --decider local --live --record` | **1/20 complete. Recall 7/24 (29%, 95% CI 15–49%). 18 cases stopped by the arithmetic check**: 17 flagged a line the arithmetic finds clean, and 1 named the wrong rule. No wrong claim reached a letter. Saved: [evidence/eval/eval-dev-local-20261216T145008Z.md](../evidence/eval/eval-dev-local-20261216T145008Z.md). Re-scored from the same saved rows to add the refused-claims measure; no model call was repeated. `case-dev-011` shows 30,817 s, most likely because the laptop slept mid-case |
| Replay of the same 20 cases from `fixtures/model/local/` | Same numbers, offline, with no model running. `case-dev-011` ends with `no_recording` because its live run had been cut by the time budget. Saved: [evidence/eval/eval-dev-local-20261216T145203Z.md](../evidence/eval/eval-dev-local-20261216T145203Z.md) |

**What this shows:** a small local model, used as the decider, mostly raises false alarms on clean lines. The arithmetic check caught every unsupported claim, so the safety design worked as intended. It also shows that the AI decider, at this size, **does not beat the rule-based baseline**: 29% vs 100% recall on dev.
**What it does not show:** anything about Claude, about larger models, or about real bills.


### Second local model: deepseek-r1:8b (MIT), 2026-12-16 — run by Claude in the builder's environment
- **Setup:** Ollama reports native tool calling, so BillRight used native tools. The model's `<think>` reasoning is recorded in the trace as `reasoning` events and never used in a letter. On this laptop the 6.0 GB model runs **30% on the CPU** (`ollama ps`).
- **First live dev run:** **crashed** on `case-dev-010`. One request exceeded the 300 s socket timeout, the error was not caught, and no report was written ([log](../evidence/model/deepseek-2026-12-16-crash/eval.log)). **Fix:** a model error now ends that case with `model_error` and the evaluation continues. The regression tests were written before the fix.
- **Second live dev run:** **interrupted** when the Claude session ended, before the report was written. 16 of 20 cases have recordings.
- **Replay of what was recorded** ([report](../evidence/eval/eval-dev-local-deepseek-r1_8b-20261216T195921Z.md)): **0/20 cases complete, 0/24 planted issues found, 0 flags of any kind.** 4 cases stopped as `loop_detected` (the same call 3 times in a row). 16 end with `no_recording`, because their live run was cut by the 120 s budget after 1–3 steps (a single step took up to about 175 s live).
- **What this shows:** on this hardware, with unchanged budgets, deepseek-r1:8b is too slow to finish a case and made no usable decision. **What it does not show:** how DeepSeek would do with more time, a bigger GPU, or reasoning turned off.

## Held-out evaluation (the one reported run) — run by Claude on 2026-12-16 in the builder's environment
Before running: `python scripts/seal_heldout.py --verify` → OK (sha256 `c74088e0…d3c6`, 10 files, unchanged since `3e375ae`). There were no earlier held-out runs or reports. Nothing was tuned afterwards.

| Decider | Cases complete | Issues found (of 12) | Accepted false flags (of 76 lines) | Runs stopped by the arithmetic check | Time per case | Report |
|---|---|---|---|---|---|---|
| Rules | 10/10 | **12/12** (95% CI 76–100%) | 0 | 0 | < 0.1 s | [eval-heldout-rules-20261216T204028Z.md](../evidence/eval/eval-heldout-rules-20261216T204028Z.md) |
| qwen2.5:7b, live and recorded | 0/10 | **2/12** (17%, 95% CI 5–45%) | 0 | 10 (9 flagged a clean line, 1 wrong rule) | median 22 s | [eval-heldout-local-qwen2.5_7b-20261216T204358Z.md](../evidence/eval/eval-heldout-local-qwen2.5_7b-20261216T204358Z.md) |

deepseek-r1:8b was **not** run on the held-out set: on this laptop it completed no dev case within the 120 s budget.
**Reading:** the held-out results match the dev results for both deciders, so the dev numbers were not a product of tuning. The rules meet both targets on synthetic cases, but they share logic with the generator, so this is the baseline. qwen fails the recall target, and the arithmetic check stopped all 10 of its unsupported claims before any letter.

## Human observation
None yet (stranger run, reviewer audit, demo).
