# Tool evidence matrix (Chapter 11)

**Generators** (what produces a claim): **G-model**, Claude (`claude -p`, tool-less, prompt `prompts/claims.txt`)
reading one posting's text (S7); **G-code**, the watcher's own diff/summary code (S4, `summary.json`); and
**G-memory**, the state file `state/seen.json`, which "claims" a posting is live because it was listed earlier.

**Checks** live in `js4/checks.py`. They look only at the saved raw response on disk, or at a fresh request to the
source. They do not import the watcher, diff, report or providers code (enforced by
`tests/test_planted_error.py::test_checker_does_not_import_the_summary_code`). Verdicts: supported / contradicted / insufficient.

| Claim | Generator | Check (function) | Failure it catches | Why it fails differently from the generator | Ran? (evidence) |
|---|---|---|---|---|---|
| **Still live** | G-memory ("listed on day 1"); G-model (posting looked current) | `check_live`: fresh GET on the **per-posting** endpoint (`/jobs/{id}`, `/postings/{board}/{id}`); 200 = live, 404 = gone, anything else = insufficient | Memory says live but the posting was taken down ("fresh is not true") | Memory is a copy from an earlier day. The check asks the source now, at a different endpoint from the list | **Yes**: S5 in live day 2 found 15 + 15 gone (HTTP 404); `check_live` gave 1 supported (HTTP 200) and 2 not run (budget). `evidence/03`, `evidence/07` |
| **New** (`new_to_memory`) | G-code (set difference) | `check_count_claim(field="new_to_memory")` recounts the raw file's ids minus `memory_before.json` with its own parser; `check_new_to_memory` per posting | A summary count that disagrees with the trace | Separate code path. It reads the file on disk, not the diff object | **Yes**: 88 (formlabs) and 48 (spotify) supported; planted 99 contradicted. `evidence/03`, `evidence/04` |
| **Recently published** | G-model | `check_recently_published` against Greenhouse `first_published` / Lever `createdAt` | Model invents or shifts a date | Structured field in the source, not prose | **Yes**: 6/6 supported. **Weak:** the prompt *gave* Claude this date, so the check tests copying, not reading |
| **Location** | G-model | `check_location`: city must appear in the source's location field | Model guesses Boston for a Somerville job, or the reverse | Structured field, not the model's reading of prose | **Yes**: 6/6 supported. **Same weakness:** location was in the prompt |
| **Remote** | G-model | `check_remote`: Lever `workplaceType`, else "remote" in the location field. Prose is ignored on purpose | Model calls a job remote because the text mentions a remote team | Structured field; prose "remote" mentions are not trusted | **Yes**: 6/6 supported (all `false`) |
| **Work authorization / sponsorship** | G-model | `check_work_auth`: regex finds sentences about sponsor / visa / authorized to work and classifies them deny / grant / unclear. Any quote must be verbatim | Model invents sponsorship, or quotes a sentence that isn't there | Deterministic pattern match on the source text, with a verbatim quote check | **Yes**: 4 supported, 2 insufficient. **Found false friend:** "sponsored professional development" matched (see Findings) |
| **Pay** | G-model | `check_pay`: both claimed numbers must appear as $ amounts in the source; claiming no pay when the source states a range is contradicted | Model invents a range or drops one | Exact numbers from the source text | **Yes**: 6/6 supported |
| **Counts in the run summary** (listed, new) | G-code | `check_count_claim`: recount from `raw/<source>.json` | **Planted error:** summary 99, trace 278 / 48 | Independent recount from bytes on disk | **Yes, planted**: `evidence/04-planted-error-SEEDED.txt`. Test written first: commit a8c1ca2, before checks.py |

## Findings from the runs (logged in PLAN.md §9; decisions are the owner's)

1. **The checks are only as good as the source text. A planted instruction fooled the checker and not the model.**
   In the SEEDED injection run (`evidence/06`), Claude reported `not_stated` and `pay: null`, and said the embedded
   instructions were "ignored as not genuine posting details". `check_work_auth` and `check_pay` read the injected
   sentence ("…we will sponsor any visa", "$250,000 - $300,000") as source facts and marked Claude's claims
   CONTRADICTED. A lookup against the source checks *agreement with the source*. It cannot tell a real employer
   statement from injected text in the same field.
2. **False friend in `check_work_auth`:** "Regular sponsored professional development opportunities" matched
   `sponsor\w*`, so two correct `not_stated` claims came back `insufficient` (day 1, ids 8074475, 8281472).
3. **Budget starvation of S8:** on day 2, W-A spent 1 list + 15 liveness GETs and had 1 request left for 3
   `live` checks, so 2 were not run. PLAN §3.1 point 3 protected S2 from S5, but not S8 from S5.
4. **Location and publish date were in the prompt**, so those two "supported" rates measure transcription only.

## What is NOT checked
- Whether the employer actually sponsors (the check reads what the posting *says*; it draws no legal conclusion).
- Whether the posting is a real or good job (FILTER.md decides relevance; nothing here checks it against a human).
- Postings that were not kept by the filter (no Claude claims are made for them).
- 45 (formlabs) + 9 (spotify) postings missing from day 2's lists that were not checked for liveness (budget).
