# STRANGER-RUN

## The stranger run
**Not yet done.** The builder fills this in after someone who did not help build BillRight (a classmate, a friend or a TA) runs it from the README on their own machine.

- **Who** (and their consent to be named, or "anonymous classmate"):
- **Date and machine** (OS, Python version):
- **What they did**, command by command:
- **Where they got stuck:**
- **What I changed** (with commit hashes):
- **Optional own-bill run** (only with their consent, and only what they chose to share in words):

If nobody was available, say so here, and describe how you tested from a fresh clone yourself. The rehearsal below can be part of that, but it is **not** a stranger run.

---

## Fresh-clone rehearsal (2026-12-17) — by Claude, which is NOT a stranger
Claude wrote most of BillRight, so this run cannot count as the stranger run. It was a rehearsal to find README problems before a real stranger tries it.

- **Where:** a fresh `git clone` of the repository into an empty folder, on the builder's laptop (Windows 11, Python 3.12.5, PowerShell 5.1).
- **How:** the README's steps were followed **verbatim**, in order, then the own-bill guide, then the web app.

| Step (as the README said at the time) | What happened |
|---|---|
| `cd final-project` | Worked, but only because the clone's root was already the current folder. The README never said how to get the code or where this folder is in the course repository |
| `python -m venv .venv` | Worked |
| `.venv\Scripts\Activate.ps1` | Worked **only because this machine allows scripts** (LocalMachine policy `Unrestricted`). A default Windows install often blocks this with "running scripts is disabled". The README had no workaround and no macOS/Linux line |
| `pip install -e ".[dev]"` | Worked. pip's "new version available" notice appeared **in red as an error** in PowerShell 5.1, which could alarm a newcomer |
| `pytest -q` | `123 passed` |
| `billright case data/cases/dev/case-dev-011.json`, answering `a` | Result `complete`, the approval screen shown, and the letter written to `outbox/` |
| Own-bill guide: create `my-bills/`, copy the template, run `billright mine` on it **before filling it in** | `refused_bad_template (no bill rows found)`, which is correct but terse |
| `billright mine` on the synthetic sample, answering `d` | `complete`: duplicate B3 $61.28 and possible surprise bill B7 $92.20. `git status` does not show `my-bills/` |
| `billright ui --no-browser`, then fetch the home page | HTTP 200, home page rendered |
| Reading the README top to bottom | The web-app section came **before** setup, so `billright ui` would fail for a reader who followed the page in order. The command table still offered a held-out command (it must not be re-run) and a Claude replay (no recordings exist) |

### What was changed after the rehearsal
- **README:** added prerequisites, a clone step and where the folder lives, the execution-policy workaround, the macOS/Linux activation line, and a note that the pip notice is harmless. Moved "The web app" after setup. Marked the held-out command "already run once, don't re-run" and the Claude replay "no recordings exist". Fixed a stale date.
- **`billright/tools.py`:** the empty-template refusal now says what to do ("fill in at least one row with source 'bill' (see templates/OWN-BILL-GUIDE.md)").

### What this rehearsal cannot show
How a person who has never seen the project reads the README; a machine with a different OS, Python version or default script policy; and whether the own-bill guide is clear to someone filling in a real bill. Only the real stranger run can show those.
