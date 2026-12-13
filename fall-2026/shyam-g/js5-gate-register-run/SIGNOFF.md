# Sign-off: Job-Search Agent 5

> Template prepared by Claude on 2026-12-13. The facts in brackets come from the record. **Everything after
> "Checked" is mine to write; Claude does not sign, and nothing below is filled in for me.** If my evidence does
> not support signing, withholding is the honest result.

**Checked:** which properties, by which of my own tests (name them)
- I ran `agent.py review` myself, twice, in the terminal on 2026-12-13. Before approving, I opened and read the 3 posting
  links. **First attempt (15:12):** I pasted the whole "fingerprint: …" line, and the gate **refused** it ("typed
  fingerprint prefix does not match", `evidence/16`). **Second attempt (15:14):** I typed `52006546d05f`, and after the
  act (run by Claude on my request) the result was **APPROVED**, with 3/3 live checks at HTTP 200 and unchanged content
  (`evidence/17`, `approved/SHORTLIST-52006546d05f-2026-12-13T151408.md`).
- I did not run pytest, the evaluation set or the controlled failure myself; Claude ran them.

**How:** by hand / by a test I wrote before reading Claude's code / by recomputation / with Claude's help (say which parts)
- ‡ with Claude's help. Claude wrote all code, tests and runs. I chose the gate values, the failure prediction and the audit predictions [record: Claude wrote all code and 25 tests (SOURCES.md); `tools/check_claims.py` recomputes 19 claims; the reviewer was a Claude subagent (audit-note §9.2)]

**Cleared by:** who cleared which gate
- Shortlist approval gate, proposal `52006546d05f`: **me**, 2026-12-13 15:14 ET (`approvals/52006546d05f-2026-12-13T151408.json`, simulated: false); my 15:12 record was refused
- Act-time live check: mechanical (`js5/livecheck.py`); the result is in `runs/2026-12-13T131400-live-recovery-v1.0.2/act-*.json`
- Controlled-failure gate (SEEDED): refused by the live check, with a SIMULATED approval made by Claude (`evidence/07`)
- Escalation gate: not exercised on real data (0 escalated); SEEDED only

**Not checked:** at least three real items. Candidates from the record; keep, change or replace them:
- Greenhouse's and Lever's terms of use: not read for this assignment (REGISTER §6)
- the false-skip rate: only 3 keep-controls; Global Sourcing Manager may be a false skip (APPROVAL §10)
- F-STUFF and F-ITAR still fool the screen (CLAIMS C7)
- whether the regex scan for names in the raw postings missed any (REGISTER §1)
- the spotify Lever board: empty since at least 2026-12-11; not investigated
- Claude's code, line by line: not reviewed ‡

**Not claiming:**
- that this would work for a real job seeker's search ‡
- that a matching fingerprint shows who approved or that they read the postings
- that the shortlist is good for a real person, or that any employer will sponsor a visa
- that a 98.9% skip rate reflects judgment (most of it is location and role)

**Signed or withheld:** **Withheld**: Shyam Sundar Jayaraman Gopalakrishnan, 2026-12-13.
Reason ‡: apart from running the approval myself and reading the 3 postings, I verified little; Claude wrote the code and ran the tests, and two test postings still fool the screen.
> ‡ = wording Claude offered as a sample on 2026-12-13; the owner adopted it as their answer without changes.

