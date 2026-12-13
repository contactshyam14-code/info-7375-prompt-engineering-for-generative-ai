"""CLI boundaries added after review findings 4 and 9 (2026-12-13)."""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def run(*args):
    return subprocess.run([sys.executable, "agent.py", *args], cwd=ROOT, capture_output=True, text=True)


def test_propose_refuses_paths_outside_or_private():
    for bad in ("..", "../js4-plan-evidence-memory/seeded/day1-2026-11-10", "private", "C:/Windows"):
        r = run("propose", "--from-raw", bad, "--label", "SEEDED-x")
        assert r.returncode != 0 and "refused" in (r.stderr + r.stdout), bad


def test_publish_never_overwrites():
    src = (ROOT / "agent.py").read_text(encoding="utf-8")
    assert 'open(out, "x"' in src
