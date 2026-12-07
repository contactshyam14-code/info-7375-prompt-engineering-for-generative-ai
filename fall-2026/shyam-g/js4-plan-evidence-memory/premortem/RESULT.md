# Premortem result: what the design did

**Prediction** (`PREMORTEM.md`, committed 3cb70d7 at 18:38:59 on 2026-12-06, before any JS4 code): lost update.
Both watchers read version N; with the lock-held CAS, the second writer gets `StaleWrite` and rebases.

**Trigger** (SEEDED inputs, so both watchers see the same data every time):
`python run.py --seeded-day1 --interleave --no-claude --label SEEDED-premortem-trigger --state premortem/trigger`
`--interleave` makes each watcher wait at a barrier after reading the version and before writing, so both
read v0 before either writes. Output: `evidence/05-premortem-trigger-SEEDED.txt`; histories in
`premortem/trigger/state/seen.history.jsonl` and `premortem/trigger/notes/NOTES.history.jsonl`.

**What happened (2026-12-06 18:46:26 ET):**

| Store | First writer | Second writer |
|---|---|---|
| `state/seen.json` | W-A committed v1 | W-B `rejected_stale` (expected 0, found 1), re-read v1, rebased, committed v2 |
| `notes/NOTES.json` | W-B committed v1 | W-A `rejected_stale` (expected 0, found 1), re-read v1, rebased, committed v2 |

Nothing was lost: state holds 336 postings (250 formlabs + 86 spotify) and notes hold 13 entries (2 run
summaries + 11 kept postings). The same design with PLAN v0.1's check-then-replace lost 4 of 5 writes
(`review/evidence/verify-review-2026-12-06T181114.txt`).

**The failure also happened without forcing it**, in both real runs: W-A read v0 / v2 at S1, W-B committed
first, W-A was rejected and rebased (`state/seen.history.jsonl`, 18:45:29 and 18:46:04).

**Not shown:** a crash while holding the lock (the stale-lock breaker in `js4/memory.py` is untested by a
real crash); two separate processes (the watchers are threads); a second consecutive conflict in a real run
(shown only by `tests/test_memory.py::test_second_conflict_stops_without_saving`).
