# Are the two watchers independent? (facts for the owner's decision)

The **conclusion is the owner's** (driver's seat; PLAN §8 R6). Below are the facts it rests on.

| Component | W-A (formlabs) | W-B (spotify) | Shared? |
|---|---|---|---|
| Source / API | Greenhouse `boards-api.greenhouse.io` | Lever `api.lever.co` | different |
| Parser | `providers.parse_greenhouse` | `providers.parse_lever` | different functions, same normalized shape |
| Postings judged | formlabs postings | spotify postings | **no overlap**: they never judge the same posting |
| Filter | FILTER.md v1.2.0 | FILTER.md v1.2.0 | **same rules** |
| Generator (S7) | `claude -p`, same prompt, same model | same | **same** (W-B made 0 calls: 0 spotify postings kept) |
| Checks (S8) | `js4/checks.py` | same | **same code** |
| Memory / notes | `state/seen.json`, `notes/NOTES.json` | same files | **shared by design** |
| Process | thread in `run.py` | thread in `run.py` | same process, separate budgets |

Observations from the runs:
- Because they look at different boards, nothing exists for them to agree or disagree about. Their outputs
  cannot corroborate each other.
- A bug in FILTER.md, `checks.py`, the prompt or the memory code affects both identically. Example: the
  "sponsored" false friend would hit both.
- Claude (generator) and the regex checks did disagree in the injection run, and the model was the one that was right.
  That is evidence the checker fails differently from the generator. It is not evidence that the checker is more often right.

**Owner's conclusion (2026-12-06) ‡:** Partly. They use different job boards and parsers, but the same filter, prompt, model and checker, and they never look at the same job, so they can't confirm each other. Two coverage areas, not two opinions.

> ‡ = wording Claude offered as a sample on 2026-12-06; I adopted it as my answer without changes.

