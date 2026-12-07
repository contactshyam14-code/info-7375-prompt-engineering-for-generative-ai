"""Planted error (SEEDED): take a REAL run's summary, change one number to 99, and check it.

  python plant_error.py runs/<run>/W-A listed 99

The trace (raw file on disk) is untouched; only the summary claim is altered. Output: the check result
for the true summary and for the planted one.
"""
import json
import pathlib
import sys

from js4.checks import check_count_claim

run_dir, field, planted = pathlib.Path(sys.argv[1]), sys.argv[2], int(sys.argv[3])
summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
source = next(p.stem for p in (run_dir / "raw").glob("*.json") if not p.name.endswith(".meta.json"))
print(f"run: {run_dir}")
print(f"real summary.json {field} = {summary[field]}")
for label, value in (("as written by the agent", summary[field]), ("PLANTED (SEEDED edit)", planted)):
    r = check_count_claim({"type": "count", "field": field, "source": source, "value": value}, run_dir)
    print(f"  claim {field}={value} [{label}] -> {r['verdict'].upper()} "
          f"(recomputed {r['recomputed']} from {r['evidence']})")
planted_summary = {**summary, field: planted, "_SEEDED": f"{field} planted as {planted} by plant_error.py"}
(run_dir / "summary.PLANTED-SEEDED.json").write_text(json.dumps(planted_summary, indent=1), encoding="utf-8")
