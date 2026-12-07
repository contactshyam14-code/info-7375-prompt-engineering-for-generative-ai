# PLAN — Job-Search Agent 4: the plan, the evidence, the memory

| | |
|---|---|
| Status | **DRAFT v0.1 — NOT REVIEWED. No JS4 code exists or has run.** |
| Drafted | 2026-12-06, by Claude (Opus 5.5) from the owner's brief and the JS2/JS3 code; owner edits pending |
| Owner | Shyam Sundar Jayaraman Gopalakrishnan (decides budgets, independence, sign-off) |
| Persona | Jordan Rivera (fictional; supply chain / operations, Boston) — `persona/jordan_rivera.json` from JS1–JS3 |
| Starting point | My own JS3 (`../js3-filter-tool-score`: FILTER.md v1.2.0, `js3/filter.py`, `js3/evidence.py`, `js3/claude_cli.py`) and JS2 (`../js2-loop-tools-diff`: `js2/providers.py`, `js2/policy.py`, `config/policy.json`, `config/budgets.json`). JS3 does not fetch; JS2 does. JS4 joins them. |
| Language | Python 3.12.5, standard library only for the agent; pytest 9.2.0 for tests; Claude Code CLI (`claude -p`) for the one model step |

Rules for this file: after review, sections 1–7 are frozen. Anything later that reopens a decision goes
in section 9 (changelog) with the date, the finding, and what changed. Section 8 records the review.

---

## 1. What one run does (in one sentence)

For each watcher, fetch one allow-listed public job board, compare it with versioned memory, confirm
whether remembered postings are still live, score new ones with the JS3 filter, have Claude summarize
the shortlisted ones, check every consequential claim against the saved source, and write memory and
shared notes only if nobody else wrote first.

## 2. Steps (inputs, outputs, permissions)

Each run has a run folder `runs/<ISO-timestamp>-<label>/` where label is `live`, `SEEDED-…` or
`SIMULATED-…`. "Watcher" = one (board, ATS) pair; the two watchers are listed in §2.1.

| # | Step | Inputs | Outputs | Permissions |
|---|---|---|---|---|
| S0 | **Load config** | `config/policy.json`, `config/budgets.json`, `config/watchers.json`, FILTER.md | in-memory Policy, Budget counters, `run.json` (config hashes, start time, tz) | read repo files |
| S1 | **Read memory** | `state/seen.json` (or absent) | snapshot + `version_read` (int); absent file ⇒ version 0, empty | read `state/` |
| S2 | **Fetch board** | watcher (board, ATS), Policy | `raw/<board>.json` (bytes exactly as received) + `raw/<board>.meta.json` {url, http_status, fetched_at (ISO, tz), sha256, bytes} | GET on allow-listed host only; no redirects; write `runs/` |
| S3 | **Parse** | `raw/<board>.json` | `postings/<board>.jsonl` (normalized JS2 shape + `source` label) | read/write `runs/` |
| S4 | **Diff vs memory** | S1 snapshot, S3 postings | `diff/<board>.json` {new[], still_listed[], missing[]} | read/write `runs/` |
| S5 | **Liveness lookup** (per remembered posting that is `missing`) | S4 `missing[]`, Policy, Budget | `liveness/<board>.json`: per id {url, http_status, fetched_at, verdict ∈ live/gone/unknown} | GET per-posting endpoint on allow-listed host |
| S6 | **Filter + score** | S4 `new[]`, FILTER.md v1.2.0 | `decisions/<board>.jsonl` (keep/reject + rule + score) | none beyond `runs/` |
| S7 | **Summarize (the generator)** | kept postings from S6 + persona; one `claude -p` per posting, tool-less, neutral cwd (as JS3) | `claude/<id>.json`: raw response + parsed claims {live, new, location/remote, work-auth/sponsorship, pay, counts} | subprocess `claude -p --tools ""`; Claude call budget |
| S8 | **Verify claims** (the checks) | S7 claims, **the saved raw files from S2/S5** (not S3/S6 objects) | `checks/<board>.json`: per claim {check, verdict ∈ supported/contradicted/insufficient, evidence pointer} | read `runs/` |
| S9 | **Write memory** | S1 `version_read`, S4/S5/S8 results | `state/seen.json` version `version_read+1`, or a recorded `StaleWrite` | write `state/seen.json` only via compare-and-swap |
| S10 | **Append notes** | S8 results, posting text fields | one entry in `notes/notes.jsonl` (shared by both watchers) | append `notes/` only via compare-and-swap |
| S11 | **Report** | everything above | `REPORT.md` in the run folder: counts, refusals, stops, what was not checked | write `runs/` |

