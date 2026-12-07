# Run 2026-12-06T184502-SEEDED-day1-2026-11-10

- started: 2026-12-06T18:45:02-05:00
- kind: SEEDED (saved 2026-11-10 responses from JS2; no network)
- Claude (S7): claude -p, tool-less
- state/seen.json now v2 (336 postings); notes now v2 (13 entries)

## W-A (greenhouse-formlabs)
- memory version read: v0
- summary (claims, checked below): `{"listed": 250, "new_to_memory": 0, "still_listed": 0, "missing_from_list": 0, "confirmed_gone": 0, "kept_by_filter": 11}`
- diff sizes: `{"baseline": true, "new_to_memory": 0, "still_listed": 0, "missing": 0}`
- memory write: [{'read': 0, 'result': 'StaleWrite (found v1)'}, {'read': 1, 'result': 'committed v2'}]
- notes write: [{'read': 1, 'result': 'committed v2'}]
- budget used: {'requests': 0, 'claude_calls': 3}
- S7 skipped for 8334912: budget max_claude_calls
- S7 skipped for 8335124: budget max_claude_calls
- S7 skipped for 8335610: budget max_claude_calls
- S7 skipped for 8103603: budget max_claude_calls
- S7 skipped for 8311099: budget max_claude_calls
- S7 skipped for 8368295: budget max_claude_calls
- S7 skipped for 8372071: budget max_claude_calls
- S7 skipped for 8249069: budget max_claude_calls
- checks (claim type, verdict: n): count supported: 1; live insufficient: 3; location supported: 3; pay supported: 3; recently_published supported: 3; remote supported: 3; work_auth insufficient: 2; work_auth supported: 1
  - INSUFFICIENT: live id=8074475 claimed=true :: live check not run (SEEDED)
  - INSUFFICIENT: work_auth id=8074475 claimed="not_stated" :: raw/greenhouse-formlabs.json id=8074475 source mentions it but neither grants nor denies: ['Regular sponsored professional development opportunities']
  - INSUFFICIENT: live id=8249635 claimed=true :: live check not run (SEEDED)
  - INSUFFICIENT: live id=8281472 claimed=true :: live check not run (SEEDED)
  - INSUFFICIENT: work_auth id=8281472 claimed="not_stated" :: raw/greenhouse-formlabs.json id=8281472 source mentions it but neither grants nor denies: ['Regular sponsored professional development opportunities']

## W-B (lever-spotify)
- memory version read: v0
- summary (claims, checked below): `{"listed": 86, "new_to_memory": 0, "still_listed": 0, "missing_from_list": 0, "confirmed_gone": 0, "kept_by_filter": 0}`
- diff sizes: `{"baseline": true, "new_to_memory": 0, "still_listed": 0, "missing": 0}`
- memory write: [{'read': 0, 'result': 'committed v1'}]
- notes write: [{'read': 0, 'result': 'committed v1'}]
- budget used: {'requests': 0, 'claude_calls': 0}
- checks (claim type, verdict: n): count supported: 1

## Interleave trace (S9/S10 reads)
```
2026-12-06T18:45:03.379-05:00 W-B read v0
2026-12-06T18:45:03.632-05:00 W-B read v0
2026-12-06T18:45:29.142-05:00 W-A read v0
2026-12-06T18:45:29.157-05:00 W-A read v1
```
