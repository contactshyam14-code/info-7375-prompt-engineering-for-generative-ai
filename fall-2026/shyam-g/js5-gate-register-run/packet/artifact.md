# 8. Artifact (and its use)

**The artifact** is `approved/SHORTLIST-<fp12>.md`: a list for a person to read, written only when the gate and the
live check both pass. It carries the approver, the approval time, the expiry, each item's URL and live-check time,
and the note "sponsorship not stated: ask before applying" where it applies.

**Before my approval (Claude's runs, 2026-12-11 to 12-13):** no real shortlist existed. Every act Claude ran was on a SIMULATED
approval, and none published anything ([CLAIMS C14](../CLAIMS.md)). The proposal waiting for the owner's real review
was the recovery proposal `a7eb82b7446a` (`runs/2026-12-11T124422-recovery/proposal.json`). It **expired at 2026-12-13
12:43 ET before I reviewed it**, and the gate refused it on the real clock (`evidence/11`). A new live run at 13:10
produced `e5b69f75a3d2` (`runs/2026-12-13T131006-live-recovery/proposal.json`, expires 2026-12-15 13:10 ET), with the
same 3 items and the same content hashes ([C18](../CLAIMS.md)). After the review, the screen changed to 1.0.2
(review finding 6), so the proposal was rebuilt from that same fetch with the current code: **`52006546d05f`**
(`runs/2026-12-13T131400-live-recovery-v1.0.2/proposal.json`, expires 2026-12-15 13:10 ET), with the same 3 items.
That is the one for my review:

| # | Posting | Location | Last live check |
|---|---|---|---|
| 1 | Materials Sourcing Lead (`greenhouse:formlabs:8382840`) | Somerville, MA | none yet for this proposal. The same posting and hash returned 200 at 2026-12-11 12:44:14 ET in the act on the **planted** proposal ([C13](../CLAIMS.md)); the act after my approval checks again |
| 2 | Materials Sourcing Lead (`greenhouse:formlabs:8382902`) | Boston, MA | as row 1 |
| 3 | FP&A Analyst (`greenhouse:formlabs:8074475`) | Somerville, MA | as row 1 |

Items 1 and 2 are one job posted at two locations, so the list holds **two distinct jobs**, not three. The agent does
not merge duplicates (see the [audit note](audit-note.md)).

**After my approval (2026-12-13):** my first record (15:12) was refused because the typed prefix was wrong
(`evidence/16`). The second (15:14) was **APPROVED**: 3/3 HTTP 200, content unchanged, published as
`approved/SHORTLIST-52006546d05f-2026-12-13T151408.md` (`evidence/17`, CLAIMS C20). This is the real artifact.

**Use.** The person reads each posting, checks the visa question with the employer, and decides whether to apply.
The agent's job ends at this file ([action-surface map](action-surface-map.md)).

**How to reproduce the artifact** (owner, before 2026-12-15 13:10 ET):
```powershell
.venv\Scripts\python.exe agent.py review runs\2026-12-13T131400-live-recovery-v1.0.2\proposal.json
.venv\Scripts\python.exe agent.py act runs\2026-12-13T131400-live-recovery-v1.0.2\proposal.json approvals\<the file review printed>
```
After expiry: `agent.py run --label live` and review the new proposal.

## Links

| link | claim | phrase in target |
|---|---|---|
| ../CLAIMS.md | simulated acts published nothing | No act run on a simulated approval published anything |
| ../CLAIMS.md | the 3 items were live at 12:44:14 | All 3 shortlisted postings returned HTTP 200 |
| action-surface-map.md | publish is a local file | Publish |
| audit-note.md | duplicates are not merged | duplicate |
