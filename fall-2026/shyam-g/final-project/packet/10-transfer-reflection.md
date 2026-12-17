# 10 — Transfer reflection

**Status:** evidence and the suggestion drafted by Claude on 2026-12-16. The builder's decision (narrow) and sign-off (signed, with limits) were chosen from options on 2026-12-17. The builder's decisions in the driver's seat are quoted from their own messages. The two reflection sections were not written by the builder.
**Previous:** [09-audit-note.md](09-audit-note.md)

## What I will hand to an agent more readily
*Not written by the builder. On 2026-12-17 the builder chose not to answer further reflection questions. Left empty rather than filled in by Claude, as the course AI policy requires.*

## What I will keep practicing
*Not written by the builder. On 2026-12-17 the builder chose not to answer further reflection questions. Left empty rather than filled in by Claude, as the course AI policy requires.*

## The driver's seat
**What Claude did:** wrote the tests, all of the code, the web app, and the drafts of most packet documents. It ran the evaluations in my environment (SOURCES.md, CONTRACT.md).

**The decisions that were mine,** in my own words from our sessions (quoted, dated):
- **The problem** (2026-12-13): *"go with the medical bill auditor"*, because *"people just pay bills without checking, wanted to help them."*
- **Legal safety over real data** (2026-12-15): *"nothing should cause me problem legally use open source data alone."*
- **Real-world use** (2026-12-15): *"the project should have a real life impact"*, which led to own-bill mode.
- **Handing over implementation** (2026-12-15): *"Finish all by yourself."*
- **A local AI instead of a paid API** (2026-12-16, kept on 2026-12-17): free, private, and *"running locally teaches me to learn about ai"*. Also *"lets stay local"* after no free Claude key was available.
- **Local only, not a cloud API** (2026-12-16): *"Yes, local only"* (the DeepSeek API rejected).
- **The controlled failure** (2026-12-17): *"go with the wrong amount failure."*
- **Scope** (2026-12-17): *"settle with PDF"* (photo scanning dropped).
- **The decision and the sign-off below**, chosen from options on 2026-12-17.

**Why those stay with a human:** not written out by the builder beyond the reasons quoted above.

## Sign-off
*Chosen by the builder from options on 2026-12-17: "Sign, with limits". The option read: "I sign for the synthetic-data results and the safety design, and state that I did not check real bills, Claude live, or every line of Claude's code."*

- **What I checked, and how:** not written out by the builder beyond the option above.
- **What I did not check:** real bills; Claude running live (no working API key); every line of Claude's code.
- **What I am not claiming:** that BillRight works on real bills, that any letter would succeed, or that the AI decider is reliable. These follow from the evidence above and match the limits in the chosen option.
- **Signed / withheld:** **Signed, with limits.**
- **Date:** 2026-12-17

## Evidence for the decision (from 07 and 09)
| | Rules (baseline) | Local AI `qwen2.5:7b` |
|---|---|---|
| Dev cases completed | 20/20 | 1/20 |
| Planted issues found (dev) | 24/24 (95% CI 86–100%) | 7/24 (29%, 95% CI 15–49%) |
| Accepted false flags | 0 | 0 |
| Unsupported claims stopped by the arithmetic check | 0 | 18 of 20 cases |
| Wrong claims that reached a letter | 0 | 0 |
| Scan of synthetic PDFs → audit (one pair) | n/a | Extraction 15/15 rows, 0 problems after the fixes; audit matched the ground truth |
| Held-out split (10 cases, run once on 2026-12-16) | 10/10 complete, 12/12 found, 0 false flags | 0/10 complete, 2/12 found (17%), 10 runs stopped by the arithmetic check |

**What the evidence supports:**
- **The safety design works on these cases.** Policy, the arithmetic check, the stop rules and the gates caught every problem observed.
- **The rule decider does the audit reliably on synthetic data.** It encodes the same rules as the generator, though, so this is a baseline, not proof.
- **The small local model is not reliable as the decider** (29% recall, mostly false alarms).
- **The same model did well at reading documents** in the one scan tested, *with* a person confirming the rows.

**What it does not support:** any claim about real bills, Claude, or larger models.

## Decision: ship / narrow / defer / stop, with reasons tied to evidence
> **Claude's suggestion (the builder decides): NARROW.** Keep the **rules** as the auditor, and keep the AI only where the evidence shows it helps and a human checks it:
> - **Narrow the AI's role to reading documents (scan extraction).** Every extracted row passes code checks and gate G0 before use. The one tested scan was correct.
> - **Don't use the local model as the decider.** The dev results (29% recall, 18 refused claims) say no. The independent check made those failures safe, but not useful.
> - **Keep own-bill mode as a tool for a person checking their own bill,** not an automated service. Nothing is sent without approval at G1.
> - **Defer** any claim about real bills until there is consented, real-world feedback and a held-out run.
>
> **Why not "ship":** there is no real-bill evidence, a stranger hasn't run it yet, and the AI decider failed its targets on both dev and held-out sets.
> **Why not "stop":** the rules plus gates meet the dev targets, and the scan-and-confirm flow solves a real problem.

- **Decision: NARROW.** Chosen by the builder from options on 2026-12-17.
- **Reasons** (the option as chosen): *"Keep rules as the auditor; use AI only to read PDFs, with a person confirming every row. Don't use the small model to decide."* The evidence is above: rules 12/12 vs. the local AI 2/12 on the held-out set, and every unsupported AI claim stopped by the arithmetic check.
- **What would change it:** not stated by the builder.
