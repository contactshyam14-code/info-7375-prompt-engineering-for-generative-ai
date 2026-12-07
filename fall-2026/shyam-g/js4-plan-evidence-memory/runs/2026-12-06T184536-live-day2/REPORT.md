# Run 2026-12-06T184536-live-day2

- started: 2026-12-06T18:45:36-05:00
- kind: live fetch
- Claude (S7): claude -p, tool-less
- state/seen.json now v4 (472 postings); notes now v4 (50 entries)

## W-A (greenhouse-formlabs)
- memory version read: v2
- summary (claims, checked below): `{"listed": 278, "new_to_memory": 88, "still_listed": 190, "missing_from_list": 60, "confirmed_gone": 15, "kept_by_filter": 5}`
- diff sizes: `{"baseline": false, "new_to_memory": 88, "still_listed": 190, "missing": 60}`
- memory write: [{'read': 2, 'result': 'StaleWrite (found v3)'}, {'read': 3, 'result': 'committed v4'}]
- notes write: [{'read': 3, 'result': 'committed v4'}]
- budget used: {'requests': 17, 'claude_calls': 3}
- S7 skipped for 8359876: budget max_claude_calls
- S7 skipped for 8403504: budget max_claude_calls
- checks (claim type, verdict: n): count supported: 2; live insufficient: 2; live supported: 1; location supported: 3; pay supported: 3; recently_published supported: 3; remote supported: 3; work_auth supported: 3
  - INSUFFICIENT: live id=8382840 claimed=true :: budget: live check not run
  - INSUFFICIENT: live id=8405970 claimed=true :: budget: live check not run

## W-B (lever-spotify)
- memory version read: v2
- summary (claims, checked below): `{"listed": 110, "new_to_memory": 48, "still_listed": 62, "missing_from_list": 24, "confirmed_gone": 15, "kept_by_filter": 0}`
- diff sizes: `{"baseline": false, "new_to_memory": 48, "still_listed": 62, "missing": 24}`
- memory write: [{'read': 2, 'result': 'committed v3'}]
- notes write: [{'read': 2, 'result': 'committed v3'}]
- budget used: {'requests': 16, 'claude_calls': 0}
- checks (claim type, verdict: n): count supported: 2

## Interleave trace (S9/S10 reads)
```
2026-12-06T18:45:52.487-05:00 W-B read v2
2026-12-06T18:45:52.503-05:00 W-B read v2
2026-12-06T18:46:04.730-05:00 W-A read v2
2026-12-06T18:46:04.787-05:00 W-A read v3
```
