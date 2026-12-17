# 08 — Artifact

**Status:** written 2026-12-16.
**Previous:** [07-evidence.md](07-evidence.md) · **Next:** [09-audit-note.md](09-audit-note.md)

**The working system** is the `billright/` package in this folder. To run it, follow the fresh-clone commands in the [README](../README.md#run-it-from-a-fresh-clone-no-api-key-needed): create a venv, `pip install -e ".[dev]"`, `pytest -q`, then `billright case data/cases/dev/case-dev-011.json`.

**Expected output:** the approval screen lists two issues ($115.08 and $77.00), then asks approve, refuse or defer. Approving writes `outbox/case-dev-011-<hash>.txt`. `billright view runs/<run-id>` writes a self-contained `trace.html`.

**What does not run without more setup:** anything with `--decider claude`. Live calls need `ANTHROPIC_API_KEY`, and replay needs recordings made with `--live --record`, which do not exist yet.
