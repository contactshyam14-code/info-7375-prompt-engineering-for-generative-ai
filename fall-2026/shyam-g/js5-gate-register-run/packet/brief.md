# 1. Brief

**Need.** A job seeker (the fictional persona Jordan Rivera, entry-level supply chain / operations analyst, Boston
area, needs visa sponsorship) wants a short list of postings worth reading today, from employers' public job boards.
Without help, that means reading hundreds of postings, most of them the wrong city or the wrong job.

**Consenting owner.** Me, Shyam Sundar Jayaraman Gopalakrishnan, acting for the fictional Jordan. I run the agent,
approve its proposals, and can pause it. Jordan is simulated, and **a simulated person cannot consent**. Nothing in
this packet claims anyone's consent except mine for my own name in the records ([REGISTER §4](../REGISTER.md)).

**Affected people.** Jordan (simulated). In a real use, the job seeker is the person who would waste applications
or miss jobs. Employers' staff are affected only through their public postings being read ([REGISTER §4](../REGISTER.md)).

**Success condition (observable).** A file `approved/SHORTLIST-<fp12>.md` exists that (a) lists only items from one
proposal whose fingerprint matches an approval by a listed approver given before expiry, (b) for which every item
returned HTTP 200 with the approved content hash at act time, and (c) whose skipped postings and reasons can be
recomputed from `runs/<run>/evaluations.json` ([CLAIMS.md](../CLAIMS.md)).

**Unacceptable results.** A shortlist with a dead or changed posting marked approved. Any application, email or
message sent. A yes reused for a different list. A "skip rate" that cannot be recomputed.

**Non-purpose.** It does not apply, contact employers, rank people, judge whether a job is good for a real person,
or say anything about whether an employer will actually sponsor a visa.

**Decision scope.** Which postings go on today's list for a person to read, nothing more. The final choice to
apply stays with the person.

**When this workflow is inappropriate.** For any real person whose constraints are not in
`persona/jordan_rivera.constraints.json`. For authorization questions (they go to a person; see [gates](gates.md)).
And for boards not on the allow-list.

**Earlier versions of this brief:** JS1 contract ([CONTRACT.md](../../js1-contract-and-watch/CONTRACT.md)) set the
board, the fictional persona, and what the agent refuses. JS4 ([PLAN.md](../../js4-plan-evidence-memory/PLAN.md))
added two watchers and memory.

## Links (each one is a claim; `tools/check_links.py` checks that the phrase is in the target)

| link | claim | phrase in target |
|---|---|---|
| ../REGISTER.md | consent is not claimed for the simulated persona | a simulated person cannot consent |
| ../CLAIMS.md | skips are recomputed from evaluations.json | evaluations.json |
| ../../js1-contract-and-watch/CONTRACT.md | JS1 named a fictional persona | FICTIONAL persona |
| ../../js4-plan-evidence-memory/PLAN.md | JS4 had two watchers | The two watchers |
