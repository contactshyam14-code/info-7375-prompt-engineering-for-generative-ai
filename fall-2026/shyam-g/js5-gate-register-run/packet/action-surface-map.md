# 3. Action-surface map

Capability (what the code *can* do) separated from authority (what it is *allowed* to do, and who allows it).

| Action | Capability in code | Authority | External? Reversible? |
|---|---|---|---|
| GET a board list | `agent.py run` → `js5/providers.py` | policy allow-list, checked before every request | external read, no effect on the employer |
| GET one posting (live check) | `js5/livecheck.py` | its own allow-list copy; runs only inside `act` | external read, no effect |
| Read project files | anywhere under this folder | `js5/policy.py` `check_read` (read root = this folder) | local |
| Write `runs/`, `escalations/` | `agent.py` | none needed. Evidence only, never an action on the world | local; deletable |
| **Propose** a shortlist | `agent.py run/propose` → `proposal.json` | none: a proposal is not a decision | local |
| **Record** a decision | `agent.py review` → `approvals/*.json` | an approver typing their name + fingerprint prefix; non-interactive runs are forced to `simulated: true` | local |
| **Publish** the shortlist | `agent.py act` → `approved/SHORTLIST-<fp12>.md` | the gate predicate **and** the live check ([gates](gates.md)) | local file for a person to read; deletable |
| Pause / resume | `agent.py pause/resume` | listed pausers only | local |
| Apply, email, message, log in, POST | **no code path exists** | forbidden ([REGISTER §3](../REGISTER.md)) | would be external and irreversible, which is why it does not exist |

The most consequential capability is "publish", and even that is a local file. The irreversible actions
(applying, contacting) belong to the person and have no capability in code.

**Earlier version:** JS1's comparison of three action surfaces
([ACTION-SURFACE.md](../../js1-contract-and-watch/ACTION-SURFACE.md)) chose "the least autonomy that suffices": fetching
and state in plain code, the model only for judgment. JS5 keeps that (the screen is code). In JS5, Claude is used
only as a reviewer of this packet ([audit-note](audit-note.md)), not inside the agent.

The data that may flow through these actions is bounded by the [data boundary](data-boundary.md).

## Links

| link | claim | phrase in target |
|---|---|---|
| ../REGISTER.md | the never-list | apply |
| ../../js1-contract-and-watch/ACTION-SURFACE.md | JS1 chose the least autonomy | least autonomy that suffices |
| gates.md | publish needs predicate and live check | PREDICATE_HOLDS |
| data-boundary.md | data constrains the action map | Constraint on the action map |
