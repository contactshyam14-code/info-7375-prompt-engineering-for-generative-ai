# FRICTIONAL — honest log

**How this log was made:** written **retrospectively on 2026-12-17**, not as I worked. Claude compiled it from **my own messages during the sessions, quoted word for word** (typos kept), together with the commit history and the evidence files. Where I did not say what I learned or felt, the entry says **"not stated"** instead of inventing it, as the course AI policy requires.

## 2026-12-13 — choosing the project
- **Tried:** I pasted the assignment and asked for ideas. I rejected Claude's first four (support refunds, expenses, test-fixing, security alerts) and asked: *"give me unique ideas with chance of higher usability product that humans face mainlly in us"*.
- **Decided:** *"go with the medical bill auditor"*. Why, in my words: *"people just pay bills without checking, wanted to help them"*. My October pitch was Stopline: *"switched because this feels like a right product"*.
- **Claude:** proposed six US-facing ideas and drafted packet 01–05 (`3e375ae`). **Accepted:** the drafts as a starting point.

## 2026-12-15 — data, impact, and handing over the build
- **Real data:** I asked *"Can we get some real data"*. Claude found that CPT, NCCI, Synthea, Blue Button and hospital price files all come with licence or terms strings attached. I decided: *"nothing should cause me problem legally use open source data alone"*. **Result:** synthetic data only (packet 02).
- **Impact:** *"but the project should have a real life impact"*. Claude proposed own-bill mode (your own bill, offline), and I said *"yes update the packet"*.
- **Held-out set:** *"Go with 10 cases"*. The first draw had no "total mismatch" case, so it was regenerated once with a coverage rule before anything ran, then sealed (`3e375ae`, packet 04).
- **Git mistake:** in my words, *"git init in home folder"*. Then `git add -A` tried to add my whole user folder ("Filename too long", `index.lock`). **Fix:** a separate repository for BillRight. **What I learned:** not stated.
- **Tests and code:** I first chose to write the tests myself, then said *"Finish all by yourself and lemme know"*. Claude wrote the tests (committed failing first, `b255a7a`) and all of the code (`a520686`). **Cost:** the assignment's "tests you wrote" device is not met; this is disclosed in CONTRACT.md. **Why I chose this:** not stated beyond the deadline context.
- **Accepted from Claude:** *"use your suggested values for the budgets and targets"* and *"use your suggestions for the persona, failure cases and gates too"* (`54b992c`, `90ff4c9`).

## 2026-12-16 — the API key, the local model, and the UI
- **API key:** `.env` was missing, then held the placeholder `YOUR-KEY` twice, then a Notepad save didn't land, then I asked *"where to find key"* and *"is there any other way i couldn,t find the key"*.
- **Local AI:** I chose *"go with the local model option"*. My reasons: *"i wanted it because was trying to put it n my portfolio cause using claude most do and rnning localy teaches me to learn about ai also ollama"*, and *"free ai in case if i wanna expand it as a product laso its private and runs locally"*. (I also wrote that the models have image reading. The model we used, qwen2.5:7b, is text-only.)
- **What happened:** the first live qwen run confused a tool with a rule 16 times, and the loop detector missed it (`f2fe0dc`). Dev results: 7/24 issues found, 18 of 20 runs stopped by the arithmetic check (`911bbab`). **What surprised me:** not stated.
- **UI:** I asked for *"The UI UX should be perfect"* with a matching palette, and added the idea *"If they upload the bill and report the ai should scan and give suggestion"*. That became the web app with gate G0 (`e8bf854`, `04bd56e`).
- **DeepSeek:** I pasted a DeepSeek task, then chose *"Yes, local only"*, **rejecting the DeepSeek cloud API**. It was too slow on my laptop (30% CPU), crashed the evaluation once, and completed no case (`cc1cdc7`).

## 2026-12-17 — audit, held-out, controlled failure, scope
- **Audit:** *"I needed to find all the problems with it and resolve it"*. A fresh clone plus 7 fixes, listed in PROBLEMS-AND-FIXES.md (`7e17712`).
- **Held-out run:** *"run the held-out evaluation"*. Rules 12/12, qwen 2/12, run once (`9e349b0`).
- **Controlled failure:** *"go with the wrong amount failure and run it"*. The prediction was committed first (`5a97c2a`); the tampered claim was caught by `reconcile.verify_claim` (`cd635a6`).
- **Scope:** photo scanning was built, then I chose *"Then lets keep this reason and settle with PDF"*, so it was removed (never committed).
- **Claude as the agent's AI:** I tried again (*"lets stick to claude"*), but the value in `.env` was not an Anthropic key and the API rejected it. I asked *"need free"*. No verified free API tier was found, so I decided *"lets stay local"*.
- **Decision and sign-off** (chosen from options): **Narrow**, and **Sign, with limits** (packet 10).

## What I accepted, modified or rejected from Claude
- **Accepted:** the medical-bill idea, the packet drafts, targets and budgets, persona, failure cases F1–F9, gates, own-bill mode, the "narrow" option.
- **Modified or redirected:**
  - first ideas → unique, US-usable ones;
  - real data → synthetic;
  - the API → a local AI;
  - added upload-and-scan;
  - asked for a better UI;
  - photo scanning → PDF only.
- **Rejected:** the first four project ideas, the DeepSeek cloud API, the chatbot comparison (for the deadline), and paying for a Claude API key.

## Still unresolved
- No evaluation on real bills.
- Claude never ran live.
- DeepSeek never finished a full run.
- No stranger run yet.
- What I learned and what surprised me: **not stated**.
