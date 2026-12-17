"""Evaluation against ground truth (packet/04-plan.md, Evaluation).

Scores issues (recall per rule), false flags per line, exits, and disagreements, each with
a 95% Wilson interval. The held-out split refuses to run unless its seal verifies.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from math import sqrt
from pathlib import Path

from . import loop
from .config import Budget, Settings
from .state import TOTAL

TARGETS = {"recall_min": 0.8, "false_flags_per_case_max": 1.0}


def wilson(k: int, n: int, z: float = 1.96) -> list[float] | None:
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)]


def heldout_hash(folder: Path) -> tuple[str, int]:
    """Same canonical hash as scripts/seal_heldout.py."""
    files = sorted(Path(folder).glob("*.json"))
    h = hashlib.sha256()
    for f in files:
        canonical = json.dumps(json.loads(f.read_text(encoding="utf-8")), sort_keys=True, separators=(",", ":"))
        h.update(f.name.encode() + b"\0" + canonical.encode() + b"\0")
    return h.hexdigest(), len(files)


def verify_seal(settings: Settings) -> tuple[bool, str]:
    seal = settings.cases_dir / "heldout.SEAL.json"
    if not seal.exists():
        return False, "no seal file: data/cases/heldout.SEAL.json"
    s = json.loads(seal.read_text(encoding="utf-8"))
    digest, n = heldout_hash(settings.cases_dir / "heldout")
    if (digest, n) != (s["sha256"], s["files"]):
        return False, f"held-out set changed since sealing ({digest[:12]} vs {s['sha256'][:12]})"
    return True, "seal verified"


def _expected(case: dict) -> tuple[set, set]:
    issues, lines = set(), set()
    for x in case["expected"]["issues"]:
        issues.add((x["rule"], tuple(x["bill_lines"]), x["amount"]))
        lines.update(x["bill_lines"] or [TOTAL])
    return issues, lines


def score_case(case: dict, r: loop.Result) -> dict:
    exp_issues, exp_lines = _expected(case)
    found = {(i.rule, tuple(b for b in i.bill_lines), f"{i.amount:.2f}") for i in r.issues}
    flagged_lines = {(i.bill_lines[0] if i.bill_lines else TOTAL) for i in r.issues}
    return {
        "case_id": case["case_id"], "exit": r.exit, "reason": r.reason, "steps": r.steps, "tokens": r.tokens,
        "seconds": r.seconds,
        "expected": len(exp_issues), "found_correct": len(exp_issues & found),
        "missed": sorted(map(list, exp_issues - found)), "extra": sorted(map(list, found - exp_issues)),
        "false_flag_lines": sorted(flagged_lines - exp_lines),
        "lines_checked": len(case["bill"]["lines"]) + 1,
        "disagreements": r.disagreements, "run_dir": r.run_dir.name if r.run_dir else "",
        "per_rule": [[x[0], (x in found)] for x in exp_issues],
    }


def _seconds(rows: list[dict]) -> dict:
    s = sorted(float(r.get("seconds") or 0) for r in rows)
    if not s:
        return {"mean": 0.0, "median": 0.0, "max": 0.0}
    mid = len(s) // 2
    median = s[mid] if len(s) % 2 else (s[mid - 1] + s[mid]) / 2
    return {"mean": round(sum(s) / len(s), 1), "median": round(median, 1), "max": round(s[-1], 1)}


def summarize(split: str, decider: str, rows: list[dict], meta: dict) -> dict:
    exp = sum(r["expected"] for r in rows)
    tp = sum(r["found_correct"] for r in rows)
    ff = sum(len(r["false_flag_lines"]) for r in rows)
    lines = sum(r["lines_checked"] for r in rows)
    complete = sum(r["exit"] == "complete" for r in rows)
    per_rule: dict[str, list[int]] = {}
    for r in rows:
        for rule, ok in r["per_rule"]:
            per_rule.setdefault(rule, [0, 0])
            per_rule[rule][0] += int(ok)
            per_rule[rule][1] += 1
    exits: dict[str, int] = {}
    for r in rows:
        exits[r["exit"]] = exits.get(r["exit"], 0) + 1
    refused = [r for r in rows if r["exit"] == "reconciliation_mismatch"]
    refused_kinds: dict[str, int] = {}
    for r in refused:
        k = ("flagged a line the arithmetic finds clean" if "finds no issue" in r["reason"]
             else "right line, wrong rule" if "arithmetic says" in r["reason"]
             else "wrong EOB line" if "claimed EOB line" in r["reason"]
             else "wrong amount")
        refused_kinds[k] = refused_kinds.get(k, 0) + 1
    recall = tp / exp if exp else None
    ff_per_case = ff / len(rows) if rows else None
    return {
        "split": split, "decider": decider, "cases": len(rows), **meta,
        "recall": {"found": tp, "planted": exp, "rate": recall, "wilson_95": wilson(tp, exp)},
        "false_flags": {"lines": ff, "lines_checked": lines, "per_case": ff_per_case,
                        "rate_per_line": ff / lines if lines else None, "wilson_95": wilson(ff, lines)},
        "complete": {"cases": complete, "of": len(rows), "wilson_95": wilson(complete, len(rows))},
        "exits": exits,
        "per_rule": {k: {"found": v[0], "planted": v[1]} for k, v in sorted(per_rule.items())},
        "claims_refused_by_arithmetic": {"cases": len(refused), "kinds": refused_kinds},
        "disagreements": sum(len(r["disagreements"]) for r in rows),
        "tokens": sum(r["tokens"] for r in rows),
        "seconds_per_case": _seconds(rows),
        "targets": TARGETS,
        "meets_targets": (recall is not None and recall >= TARGETS["recall_min"]
                          and ff_per_case is not None and ff_per_case <= TARGETS["false_flags_per_case_max"]),
        "rows": rows,
    }


def to_markdown(rep: dict) -> str:
    def ci(x):
        return f"{x[0]*100:.0f}–{x[1]*100:.0f}%" if x else "n/a"
    r, f = rep["recall"], rep["false_flags"]
    lines = [
        f"# Evaluation: {rep['split']} / {rep['decider']}",
        "",
        f"- Run at: {rep['run_at']} · mode: {rep['mode']} · model: {rep.get('model') or 'none (rules)'}",
        f"- Seal: {rep.get('seal', 'n/a')}",
        f"- Cases: {rep['cases']} · completed: {rep['complete']['cases']}/{rep['complete']['of']}",
        f"- **Recall:** {r['found']}/{r['planted']} planted issues found "
        f"({(r['rate'] or 0)*100:.1f}%, 95% CI {ci(r['wilson_95'])}); target ≥ {TARGETS['recall_min']}",
        f"- **False flags:** {f['lines']} of {f['lines_checked']} lines checked "
        f"({f['per_case']:.2f} per case, 95% CI per line {ci(f['wilson_95'])}); target ≤ {TARGETS['false_flags_per_case_max']} per case",
        f"- Meets both targets: **{'yes' if rep['meets_targets'] else 'no'}**",
        f"- **Claims refused by the arithmetic check** (run stopped before any letter): "
        f"{rep['claims_refused_by_arithmetic']['cases']} case(s)"
        + (" — " + ", ".join(f"{k}: {v}" for k, v in rep['claims_refused_by_arithmetic']['kinds'].items())
           if rep['claims_refused_by_arithmetic']['kinds'] else ""),
        "  (Accepted false flags above count only claims that passed the check; a refused claim ends the case.)",
        f"- Lines cleared against the arithmetic (disagreements): {rep['disagreements']}",
        f"- Tokens: {rep['tokens']}",
        f"- Time per case: mean {rep['seconds_per_case']['mean']} s, median {rep['seconds_per_case']['median']} s, "
        f"max {rep['seconds_per_case']['max']} s (wall clock on this computer)",
        f"- Exits: {', '.join(f'{k}={v}' for k, v in sorted(rep['exits'].items()))}",
        "",
        "| Rule | Found / planted |",
        "|---|---|",
    ]
    lines += [f"| {k} | {v['found']}/{v['planted']} |" for k, v in rep["per_rule"].items()]
    lines += ["", "| Case | Exit | Found/expected | False-flag lines | Steps | Tokens |", "|---|---|---|---|---|---|"]
    for row in rep["rows"]:
        lines.append(f"| {row['case_id']} | {row['exit']} | {row['found_correct']}/{row['expected']} | "
                     f"{', '.join(row['false_flag_lines']) or '-'} | {row['steps']} | {row['tokens']} |")
    lines += ["", "Synthetic cases only. See packet/04-plan.md 'What this sample can and cannot show'."]
    return "\n".join(lines) + "\n"


def run_eval(split: str, decider_factory, decider_name: str, settings: Settings, *, mode_label: str,
             model: str | None, budget: Budget = Budget()) -> dict:
    seal_note = "not required (dev split)"
    if split == "heldout":
        ok, why = verify_seal(settings)
        if not ok:
            raise RuntimeError(why)
        seal_note = why
    cases = sorted((settings.cases_dir / split).glob("*.json"))
    rows = []
    for p in cases:
        case = json.loads(p.read_text(encoding="utf-8"))
        r = loop.run(p, decider_factory(case), settings=settings, budget=budget)
        rows.append(score_case(case, r))
    meta = {"run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "mode": mode_label, "model": model, "seal": seal_note}
    rep = summarize(split, decider_name, rows, meta)
    out = settings.evidence_dir / "eval"
    out.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = out / f"eval-{split}-{decider_name}-{stamp}"
    # not with_suffix(): a model name like "qwen2.5_7b" contains a dot
    json_path, md_path = Path(f"{base}.json"), Path(f"{base}.md")
    json_path.write_text(json.dumps(rep, indent=2, default=str), encoding="utf-8")
    md_path.write_text(to_markdown(rep), encoding="utf-8")
    rep["written"] = [str(json_path), str(md_path)]
    return rep
