# 05 — Gates

**Status:** draft written 2026-12-13, revised 2026-12-15 (G3 added), before any code.
**Previous:** [04-plan.md](04-plan.md) · **Next:** [06-premortem.md](06-premortem.md)

## G1 — Approve a dispute letter (the only gate that controls an outward action)

**When:** after `draft_letter` and before `submit_letter`. Planned in [04-plan.md](04-plan.md#the-loop).

**What the approver sees:** the gate CLI renders one screen, and the hash covers exactly this text:
1. Case ID and the fictional patient name.
2. Each flagged issue: bill line, EOB line, rule, **the amount recomputed by code**, and the model's one-sentence explanation, labeled "model's explanation".
3. The full text of the letter.
4. What the agent did **not** check, e.g. "lines marked unmatchable: 2", "medical necessity: never checked".
5. A footer: "Approving writes this letter to `outbox/` (in own-bill mode, `my-bills/out/outbox/`). It does not send it. You send it."

**Binding to what they saw:** `view_hash = SHA-256(rendered screen text)`. The approval record is:
```json
{"draft_id": "...", "view_hash": "...", "decision": "approve|refuse|defer",
 "reason": "free text, required for refuse/defer", "approver": "fictional or your initials",
 "decided_at": "ISO-8601"}
```
Before acting, `submit_letter` re-renders the screen from the **current** draft and state and recomputes the hash. If the hash differs from the approved `view_hash`, the action is denied. This covers an edited letter, a changed amount and a re-ordered issue list alike (failure case F6).

**Decisions:**
| Decision | Effect |
|---|---|
| approve | `submit_letter` is allowed once, for this hash |
| refuse | The draft is marked refused. Nothing goes to `outbox/`. The reason is recorded in the trace |
| defer | The draft is kept. `resume <draft_id>` shows the screen again, and the hash must match again |

**Not a gate:** a default. If the CLI gets no input (EOF, timeout, or a non-interactive shell), the result is **defer**, never approve. This is tested.

## G0 — Confirm what was read from an uploaded bill (added 2026-12-16, web UI)

**When:** after the local AI reads an uploaded bill and EOB (`/upload`), and before anything is audited.

**What the person sees:** every extracted row as editable cells, the text read from their files, and the code checks for each row. The checks:
- every amount must appear, as a number, in the uploaded text, which catches invented numbers;
- dates, codes and amounts must parse;
- on EOB rows, allowed must equal plan paid plus you owe;
- the place of service must be filled in, and a bill total row must be present.

**Binding:** the form carries the hash of the rows as shown. On confirm, the record in `my-bills/out/approvals/<scan>.json` stores:
- the shown hash and the confirmed hash;
- how many cells the person changed;
- every warning they accepted.

The run's trace also gets a `G0` event.

**Decisions:** confirm (the box *"I compared these rows with my paper bill and EOB"* is required), or leave the page. **Blocking problems**, such as an unparseable amount or a wrong date format, must be fixed first. **Warnings**, such as a number not found in the document, may be accepted, and each accepted warning is recorded.

**What G0 does not prove:** that the person actually compared the rows with their paper.

## G2 — Proceed past a refusal (deliberately not provided)
The marker refusal, the path and template refusals, and the out-of-scope refusal have **no override flag**. Real data enters only through own-bill mode, which is a separate command with its own folder and rules, not a bypass of evaluation mode. A clinical dispute would need a design change, not a human click. This is a choice about ownership: the builder owns these boundaries, not the runtime user.

## G3 — Send to the model API (own-bill mode)

**When:** own-bill mode with `--live`, before **every** model call. Without `--live`, G3 never appears and nothing is sent.

**What the patient sees:**
1. "The text below will be sent to Anthropic's API so the AI can explain the issues and help word a letter. Without this, you still get the full offline report."
2. **The exact payload**: the bill and EOB lines as they will be sent. The template has no name, address, or member-ID columns, so none are sent. If the patient typed such details into a free-text column, they show up here, where the patient can see them.
3. "Data sent to the API is handled under Anthropic's data policy, not this project's. By default it is deleted within 30 days, with exceptions." The screen links [privacy.claude.com/en/articles/7996866](https://privacy.claude.com/en/articles/7996866), checked on 2026-12-15. The details are in [02-data-boundary.md](02-data-boundary.md#deletion).

**Binding:** `payload_hash = SHA-256(exact request body)`. The API client is created only after the code checks that the request about to be sent has the approved hash. Any change, such as an extra line or a re-ordered prompt, means a new G3 prompt (failure case F9).

**Decisions:** approve (this payload only), refuse, or defer. **Refuse and defer are not failures:** the run continues with the rule-based decider and produces the offline report (failure case F8). No input → refuse.

## What the gate does not prove
- That the approver actually read the screen. The hash proves what was **shown**, not what was understood.
- That the approver is who they say they are. There is no authentication; this is a local CLI.
- That the patient is auditing **their own** bill, or has permission. G3 cannot check this.
- That nothing sensitive is in the payload. G3 only makes the payload **visible**. It does not redact it.
These limits belong in the audit note's Gap Account.

**G1 in the browser (2026-12-16):** the approval page shows the exact view text whose hash the decision binds to, and the form returns that hash. If the draft changed after it was shown, the decision is recorded as defer and nothing is written (`gate.record_g1`). Each check gets its own draft id, so a new check always needs a new approval.

**Design accepted 2026-12-15:** Claude proposed G1–G3 and the builder accepted them without changes. The builder must still be able to explain each gate (what is hashed, why no input means defer or refuse, and why G2 has no override) on camera and to a TA.
