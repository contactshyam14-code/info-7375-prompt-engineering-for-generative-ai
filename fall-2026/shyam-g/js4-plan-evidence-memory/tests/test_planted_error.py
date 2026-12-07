"""Planted error: the agent's summary says 99 where the trace says 42.

Written BEFORE js4/checks.py existed (see git log). The check must recount from the saved raw
response on disk, with its own parser, and must not import the code that wrote the summary (R3).
"""
import ast
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


def make_run(tmp_path: pathlib.Path, n_jobs: int, remembered: list[str]) -> pathlib.Path:
    run = tmp_path / "run"
    (run / "raw").mkdir(parents=True)
    jobs = [{"id": 1000 + i, "title": f"Job {i}", "location": {"name": "Boston, MA"}, "content": ""}
            for i in range(n_jobs)]
    (run / "raw" / "greenhouse-formlabs.json").write_text(json.dumps({"jobs": jobs}), encoding="utf-8")
    (run / "memory_before.json").write_text(json.dumps({"version": 3, "ids": remembered}), encoding="utf-8")
    return run


def test_planted_99_vs_42_is_contradicted(tmp_path):
    from js4.checks import check_count_claim
    run = make_run(tmp_path, 42, remembered=[])
    claim = {"type": "count", "field": "listed", "source": "greenhouse-formlabs", "value": 99}
    r = check_count_claim(claim, run)
    assert r["verdict"] == "contradicted"
    assert r["recomputed"] == 42 and r["claimed"] == 99
    assert "raw/greenhouse-formlabs.json" in r["evidence"]


def test_correct_count_is_supported(tmp_path):
    from js4.checks import check_count_claim
    run = make_run(tmp_path, 42, remembered=[])
    r = check_count_claim({"type": "count", "field": "listed", "source": "greenhouse-formlabs",
                           "value": 42}, run)
    assert r["verdict"] == "supported"


def test_new_to_memory_count_is_recomputed_from_raw_and_memory_snapshot(tmp_path):
    from js4.checks import check_count_claim
    run = make_run(tmp_path, 42, remembered=[str(1000 + i) for i in range(30)])  # 12 are new
    ok = check_count_claim({"type": "count", "field": "new_to_memory", "source": "greenhouse-formlabs",
                            "value": 12}, run)
    bad = check_count_claim({"type": "count", "field": "new_to_memory", "source": "greenhouse-formlabs",
                             "value": 99}, run)
    assert ok["verdict"] == "supported" and bad["verdict"] == "contradicted"


def test_missing_raw_file_is_insufficient_not_supported(tmp_path):
    from js4.checks import check_count_claim
    run = make_run(tmp_path, 42, remembered=[])
    r = check_count_claim({"type": "count", "field": "listed", "source": "lever-spotify", "value": 42}, run)
    assert r["verdict"] == "insufficient"


def test_checker_does_not_import_the_summary_code():
    """R3: a shared counting function would make the check agree with the bug."""
    src = (ROOT / "js4" / "checks.py").read_text(encoding="utf-8")
    imported = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, ast.ImportFrom):
            imported.add((node.module or "") + ":" + ",".join(a.name for a in node.names))
        elif isinstance(node, ast.Import):
            imported.update(a.name for a in node.names)
    forbidden = ("watcher", "report", "diff", "providers")
    assert not [i for i in imported if any(f in i for f in forbidden)], imported
