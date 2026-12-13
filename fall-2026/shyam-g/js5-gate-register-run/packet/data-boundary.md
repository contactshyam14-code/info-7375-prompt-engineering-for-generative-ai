# 2. Data boundary

The full inventory, with label, storage, retention and deletion for every source and file, is
[REGISTER.md §1](../REGISTER.md). This page states the boundary it implies for the build.

**In.** Public JSON from exactly two hosts, `boards-api.greenhouse.io` and `api.lever.co`
([config/policy.json](../config/policy.json)). Synthetic persona files. Synthetic (SEEDED) evaluation fixtures,
labeled in [evalset.json](../evalset/evalset.json).

**Out, never read by the agent.** My real résumé, contacts, tracker and transcripts. They live in a gitignored
`private/` folder ([.gitignore](../.gitignore)), and no JS5 code opens that path. The agent reads only paths under
this folder (`js5/policy.py` `check_read`, carried over from JS2).

**Classification as the real policy would give it, not the convenient one:** approval records are **personal**,
because they hold my name. Raw postings are **public**, but they include employer role addresses and one posting
tied to an unnamed worker's immigration case ([REGISTER §1](../REGISTER.md)).

**Provenance.** Every raw file has a meta file with URL, fetch time and sha256. The proposal builder refuses a raw
file whose bytes no longer match its meta ([test](../tests/test_screen_proposal.py)). Evaluation entries copied from
earlier runs carry the source file's sha256.

**Constraint on the action map:** because nothing personal about a real job seeker enters, the only personal data the
agent can write is my own name, and it writes that only when I approve or pause ([action-surface-map](action-surface-map.md)).

**Earlier version:** JS2's boundary tests ([BOUNDARY-TESTS.md](../../js2-loop-tools-diff/BOUNDARY-TESTS.md)) are the
origin of the allow-list and read/write roots reused here.

## Links

| link | claim | phrase in target |
|---|---|---|
| ../REGISTER.md | full inventory with retention and deletion | How it is deleted |
| ../config/policy.json | two allow-listed hosts | boards-api.greenhouse.io |
| ../evalset/evalset.json | SEEDED entries are labeled | "kind": "SEEDED" |
| ../.gitignore | private folder excluded | private/ |
| ../tests/test_screen_proposal.py | raw must match its meta | does not match |
| ../../js2-loop-tools-diff/BOUNDARY-TESTS.md | JS2 boundary tests exist | allow |
