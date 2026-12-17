# Final submission — BillRight (INFO 7375, due Sunday 2026-12-20, 11:59 pm ET)

Status as of 2026-12-16. ✅ done · 🟡 drafted, needs your part · ❌ not done (yours)

## 1. What you hand in
| Where | What | Exact name |
|---|---|---|
| **GitHub** | This folder, committed and pushed | `fall-2026/<first-name-last-initial>/final-project/` |
| **Canvas** | One zip of the same committed files | `LastName_FirstName_INFO7375_FinalProject.zip` |
| **Canvas comment** | The GitHub folder link, the **final commit hash**, and the run instructions (the README's "Run it from a fresh clone") | — |
| **README** | The recording's **link, filename and SHA-256**. The MP4 itself stays **out of GitHub** | — |

Make the zip from what's committed, so caches, `.venv`, `.env`, `runs/` and `my-bills/` can never get in. Run this from the repository folder:
```powershell
git archive --format=zip -o LastName_FirstName_INFO7375_FinalProject.zip HEAD final-project
```
Get the recording's checksum:
```powershell
Get-FileHash .\billright-demo.mp4 -Algorithm SHA256
```

## 2. The folder, item by item
| Item | Status | What's left |
|---|---|---|
| `README.md` (what it is, language, toolchain, exact commands, what ran, what did not) | 🟡 | Name and October pitch done. **The video link, filename and SHA-256 are still needed** |
| `packet/01-brief.md` | ✅ | — |
| `packet/02-data-boundary.md` | ✅ | — |
| `packet/03-action-surface.md` | ✅ | — |
| `packet/04-plan.md` | ✅ | — |
| `packet/05-gates.md` (G0, G1, G3) | ✅ | Be ready to explain each gate |
| `packet/06-premortem.md` | ✅ | Prediction committed before triggering, written after the build (stated) |
| `packet/07-evidence.md` | 🟡 | Add the held-out result (section 3) and human observation (stranger run) |
| `packet/08-artifact.md` | ✅ | — |
| `packet/09-audit-note.md` | 🟡 | Failed cases, controlled failure and Gap Account done. **No predictions or independent review** (stated as not done) |
| `packet/10-transfer-reflection.md` | 🟡 | Decision (narrow) and sign-off chosen by you. **The two reflections are not written** (stated) |
| Code (`billright/`) and tests (`tests/`, 119 passing) | ✅ | Read it so you can explain any line |
| `CONTRACT.md` | ✅ | It discloses that Claude wrote the tests at your request |
| Saved evidence and raw outputs (`evidence/`, `fixtures/`) | ✅ | Add the held-out run |
| `STRANGER-RUN.md` | ❌ | A real stranger run, or write that no one was available (the rehearsal is recorded) |
| Recording (≤ 5 min, narrated by you) | ❌ | Record it yourself, then I add the link and SHA-256 |
| `SOURCES.md` | ✅ | — |
| `FRICTIONAL.md` | 🟡 | Compiled from your own quoted messages and the commits. "What I learned" items are marked not stated |

## 3. Runs still needed
1. ✅ **The held-out evaluation, once:** done 2026-12-16 (rules 12/12; qwen2.5:7b 2/12). Don't run it again or tune anything.
2. ✅ **The controlled failure:** done 2026-12-17 ([evidence](evidence/controlled-failure/README.md)); you still sign the review. Original plan: write 06 first and commit it, then trigger it on purpose. For example, the lying decider (F5): `pytest tests/test_loop.py -k wrong_claimed_amount -v`. Save the output in `evidence/controlled-failure/` and describe the recovery and who reviewed it.
3. **A fresh-clone check** before the stranger run: clone into a new folder and follow the README exactly.

## 4. Before you submit
- [ ] Every link in the packet opens and says what the link claims
- [ ] No **YOU** markers left
- [ ] Past tense only for what you ran; every synthetic or replayed run is labelled as such
- [ ] `git status` is clean, pushed, and the Canvas zip was made from that same commit
- [ ] Delete the leftover accidental `.git` folder in your home folder (see the problems summary)
