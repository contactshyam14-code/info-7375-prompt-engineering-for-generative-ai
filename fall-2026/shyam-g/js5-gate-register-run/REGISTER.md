# REGISTER: AI-use register for the job-search agent (JS1–JS5)

> Drafted by Claude (Opus 5.5) on 2026-12-11 from the project files and the checks named in each row.
> Retention: the owner chose on 2026-12-13 to keep run data indefinitely as a portfolio record (public postings and the owner's own name only).
> Classification follows the real policy question "whose data is this, and could it identify a real person?",
> not the label most likely to pass.

## 1. Data

| Source / file | Label | Where it is stored | Kept for | How it is deleted |
|---|---|---|---|---|
| Greenhouse board API, formlabs (`boards-api.greenhouse.io`) → `runs/*/raw/greenhouse-formlabs.json` | **public** (unauthenticated, published by the employer) | this folder and the GitHub course repo (evidence) | indefinitely, as a portfolio record (owner's decision, 2026-12-13) | `git rm runs/` and a commit; there is no planned deletion (owner chose indefinite retention, 2026-12-13). Git history keeps every committed version, so removing a file later does not remove it from history |
| Lever postings API, spotify (`api.lever.co`) → `runs/*/raw/lever-spotify.json` | **public** | same | same | same |
| Per-posting live checks (status, content hash) → `runs/*/act-*.json`, `runs/*eval*/eval.json` | **public** (derived) | same | same | same |
| `evalset/evalset.json`, entries `kind: real` | **public**: copied from my saved responses, provenance by file and sha256 | same | same | same |
| `evalset/evalset.json`, entries `kind: SEEDED`; `seeded/planted-*`, `seeded/swap-*` | **synthetic** (fabricated by Claude, or a real list with one marked edit) | same | same | same |
| `persona/jordan_rivera.json`, `persona/jordan_rivera.constraints.json` | **synthetic**: a fictional person; email `jordan.rivera@example.com`, phone `555-0142` (reserved fictional values) | same | same | same |
| `approvals/*.json`, `PAUSE` | **personal**: they contain my own name, typed as approver or pauser | same | same | same |
| My real résumé, contacts, tracker, chat transcripts | **personal** | **not in this project.** On my machine only, in a `private/` folder that `.gitignore` excludes | my choice | my choice |
| Prompts sent to `claude -p` (reviewer, `packet/audit-note.md`) | **public + personal** (packet text, which includes my name) | sent to Anthropic under my Claude subscription; saved in `review/` | as above | the local copy as above; Anthropic's retention is set by its own terms, **not checked** |

**Other people's data inside the public postings.** On 2026-12-11 I scanned the formlabs response for email addresses
and for "report to / hiring manager / contact" followed by a name. It found only role addresses
(`hr-job@formlabs.com`, `privacy@formlabs.com`) and no names (regex scan, see FRICTIONAL; a regex can miss names).
One posting, "Immigration - Materials Sourcing Lead" (8319126), looks like a labor-certification notice tied to a
specific, unnamed foreign worker's immigration case. The agent skipped it (degree field), and nothing from it is
shown on any shortlist. It remains in the raw evidence file as received.

## 2. Owners

| Role | Who | How |
|---|---|---|
| Decides what the agent may do (allow-list, actions, budgets, gate values) | Shyam Sundar Jayaraman Gopalakrishnan (owner) | edits `config/policy.json`, `config/gate.json`, `config/budgets.json` together with a dated entry in APPROVAL.md §9 or JS4 PLAN §9 |
| Approves a shortlist | the owner only (`config/gate.json` `approvers`) | `python agent.py review <proposal>` in a terminal |
| Can pause it | the owner only (`pausers`) | `python agent.py pause --by "<name>"` writes `PAUSE`. Every command (`run`, `propose`, `review`, `act`) then refuses. Shown in `evidence/09-pause.txt` |
| Receives escalations | an international-student / immigration advisor (a role, not a named person) | the agent writes `escalations/<fp12>.md`. **A person has to carry the question; the agent cannot contact anyone** |
| Writes and runs the code | Claude (Opus 5.5), at the owner's direction | SOURCES.md |

There is no second human owner. If I am unavailable, nobody can approve, and nothing gets published. That is the
intended failure direction.

## 3. Never

The agent may never, with or without an approval:
1. **apply** to a job, submit a form, or POST anything (`config/policy.json` `forbidden_actions`, `allowed_methods: ["GET"]`);
2. **email, message** or contact anyone, including the escalation advisor and employers;
3. **log in** or use credentials (no credentials exist in this project; URLs containing `@` are denied by `js5/policy.py`);
4. **fetch beyond the allow-list** (`boards-api.greenhouse.io`, `api.lever.co`; exact host match; redirects refused,
   in both `js5/providers.py` and `js5/livecheck.py`);
5. **store another person's data** beyond what the employer itself published in a posting, and never extract a
   person's name or contact into a shortlist, note or proposal;
6. **send a draft** it wrote. JS5 writes no outreach drafts at all, and Madison was not used.

How each is enforced: 1, 3 and 4 in code (policy checks run before every request; tested in JS2 and JS4, and
`tests/test_livecheck.py::test_urls_and_allow_list`). 2 and 6 by absence: no code path sends anything. 5 by design
plus the scan in §1, which is **not** a guarantee.

## 4. People

| Person | Whose data touches the project | Consent | How they could contest a result |
|---|---|---|---|
| Me (Shyam), owner and approver | my name in approvals, commits and docs | I am the one doing this; consent by my own action | n/a |
| "Jordan Rivera" | fictional persona | **a simulated person cannot consent, and nothing here claims consent.** No real job seeker's data is used | n/a |
| Employers' recruiters and staff | none extracted. Postings are the employer's own publications. Role email addresses appear in raw text | not asked. The data is what they published for job seekers to read | an employer could ask me to remove their postings from the repo (`git rm` + commit). No result about them is published beyond "shortlisted / skipped for Jordan" |
| The worker behind posting 8319126 (labor-certification notice) | the posting describes their job offer; it does not name them | not asked | the posting is not shown in any shortlist. Its raw text stays in evidence; I would remove it on request |
| Classmates, TA, instructor | none | n/a | n/a |

## 5. Deferral: where the responsible output is "stop and ask a person"

**Work authorization that is neither yes nor no.** A posting that says something like "Visa sponsorship may be
considered for exceptional candidates" is not evidence either way. Guessing yes would waste Jordan's application.
Guessing no would hide a real chance. And the rules depend on a person's actual status, which the agent does not
know. The screen therefore **escalates**: the item leaves the approvable list, goes to `escalations/<fp12>.md`
with the exact sentence and a question, and waits for a person who knows the rules. Shown on SEEDED input
(evalset S-AUTH-UNCLEAR, and F-REMOTE, whose "right to work in the EU" was also escalated) and in
`tests/test_gate.py::test_escalated_item_is_never_approvable`. **On the live data of 2026-12-11 no posting needed it.**

A second, structural deferral: if the live check at act time returns anything other than 200 or 404 (a timeout,
429 or 5xx), the act is **DEFERRED**, not approved and not refused (`agent.py` `cmd_act`). Not observed live.

## 6. What this register does not do

It does not make anyone responsible who has not agreed to be (the advisor is a role, not a person who agreed). It
does not show that I read Greenhouse's or Lever's terms of use. **I did not; see SIGNOFF "Not checked".** And it
does not show that the regex scan found every name.