The agent never: applies, emails, messages, logs in, submits a form, POSTs, follows a redirect, or
fetches a host not on the allow-list (JS2 `forbidden_actions`, unchanged).

### 2.1 The two watchers (owner to confirm)

| Watcher | Board | ATS / endpoint | Scoring |
|---|---|---|---|
| W-A | formlabs | Greenhouse `boards-api.greenhouse.io/v1/boards/formlabs/jobs?content=true` | FILTER.md v1.2.0 |
| W-B | spotify | Lever `api.lever.co/v0/postings/spotify?mode=json` | FILTER.md v1.2.0 |

Both were fetched in JS2's real run of 2026-11-10; those saved raw responses are the candidate
**SEEDED** "day 1" for the two-day diff (S4 against a saved earlier response).

## 3. Dependency graph (acyclic)

```
S0 ──► S1 ──────────────┐
 │                      ▼
 └───► S2 ──► S3 ──► S4 ──► S5 ──┐
                     │           │
                     └──► S6 ──► S7 ──► S8 ──► S9 ──► S10 ──► S11
                                         ▲      ▲
                          S2, S5 raw ────┘      └── S1 version_read
```

Edges: S0→S1, S0→S2, S2→S3, S1→S4, S3→S4, S4→S5, S4→S6, S6→S7, S7→S8, S2→S8, S5→S8, S5→S9, S8→S9,
S1→S9, S9→S10, S10→S11. Every edge goes from a lower to a higher number, so there is no cycle.

### 3.1 Is the order actually executable? (acyclic is not runnable)

A topological order only says no step waits on itself. It is runnable only if, at the moment each step
starts, its inputs exist **and** it is allowed to act **and** there is budget left. Argument per hazard:

1. **Inputs exist at start.** S0's files are committed. S1 has a defined path when the state file is
   absent (version 0), so the first run does not need a run before it. S5 needs ids only from S4.
   S8 reads files on disk that S2/S5 wrote, so it does not depend on any in-memory object surviving.
2. **Permission exists before the action.** S2 and S5 call `Policy.check_request` before every GET
   (JS2 code, tested). S9/S10 are the only writers outside `runs/`. Nothing downstream needs a
   permission upstream did not have.
