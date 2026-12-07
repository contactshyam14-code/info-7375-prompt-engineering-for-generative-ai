# Run 2026-12-06T184625-SEEDED-premortem-trigger

- started: 2026-12-06T18:46:25-05:00
- kind: SEEDED (saved 2026-11-10 responses from JS2; no network) + INTERLEAVE trigger
- Claude (S7): not run (--no-claude)
- state/seen.json now v2 (336 postings); notes now v2 (13 entries)

## W-A (greenhouse-formlabs)
- memory version read: v0
- summary (claims, checked below): `{"listed": 250, "new_to_memory": 0, "still_listed": 0, "missing_from_list": 0, "confirmed_gone": 0, "kept_by_filter": 11}`
- diff sizes: `{"baseline": true, "new_to_memory": 0, "still_listed": 0, "missing": 0}`
- memory write: [{'read': 0, 'result': 'committed v1'}]
- notes write: [{'read': 0, 'result': 'StaleWrite (found v1)'}, {'read': 1, 'result': 'committed v2'}]
- budget used: {'requests': 0, 'claude_calls': 0}
- S7 (Claude) not run: --no-claude
- checks (claim type, verdict: n): count supported: 1

## W-B (lever-spotify)
- memory version read: v0
- summary (claims, checked below): `{"listed": 86, "new_to_memory": 0, "still_listed": 0, "missing_from_list": 0, "confirmed_gone": 0, "kept_by_filter": 0}`
- diff sizes: `{"baseline": true, "new_to_memory": 0, "still_listed": 0, "missing": 0}`
- memory write: [{'read': 0, 'result': 'StaleWrite (found v1)'}, {'read': 1, 'result': 'committed v2'}]
- notes write: [{'read': 0, 'result': 'committed v1'}]
- budget used: {'requests': 0, 'claude_calls': 0}
- S7 (Claude) not run: --no-claude
- checks (claim type, verdict: n): count supported: 1

## Interleave trace (S9/S10 reads)
```
2026-12-06T18:46:26.578-05:00 W-B read v0
2026-12-06T18:46:26.792-05:00 W-A read v0
2026-12-06T18:46:26.809-05:00 W-A read v0
2026-12-06T18:46:26.822-05:00 W-B read v0
```
