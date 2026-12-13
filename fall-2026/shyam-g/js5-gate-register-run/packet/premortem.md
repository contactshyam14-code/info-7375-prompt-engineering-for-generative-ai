# 6. Premortem

Lead entry: **the controlled failure**, predicted before the gate code existed, chosen by me from Claude's options:
"dead posting, valid yes". Prediction, trigger and result are in [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md).
Outcome: matched. The predicate held, the live check got a 404, and nothing was published.

| Failure | How it would show | Detection | Owner | Response | Residual risk |
|---|---|---|---|---|---|
| **Dead posting, valid yes** (lead) | approved shortlist contains a closed job | act-time live check, 404 | owner | refuse; rebuild; re-review | posting closes after the act, or a board returns 200 for closed jobs |
| Stale state / changed posting | approved content ≠ current content | fingerprint (file) + live-check hash (source) | owner | refuse; re-propose | content changes after the act |
| Reused approval | old yes applied to a new list | fingerprint mismatch | gate code | refuse | none known in code; tested |
| Invalid call / host | GET to a host off the list | policy before every request; livecheck's own allow-list | gate code | refuse | a listed host serves something unexpected |
| Injection in a posting | posting text tries to steer ranking | rules read fields, not instructions (evalset F-INJECT caught by location) | owner (review) | — | text that does not need instructions to fool keywords (F-STUFF still fools it) |
| Duplicate action | same proposal published twice (e.g. two partial approvals) | file name = fingerprint prefix + approval time; opened with `x` (fails if it exists) | gate code | the second publish fails instead of overwriting (fixed after review finding 9; before that, it silently overwrote) | the same job at two locations is still listed twice |
| Privacy exposure | real résumé or someone's data in the repo | data boundary; name/email scan | owner | `git rm` | regex can miss names (REGISTER §1) |
| **Misleading success** | a high skip rate that reflects the board, not judgment | report skip rate two ways + evaluation set | owner | read rate (b) and the evalset | a 98.9% skip rate looks good no matter what |
| Empty board read as "all gone" | memory marks everything closed | empty-list warning in the proposal | owner | nothing proposed from it | JS4's memory code would still treat it as all missing; not re-run in JS5 |
| Simulated approval mistaken for real | a demo yes publishes for real | non-interactive review forces `simulated: true`; act needs `--allow-simulated`; output labeled | gate code | refuse without the flag | anyone with a terminal can type my name: a name is not authentication |

JS4's premortem (lost update between two watchers) is [PREMORTEM.md](../../js4-plan-evidence-memory/premortem/PREMORTEM.md),
and its result was confirmed there. The failure demonstrated here is analyzed in the [audit note](audit-note.md).

## Links

| link | claim | phrase in target |
|---|---|---|
| ../CONTROLLED-FAILURE.md | prediction matched | Prediction vs. outcome |
| ../../js4-plan-evidence-memory/premortem/PREMORTEM.md | JS4 predicted a lost update | Lost update |
| audit-note.md | the demonstrated failure is audited | controlled failure |