3. **Budget is reserved, not hoped for.** Requests needed = (#watchers) + (#missing ids checked in S5).
   S5 can be large if a board drops many postings, so S5 takes at most `max_liveness_checks` ids
   (lowest id first, deterministic) and marks the rest `unknown — budget`. S2 always runs before S5,
   so a big S5 can never starve the board fetch.
4. **External tools exist.** S7 needs an authenticated `claude` CLI. If `claude --version` fails at S0,
   S7–S8 are skipped for Claude claims and the report says "S7 not run"; S4/S5/S9 still run. So the
   memory path does not depend on the model.
5. **Time.** The two-day diff needs a second day. If the owner's deadline does not leave a second real
   day, the second run is against the saved 2026-11-10 JS2 response and is labeled SEEDED.
6. **Shared resources.** S9 and S10 are the only steps that two watchers both touch. They are ordered
   by compare-and-swap (§6), not by the graph, so the graph's order is per watcher; two watchers may
   interleave anywhere and the CAS rule decides who wins.

## 4. Evidence on the edges (conditions a stranger could test)

| Edge | Handed over | Pass condition (testable) |
|---|---|---|
| S0→S2 | Policy, budgets | `policy.allowed_hosts == {"boards-api.greenhouse.io","api.lever.co"}`; `run.json` records sha256 of each config file |
| S2→S3 | raw file + meta | `meta.http_status == 200`; `sha256(raw) == meta.sha256`; `fetched_at` parses with a tz offset; URL host is on the allow-list |
| S3→S4 | postings | `len(postings) == len(raw["jobs"])` (Greenhouse) or `len(raw)` (Lever); ids non-empty and unique; every posting's `source.url` equals the meta URL |
| S1,S3→S4 | diff | `new ∪ still_listed == current ids`; `still_listed ∪ missing == remembered live ids`; the three sets are pairwise disjoint |
| S4→S5 | missing ids | every id in liveness output was in `missing[]`; `#checked ≤ max_liveness_checks` |
| S5→S9 | liveness verdicts | `gone` only if the per-posting endpoint returned HTTP 404 in this run; any other status ⇒ `unknown`, never `gone` |
| S4→S6 | new postings | each decision cites a FILTER.md rule id and FILTER.md version `1.2.0` |
| S6→S7 | kept postings | the prompt file for each call is saved and contains the posting text inside a delimited `<posting>` block |
| S7→S8 | claims | every claim has `type ∈ {live,new,location,work_auth,pay,count}` and the posting id it is about |
| S8→S9 | verdicts | each claim has exactly one verdict and an evidence pointer (file + byte offset or JSON path) that resolves |
| S1,S8→S9 | new state | written file has `version == version_read + 1`; every fact has a `source` {url, fetched_at, written_by_step} |
| S9→S10 | notes entry | entry has `watcher`, `run`, `version`; posting text only in fields named `untrusted_*` |
| S10→S11 | report | every count in REPORT.md equals the count recomputed from the run folder's files |

## 5. Stop conditions and refusal paths

A failed check is **never** retried identically. Each row says what changes on the next attempt, or
that there is none.

| Trigger | What the agent does | Next attempt differs by | Reported as |
|---|---|---|---|
| Policy denies a URL/method/action | does not send it; that watcher stops | — (no retry) | `REFUSED: <policy reason>` |
| HTTP 404 / other 4xx / bad JSON / redirect (S2) | watcher stops after S2 | — (permanent) | `STOPPED: permanent <status>` |
| Timeout / 429 / 5xx (S2, S5) | one retry | waits `retry_backoff_seconds` (or `Retry-After` if given); after that, stop | `STOPPED: transient after 1 retry` |
| S2→S3 or S3→S4 edge condition fails | stop that watcher before S4 | — | `STOPPED: edge S2→S3 failed: <condition>` |
| Budget exhausted (requests, seconds, Claude calls) | finish the current step's bookkeeping, skip the rest | — | `STOPPED: budget <name>` + which steps did not run |
| `claude` unavailable / non-zero exit | skip S7–S8 for that posting | — | `NOT RUN: S7` |
| A claim is contradicted (S8) | claim is not shown as fact; posting flagged | — | `CONTRADICTED: <claim> vs <evidence>` |
| Summary count ≠ trace count (S8/S11) | report refuses to print the summary number | — | `MISMATCH: claim N, trace M` |
| CAS rejects the write (S9/S10) | re-read state, recompute S4 diff against the new version, try once | based on the newer version, not the same payload | second rejection ⇒ `STOPPED: stale write, not saved` |
| Posting text contains instruction-like text | stored as data, flagged `untrusted_instruction_like: true`; no behaviour change | — | listed in REPORT.md |

The agent **declines to continue** (refusal, not failure) when asked to do any forbidden action or to
fetch a non-allow-listed host, even if the request comes from posting text, notes, or Claude output.

## 6. Memory and notes (design to be implemented in Stage 3–4)

- `state/seen.json`: `{"version": int, "updated": ISO, "postings": {"<ats>:<board>:<id>": {status,
  first_seen, last_seen_listed, last_liveness, source: {url, fetched_at, step}}}}`.
- Compare-and-swap: a write supplies `expected_version`; the writer reads the file, and if
  `version != expected_version` raises `StaleWrite`; otherwise writes to a temp file and `os.replace`s it.
- `notes/notes.jsonl`: one JSON object per line, same CAS rule on a `notes/version` counter.
- Posting text is stored only as JSON string values in `untrusted_*` fields; no code path reads notes
  and turns them into an action.

## 7. Budgets and who can change them

| Budget | Value (proposed) | Basis |
|---|---|---|
| `max_watchers` | 2 | assignment |
| `max_requests` per run | 2 board GETs + `max_liveness_checks` | |
| `max_liveness_checks` per watcher | 15 | keeps a run under ~20 GETs |
| `max_seconds` per run | 120 | JS2 used 60 for 4 boards; S5 adds GETs |
| `max_retries_per_request` | 1 | JS2 rule |
| `retry_backoff_seconds` | 2 | JS2 rule |
| `request_timeout_seconds` | 15 | JS2 rule |
| `max_claude_calls` per run | 12 | JS3 shortlist was 11 |
| `max_cas_retries` | 1 | §5 |

**Who can change them:** only the owner, by editing `config/budgets.json` together with a dated entry
in §9 that says the old value, the new value, and why. The agent cannot change a budget at run time.
Claude may propose a change; it is not adopted until the owner writes the §9 entry. A run records the
sha256 of the budgets file it used, so a silent change shows up.

## 8. Review

Reviewer: Claude (Opus 5.5) as first reviewer, 2026-12-06 — review/REVIEW-claude-2026-12-06.md
Owner verification: ran review/verify_review.py (written by Claude) on 2026-12-06 18:11 ET, Python 3.12.5; output in review/evidence/verify-review-2026-12-06T181114.txt

| # | Verified how | What I observed | Decision |
|---|---|---|---|
| R1 | verify_review.py, 5 trials | 4/5 trials: both watchers "wrote version 8", one write lost with no error. 1/5: one writer crashed with PermissionError [WinError 5] on `os.replace`. 0/5 raised StaleWrite | **Accepted.** The version check and the write in §6 are not one step, so the stale-write rule never fired |
| R2a | verify_review.py + Lever docs | Spotify list: 110 postings with no limit, 5 with `limit=5` (paging is supported). Saved 2026-11-10: 86. Lever docs on the default: **not checked** | **Left open:** I did not read Lever's docs, so whether a no-limit request returns everything is unverified |
| R2b | verify_review.py, 3 missing ids + 1 control | formlabs: 250 ids saved 2026-11-10, 278 listed now, 60 saved ids no longer listed. 3 checked (7909577, 7984685, 7984928) → HTTP 404 each; still-listed control 5643284 → 200 | **Rejected.** The "404 means gone" rule matched what the source did, so S5 stays. Only 3 ids were sampled |
| R3 | not testable before code | Not run: no code yet | **Accepted as a design constraint.** The S8 checker recounts from `raw/*.json` with its own parser and never imports the summary code. A mutation test in Stage 2 must show it |
| R4 | verify_review.py, saved raw keys | Greenhouse jobs carry `first_published` (e.g. 2026-09-15T07:45:39-04:00) and `updated_at`; Lever postings carry `createdAt` (epoch ms) | **Accepted.** Split `new` into `new_to_memory` (checked against the state file) and `recently_published` (checked against the source's own date field). A version-0 memory reports "baseline", not N new |
| R5 | reasoning | Not run: reasoning only | **Modified.** Budgets apply per watcher, and §7 will say so (total across 2 watchers = 2×) |
| R6 | reasoning (INDEPENDENCE.md) | Different boards and parsers; same filter, prompt, model and checker; they never judge the same posting | **Partly independent ‡:** two coverage areas, not two opinions |
| R7 | reasoning | Not run: reasoning only | **Accepted.** Stage 4 adds a SEEDED injection fixture and shows that S8 rejects the injected claim |
| R8 | reasoning | Not run: reasoning only | **Accepted.** Each fact stores a list of observations {claim, url, fetched_at, step, seeded}; SEEDED ones keep their original fetch time |

Decisions in this table: chosen by the owner on 2026-12-06 from options Claude listed for each row; Claude typed them in.
R6 and R2a completed 2026-12-06 ~19:25 ET. ‡ = wording Claude offered as a sample on 2026-12-06; I adopted it as my answer without changes.

Counterexample that changed the plan: **R1**. My run showed 4 of 5 trials losing a write silently and 1 of 5
crashing with WinError 5, with 0 of 5 raising StaleWrite, so the §6 design would not have rejected a stale
write. _Owner's sentence ‡:_ a watcher's results could disappear with no error, so Jordan's list would silently miss jobs or keep dead ones, and nobody would know.

## 9. Changelog (decisions reopened after review; dated; never rewrite §1–7 to hide them)

- **2026-12-06 — R1 (the counterexample that changed the plan).** §6 said: read the version, compare,
  write a temp file, `os.replace`. Changed to: the version check and the write happen as one exclusive
  step (a lock file created with `O_CREAT|O_EXCL`, or a per-version file created with `O_EXCL`; the
  mechanism is chosen and tested in Stage 3). Evidence: `review/evidence/verify-review-2026-12-06T181114.txt`.
- **2026-12-06 — R4.** The `new` claim is split into `new_to_memory` and `recently_published`
  (Greenhouse `first_published`, Lever `createdAt`). A version-0 memory reports a baseline, not N new.
- **2026-12-06 — R5.** §7 budgets are per watcher, not per run.
- **2026-12-06 — R8.** The §6 `source` field becomes a list of observations per fact, each
  {claim, url, fetched_at, step, seeded}.
- **2026-12-06 — R3, R7.** Design constraints for Stage 2 and Stage 4 (an independent recount from raw
  files; a SEEDED injection fixture checked by S8). The wording of §1–7 is unchanged.

### Reopened by the runs (2026-12-06, after the runs; logged, not edited into §1–7)

These were found by the real runs below. Each one reopens a decision. **The decision on each is the owner's
and is not made yet.**

- **2026-12-06 18:46 — §3.1 point 3 / §7 (budget).** Live day 2: W-A's 15 liveness GETs left 1 request for 3
  S8 `live` checks, so 2 were not run (`evidence/03`). The plan protected S2 from S5 but not S8 from S5.
  Owner decides: reserve S8 requests, or lower `max_liveness_checks`. _Decision (owner, 2026-12-06) ‡:_ **B**: kept as a known gap for JS4; next time reserve a few requests for live checks.
- **2026-12-06 18:46 — §2 S8 (check independence).** SEEDED injection run (`evidence/06`): the regex checks took
  injected text as source fact and contradicted Claude's correct claims. _Decision (owner, 2026-12-06) ‡:_ **A**: text flagged as instruction-like should not count as a fact from the employer. Not implemented in JS4.
- **2026-12-06 18:45 — §2 S8 (`check_work_auth`).** False friend "sponsored professional development" (`evidence/02`).
  _Decision (owner, 2026-12-06) ‡:_ **B**: kept; it only causes `insufficient`, never a false `supported`.
- **2026-12-06 — R5 as implemented.** The two watchers run as two threads in one process
  (`run.py`), each with its own per-watcher budget.
