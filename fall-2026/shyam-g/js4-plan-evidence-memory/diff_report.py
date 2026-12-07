"""Two-day diff and fresh-is-not-true, read from the committed state versions (state/seen.v2.json = after
SEEDED day 1, state/seen.v4.json = after live day 2). Prints every fact with its source label.

  python diff_report.py state/seen.v2.json state/seen.v4.json
"""
import json
import sys

a = json.load(open(sys.argv[1], encoding="utf-8"))
b = json.load(open(sys.argv[2], encoding="utf-8"))
pa, pb = a["data"]["postings"], b["data"]["postings"]
print(f"before: {sys.argv[1]} version {a['version']} written by {a['writer']} at {a['updated']}")
print(f"after:  {sys.argv[2]} version {b['version']} written by {b['writer']} at {b['updated']}")
for board in sorted({k.rsplit(':', 1)[0] for k in pb}):
    ka = {k for k in pa if k.startswith(board + ":")}
    kb = {k for k in pb if k.startswith(board + ":")}
    new = sorted(kb - ka)
    status = {s: sorted(k for k in kb if pb[k]["status"] == s) for s in ("live", "gone", "unknown")}
    went = sorted(k for k in ka if pa[k]["status"] == "live" and pb[k]["status"] == "gone")
    still_live_unlisted = sorted(k for k in ka if pb[k]["last_listed"] == pa[k]["last_listed"] and pb[k]["status"] == "live")
    print(f"\n== {board}")
    print(f"  day 1 remembered: {len(ka)}; day 2 remembered: {len(kb)}; new on day 2: {len(new)}")
    print(f"  day 2 status: live {len(status['live'])}, gone {len(status['gone'])}")
    print(f"  remembered live on day 1, CONFIRMED GONE on day 2 (fresh is not true): {len(went)}")
    print(f"  remembered live, not listed on day 2, NOT checked (budget) - memory still says live: {len(still_live_unlisted)}")
    for k in went[:3]:
        e = pb[k]
        obs = [o for o in e["observations"]]
        print(f"    {k} {e['title']!r}")
        for o in obs:
            print(f"      - {o['claim']}={o['value']} step={o['step']} url={o.get('url')} "
                  f"fetched_at={o.get('fetched_at')} http={o.get('http_status', '-')} seeded={o.get('seeded')} run={o.get('run')}")
    for k in new[:2]:
        print(f"    NEW {k} {pb[k]['title']!r} first_seen={pb[k]['first_seen']}")
