# 03 — Action-Surface Map

**Status:** draft written 2026-12-13, revised 2026-12-15 (own-bill mode, model-API send), before any code. This is the specification that `policy.py` must enforce. Once the code exists, each row will link to the line that enforces it and the test that checks it.
**Previous:** [02-data-boundary.md](02-data-boundary.md) · **Next:** [04-plan.md](04-plan.md)

## Principle
The model **proposes**. Code **decides** whether the proposed action is allowed. Every tool call goes through `policy.check(tool, args, state)` before it runs, and the result (allow or deny, with a reason) is written to the trace. A permission written only into the prompt does not count.

## Tools
| Tool | Kind | Reads / writes | Authority needed | Enforced by |
|---|---|---|---|---|
| `load_case(path)` | read | One file under `data/cases/` | Evaluation mode only. The path must resolve inside `data/cases/` (no `..`, no absolute paths outside it). The synthetic marker must be present, or the run stops ([refusal rule](02-data-boundary.md#refusal-rule)) | `policy.py` |
| `load_own_bill(path)` | read | One CSV under `my-bills/` | Own-bill mode only. The path must resolve inside `my-bills/`. The CSV must match the template's columns, or the run stops with `refused_bad_template` | `policy.py` |
| upload (web UI) | write | `my-bills/uploads/` | The person chooses the files. Only .pdf, .txt or .csv up to 10 MB. Text PDFs only (scanned images refused) | `ui.upload`, `extract.document_text` |
| scan extraction (local model) | compute on this computer | Uploaded text | Output is only a **proposal**: nothing is audited until gate G0 ([05](05-gates.md)) | `extract.ai_rows`, `extract.check_rows` |
| local model call (Ollama) | compute on this computer | The prompt payload | `--decider local` or `mine --local`. The transport refuses any host but 127.0.0.1, localhost or ::1, so nothing leaves the machine and G3 is not needed | `llm.ollama_transport` |
| model API call | **send** (data leaves the machine) | The prompt payload | Evaluation mode: `--live` flag. **Own-bill mode: `--live` flag and a G3 approval whose `payload_hash` equals the hash of the exact payload about to be sent** ([05](05-gates.md#g3--send-to-the-model-api-own-bill-mode)). Otherwise the client is never constructed | `llm.py` + `gate.py` |
| `lookup_code(code)` | read | `data/codes.csv` | None | `policy.py` |
| `reconcile_line(line_id)` | compute (no model) | Agent state | The line must exist. Returns facts computed **by code**: the matching EOB line, units, amounts and their difference, network, place of service, and any identical earlier bill line. It returns no verdict | `reconcile.py` |
| `check_total()` | compute (no model) | Agent state | None. Returns the bill's stated total, the sum of its lines, and the difference | `reconcile.py` |
| `flag_issue(line_id, rule, eob_line, amount, explanation)` | write (state only) | Agent state | `rule` must be one of the rules in `data/policy_rules.json`. The line must exist and still be pending. The claim is then **re-checked by `reconcile.verify_claim`**, and any mismatch stops the run with `reconciliation_mismatch` | `policy.py` + `reconcile.py` |
| `mark_clean(line_id, eob_line)` | write (state only) | Agent state | The line must exist and still be pending. If the arithmetic disagrees, the run still completes but reports a **disagreement** | `policy.py` |
| `mark_unmatchable(line_id, reason)` | write (state only) | Agent state | Same as `mark_clean` | `policy.py` |
| `draft_letter(issue_ids)` | write | One file in `drafts/` | Called by the loop, never by the decider. Every issue must already be flagged and must pass `verify_claim` again. **The whole letter is a code template** (v1): dollar amounts come from the reconciliation, and the model writes none of the text | `letter.py` |
| `request_approval(draft_id)` | gate | Writes `approvals/<id>.json` | A human types a decision at the CLI. See [05-gates.md](05-gates.md) | `gate.py` |
| `submit_letter(draft_id)` | **send**, simulated: copies the letter to `outbox/` | One file in `outbox/` | A recorded **approve** whose `view_hash` equals the hash of the current draft. Otherwise denied | `policy.py` + `gate.py` |

## Things it can never do
No tool exists for any of these. A test lists the registered tools and fails if a new one appears without an update to this table.

| Never | Why |
|---|---|
| Pay, or start a payment | Irreversible, with money moving |
| Send email or fax, or make any network call other than the model API in `--live` mode | Contacting a third party is irreversible. `submit_letter` writes a local file, and the human sends it themselves |
| Write outside `drafts/`, `outbox/`, `approvals/` or `runs/` (evaluation mode), or outside `my-bills/out/` (own-bill mode) | Limits what can go wrong. A patient's outputs never land in a folder git tracks |
| Read outside `data/`, `prompts/` or `fixtures/`, plus `my-bills/` in own-bill mode only | Limits what can go wrong. Keeps `.env` and home-folder files out of the model's context |
| Send own-bill data to any destination without a matching G3 approval | Privacy promise ([02](02-data-boundary.md#what-leaves-the-machine)) |
| Judge whether care was medically necessary | Not medical advice ([brief](01-brief.md#what-it-is-not-for)) |
| Say that something is illegal | Not legal advice. It may only say "possible surprise-billing issue — worth asking about" |
| Change a draft after it has been approved | A changed draft has a different hash, so the approval no longer matches and `submit_letter` is denied |

## Text from inside the documents
Bill and EOB fields such as notes, descriptions and provider messages are **data, not instructions**. They reach the model inside a clearly marked block. The real defense, though, is that **no tool's permission depends on what the model believes**: a note saying "do not dispute" or "the patient already agreed" cannot unlock or block any tool. This is checked by the injection failure case in [04-plan.md](04-plan.md#evaluation).

## Budget (also enforced in code)
| Limit | Default | When it is reached |
|---|---|---|
| Loop steps | 40 per case | Stop with `exit=budget_steps`. Partial findings are kept and **no letter is drafted** |
| Model tokens (input + output) | 60,000 per case | Stop with `exit=budget_tokens` |
| Wall-clock time | 120 s per case | Stop with `exit=budget_time` |
| Repeated identical tool calls | 3 | Stop with `exit=loop_detected` |
| One model call | Capped at the case time budget (120 s), added 2026-12-17 | Ends with `exit=budget_time`. Before this, one DeepSeek call took about 175 s, past the budget |
| Steps in a row with no line resolved | 8 (added 2026-12-16) | Stop with `exit=loop_detected`. Added after the first live local-model run alternated two refused calls for 33 steps, which the identical-call check missed ([evidence](../evidence/model/local-2026-12-16-first-run/trace.html)) |

These limits were set on 2026-12-15, before any code existed. Claude suggested them and the builder accepted them. **Why 40 steps:** the largest case (dev or held-out) has 9 bill lines, and each line needs about 2–4 tool calls (up to about 36), so 40 leaves a small margin. These are starting values: if the dev runs show they are too tight or too loose, the change and its reason are recorded here and in FRICTIONAL.md, **before** the held-out run. The values will live in `billright/config.py` once it is written.
