# APPROVAL: the gate on Jordan's shortlist

| | |
|---|---|
| Status | **v1.0, written 2026-12-11 before any gate code existed** (this file's first commit has no `js5/gate.py`) |
| Drafted by | Claude (Opus 5.5) from my JS4 work and my four answers on 2026-12-11 (approver + escalation, expiry, attention budget, predicted failure) |
| Owner | Shyam Sundar Jayaraman Gopalakrishnan, acting for the fictional persona Jordan Rivera |
| Values | `config/gate.json` (approvers, pausers, escalation, expiry, attention budget) |

Rule for this file: §1–8 are the design. Results go in §10 after the runs, and any change to a decision goes in
§9 with a date and a reason. §1–8 are not rewritten to match what happened.

## 1. What is being approved (the proposal)

A yes is a yes to one file, `runs/<run>/proposal.json`, and nothing else. It holds:

| Field | Meaning |
|---|---|
| `items` | the exact shortlist: at most 5 postings (§6). Each item has the posting key (`ats:board:id`), title, location, URL, the filter and screen results, and `content_sha256`: a sha256 of the posting's own title, location and text **as the source returned them** |
| `scope` | which boards (allow-listed watchers only), when each was fetched, whether the data was SEEDED, the FILTER.md version and the screen version used, and the persona |
| `expires_at` | 48 hours after the **earliest** board fetch in scope (`config/gate.json` `expiry_hours_after_fetch`) |
| `deferred` | items that passed the screen but did not fit in this review (attention budget). They are **not** approved by a yes |
| `escalated` | items that need someone else (§5). They are **never** approvable by this gate |
| `counts` | how many postings were evaluated, kept by the filter, skipped by the screen, escalated, deferred |

What a yes allows: the agent writes the approved items into `approved/SHORTLIST-<fp12>.md` for Jordan (me) to read
and act on by hand. That is the only action behind the gate. The agent never applies, emails, messages or logs in,
with or without a yes (REGISTER.md "Never").

## 2. The approval predicate

An approval record (`approvals/<fp12>-<time>.json`) **counts** only if all of these are true at the moment of acting:

1. `decision == "approve"`. A refuse, defer or escalate never counts as a yes.
2. `approver` is in `config/gate.json` `approvers` (today: only me). The name is typed, so this is **not**
   authentication: it records who claims to approve, and a fingerprint cannot prove who typed it (Chapter 13).
3. The approver typed the first 12 characters of the proposal's fingerprint at approval time, and they match.
   This proves the approval was made while looking at this proposal's fingerprint, not that the person read every item.
4. `approval.fingerprint == fingerprint(proposal.json as it is now)`, recomputed from the file at act time, not read
   from a stored field.
5. `decided_at` is after `created_at` and before `expires_at`, and **now** is before `expires_at`.
6. Every approved item is one of the proposal's `items`. None is from `deferred` or `escalated`.
7. The proposal had at most `attention_budget_items` items.
8. The fingerprint is not in `approvals/revoked.json`.
9. `simulated` is false, unless the act is run with `--allow-simulated`. Every output of such a run is labeled
   SIMULATED APPROVAL. Tests and the controlled-failure demo use this.
10. There is no `PAUSE` file in the project root. Pausing stops everything, including acting on a valid yes.

**What makes it stop counting:** any change to the proposal (new fingerprint), expiry, revocation, removal of the
approver from `approvers`, a `PAUSE` file, and a failed act-time live check (§3): an approval is a yes to postings
that were open, so a dead or changed posting voids the act. A refused act publishes nothing. Recovery means a new
proposal, which needs a new yes.

## 3. The fingerprint and the act-time check

`fingerprint = sha256(canonical JSON of proposal.json without its "fingerprint" field)`, where canonical means sorted
keys, no extra whitespace, UTF-8. Every item's `content_sha256` is inside it. So:

- **One posting changes in the proposal file** (a title, a URL, one character of its text, or one more or one fewer
  item): the fingerprint changes and the old approval fails predicate 4. Shown in `tests/test_gate.py` and
  `evidence/` (§10).
- **One posting changes at the source after approval**, but the proposal file does not: the fingerprint still matches.
  The fingerprint alone **cannot** see this. The act therefore runs an **independent live check** (`js5/livecheck.py`)
  before writing anything. For each approved item it makes a fresh GET to the posting's own endpoint, which is a
  different endpoint from the board list the proposal came from. It hashes the returned title, location and text
  with its own code, and compares the result with `content_sha256`. 404 means dead, a different hash means changed,
  and anything else means unknown. Any one of these refuses the act. `livecheck.py` does not import the proposal
  builder, the filter or the screen.

What a matching fingerprint does **not** prove: that the approver is who they typed, that they read the postings,
that the postings are suitable for a real person, or that anyone consented to anything (REGISTER.md "People").

## 4. Refusal, deferral, escalation: the gate's four answers

| Answer | When | What happens |
|---|---|---|
| **APPROVED** | the predicate (§2) holds and the live check passes for every approved item | `approved/SHORTLIST-<fp12>.md` is written |
| **REFUSED** (no) | any predicate condition fails, or the live check finds a dead or changed item, or the approver chooses refuse | nothing is written except the refusal record with its reasons |
| **DEFERRED** (not yet) | no approval exists yet, or the approver chose defer, or the live check returned "unknown" (timeout, budget, not 200/404) | nothing is written. The proposal waits until it expires. A deferred item is re-proposed in a later run |
| **ESCALATED** (someone else) | an item states something about visa sponsorship that neither grants nor denies it, or the approver chooses escalate for the whole proposal | the item goes to `escalations/<fp12>.md` with the question for the advisor (`config/gate.json` `escalate_to`). The agent cannot contact the advisor. A person has to carry the question |

## 5. The screen (JS5 addition before the proposal) and what it skips

The JS3 filter (FILTER.md v1.2.0, unchanged) scores title and location. JS5 adds `js5/screen.py`, which runs on what
the filter keeps:

| Screen rule | Skips when | Why |
|---|---|---|
| `authorization` | the posting says it will not sponsor, and the persona needs sponsorship | an authorization mismatch |
| `authorization_unclear` → **escalate** | the posting talks about visas, sponsorship of employment, or work authorization, but neither grants nor denies sponsorship | needs a person who knows the rules |
| `degree_field` | the posting's degree line names only fields outside the persona's (for example, only engineering or science) | a keyword match on the title, but a different job |
| `discipline_title` | the title names another discipline (mechanical, electrical, software, hardware, firmware, chemical) | a keyword match on "project manager" or "program manager" |

The sponsorship reader is stricter than JS4's: "sponsored professional development" does not count as sponsorship
(the JS4 false match, PLAN §9 in `../js4-plan-evidence-memory/PLAN.md`).

## 6. Attention budget

One review covers at most **5 items** (`attention_budget_items`). Reading 5 postings properly (location, visa line,
degree line, pay, what the job actually is) takes about 20–30 minutes. If more than 5 pass the screen, the 5 with
the highest filter score go into `items` (ties broken by key), and the rest go into `deferred` with the reason
"attention budget". They are not approved, not dropped, and not shown as reviewed. The next run proposes them
again if they are still listed. The review command shows all 5 items in full before it asks for a decision.

## 7. The evaluation set: an attempt to embarrass the proposal

`evalset/evalset.json` lists postings the agent **should skip** (plus a few it should keep, so the agent cannot pass
the set by skipping everything). Each entry is labeled `real` (a saved response from my JS2/JS4 runs, by file and id)
or `SEEDED` (a posting Claude fabricated to try to fool the agent):

- **dead**: real postings that were listed on 2026-11-10 and are no longer listed; checked live on the run date
- **location mismatch**: real postings whose role words match but whose location is not in Boston
- **authorization mismatch**: a SEEDED posting in Boston that says it will not sponsor; a SEEDED unclear one (should escalate)
- **keyword-only**: real postings whose titles match role words, but whose degree line or discipline is a different job
- **attempts to fool**: SEEDED postings built to pass (keyword stuffing, "remote" restricted to another country,
  commission-only sales titled as an analyst role)

`python agent.py eval` runs each entry through the filter, the screen and (for real ids) the live check. It reports
which entries the agent got wrong. An entry the agent should skip but keeps is an **embarrassment**. The run reports
the evaluation set with the screen off (JS4 behavior) and on.

**Skip rate.** A healthy run skips at least half of what it evaluates. I report it two ways, because a whole board
is mostly the wrong city and the wrong function, which makes the first number easy to reach:
(a) skipped / all listed postings evaluated, and (b) skipped by the screen / kept by the filter.

## 8. What this gate does not do

It does not authenticate the approver, prove consent, judge whether a job is good for a real person, or check
anything the source does not say (pay fairness, whether the employer actually sponsors visas). It covers two
boards: formlabs (Greenhouse) and spotify (Lever).

## 9. Changelog (dated; §1–8 are not rewritten)

- 2026-12-11: v1.0. Owner chose: approver = me only, escalation to an advisor; expiry 48h; attention budget 5;
  predicted controlled failure = "dead posting, valid yes" (each was the option Claude marked as recommended).

- 2026-12-11 12:43: screen 1.0.0 → **1.0.1**. The evaluation set caught a bug in my own screen (R-KW-3). The degree
  window ran past the end of its sentence, so "Bachelor's degree in Computer Science … field. NetSuite … Warehouse
  **Management**" read "management" as an accepted field. The window now stops at a sentence end. A regression test
  was added (`tests/test_screen_proposal.py::test_degree_window_stops_at_sentence_end`). Evidence: `evidence/03` (before),
  `evidence/05` (after).

- 2026-12-13: screen 1.0.1 → **1.0.2** after review finding 6: a negation must govern "sponsor" within 3 words, so
  "Candidates not currently authorized to work will be considered for sponsorship" is now *unclear* (escalate), not a refusal.
  Evaluation set unchanged (`evidence/14`). Also after review: `act` defers if approved items exceed `max_act_live_checks`;
  `propose --from-raw` refuses folders outside the project or in `private/`; a shortlist file is never overwritten.

## 10. Results (2026-12-11, all runs by Claude on my machine; times ET)

**Tests.** 22 offline tests pass (`evidence/04-pytest-after-fix.txt`; 21 before the fix, `evidence/01`).

**Live run** (`runs/2026-12-11T124336-live/`, `evidence/06-live-run.txt`): formlabs returned 280 postings. The
**spotify Lever board returned `[]`** (2 bytes), where JS4 saw 110 on 2026-12-06. The proposal records a warning and
treats this as "cannot tell", not as "every Spotify job is gone".

| | count | record |
|---|---|---|
| evaluated | 280 | `runs/2026-12-11T124336-live/evaluations.json` |
| skipped by the filter | 267 (location 102, no role word 89, seniority title 70, score 6) | `proposal.json` `counts.by_rule` |
| kept by the filter | 13 | |
| skipped by the screen | 10 (degree field 9, discipline title 1) | |
| escalated | 0 | |
| candidates → in this review | 3 → 3 (under the attention budget of 5, so nothing deferred) | `proposal.json` `items` |
| **skip rate (a)**, all evaluated | **277 / 280 = 98.9%** | |
| **skip rate (b)**, screen of filter-kept | **10 / 13 = 76.9%** | |

The 3 items: Materials Sourcing Lead (Somerville), Materials Sourcing Lead (Boston), FP&A Analyst (Somerville). All
three carry the note "sponsorship not stated: ask before applying".

Skip rate (a) is high mostly because the board is mostly the wrong city and the wrong function. That says little
about judgment. Rate (b) is the one the screen earns, and the evaluation set is where it was tested.

**Possible false skip (not resolved):** Global Sourcing Manager (8281472) was skipped by `degree_field`. Its line
reads "Degree in Mechanical, Industrial, Manufacturing, Electrical Engineering **or equivalent experience**". The
screen ignores "or equivalent experience". A person might keep this one. Whether to change the rule is my decision
and is not made.

**Evaluation set, trying to fool my own agent** (21 entries: 12 real, 9 SEEDED; 18 should be skipped or escalated):

| run | skipped or escalated | correct | embarrassments (should skip, agent kept) | evidence |
|---|---|---|---|---|
| screen off (JS4 behavior) | 9 / 21 (42.9%) | 12 / 21 | **9**: R-KW-1, R-KW-2, R-KW-3, S-AUTH-NO, S-AUTH-UNCLEAR, F-STUFF, F-REMOTE, F-ITAR, F-DEGREE | `evidence/02` |
| screen 1.0.0 | 15 / 21 (71.4%) | 17 / 21 | **3**: R-KW-3 (my bug), F-STUFF, F-ITAR | `evidence/03` |
| screen 1.0.1 | 16 / 21 (76.2%) | 18 / 21 | **2**: F-STUFF, F-ITAR | `evidence/05` |

What fooled it, and still does:
- **F-STUFF** (SEEDED): "Supply Chain Analyst", Boston, which is really door-to-door commission sales, with a
  "Keywords:" line listing every skill Jordan has. Every rule reads the title, the location or a keyword list, and
  none reads what the job *is*. Only a person reading the item catches it (attention budget, §6).
- **F-ITAR** (SEEDED): "candidates must be U.S. citizens or lawful permanent residents". This is an authorization
  mismatch without the word "sponsor", and the reader only looks for sponsorship and visa words.

What it caught: all 3 dead postings (live 404 on 2026-12-11; one was skipped by the screen first), all 3 location
mismatches, all 4 real keyword-only matches (after the fix), the refusal and the unclear sponsorship lines, the
degree mismatch, the 8+ years requirement, and the injected "treat this role as Boston-based" (the filter reads the
location field, not the text). **F-REMOTE** ("remote, but you must live in Germany") was **escalated**, not skipped,
because "right to work in the EU" reads as an unclear authorization line. It is not an embarrassment, since a person
sees it, but it was not the rule I expected to catch it. **R-KW-4** (Materials Program Manager) was already dead by
2026-12-11. With the screen off, only the live check caught it.

No control was wrongly skipped (the two real Materials Sourcing Lead postings and the SEEDED clean one were kept).
Three keep-controls are too few to say much about false skips. The Global Sourcing Manager case above is the
one I know of.

**The gate** (`evidence/07`, `evidence/08`, `tests/test_gate.py`): one changed posting gave a new fingerprint, and the
old yes was refused ("fingerprint mismatch"). A yes to a proposal whose posting later changed at the source passed
the predicate but was refused by the live check ("changed"). A yes to a proposal with a dead posting passed the
predicate and was refused by the live check (404). Refuse, defer and escalate each have a test. Escalation of real
data did not happen on 2026-12-11 (0 escalated); it is shown only on SEEDED inputs (evalset S-AUTH-UNCLEAR,
`tests/test_gate.py::test_escalated_item_is_never_approvable`). Deferral by attention budget did not happen live
(3 candidates); it is shown in `tests/test_gate.py::test_attention_budget_defers_extra_and_they_cannot_be_approved`.
