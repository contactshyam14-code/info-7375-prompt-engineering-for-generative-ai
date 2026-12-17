#!/usr/bin/env python3
"""Controlled failure (packet/06-premortem.md): trigger a wrong-amount claim on purpose,
show the independent check catching it, and show the recovery.

Trigger: one CORRECT recorded qwen2.5:7b claim (case-dev-011, B3, balance_billing $115.08)
is copied and only its amount is changed to $215.08, then replayed offline.
Recovery: (1) the untampered recording replays the same claim and it is accepted;
(2) the rule decider completes the case with the correct amounts.
Writes everything to evidence/controlled-failure/. No model or network is used.

Usage:  python scripts/controlled_failure.py
"""
from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from billright import llm, loop, viewer  # noqa: E402
from billright.config import Settings  # noqa: E402
from billright.deciders import LocalDecider, RuleDecider  # noqa: E402

CASE = "case-dev-011"
LINE, TRUE_AMOUNT, WRONG_AMOUNT = "B3", "115.08", "215.08"
OUT = ROOT / "evidence" / "controlled-failure"


def events(run_dir: Path) -> list[dict]:
    return [json.loads(l) for l in (run_dir / "trace.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]


def keep(r, name: str) -> Path:
    """Copy a run's trace into the evidence folder and render its viewer page."""
    dst = OUT / name
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    shutil.copy(r.run_dir / "trace.jsonl", dst / "trace.jsonl")
    viewer.render(dst)
    return dst


def main() -> int:
    s = Settings(ROOT)
    OUT.mkdir(parents=True, exist_ok=True)
    case_path = s.cases_dir / "dev" / f"{CASE}.json"
    original = s.fixtures_dir / "local" / "qwen2.5_7b" / f"{CASE}.jsonl"

    # --- build the tampered recording: change only the amount of the correct B3 claim
    lines = original.read_text(encoding="utf-8").splitlines()
    tampered_lines, changed = [], 0
    for line in lines:
        rec = json.loads(line)
        for call in (rec["response"].get("message") or {}).get("tool_calls") or []:
            a = call["function"].get("arguments") or {}
            if call["function"].get("name") == "flag_issue" and a.get("line_id") == LINE and a.get("amount") == TRUE_AMOUNT:
                a["amount"] = WRONG_AMOUNT
                changed += 1
        tampered_lines.append(json.dumps(rec, ensure_ascii=False))
    assert changed == 1, f"expected to change exactly one claim, changed {changed}"
    tampered = OUT / f"tampered-{CASE}.jsonl"
    tampered.write_text("\n".join(tampered_lines) + "\n", encoding="utf-8")

    def qwen(fixture: Path) -> LocalDecider:
        return LocalDecider(llm.LLMClient("replay", fixture_path=fixture), s, model="qwen2.5:7b", tool_mode="native")

    drafts_before = set((s.root / "drafts").glob("*")) if (s.root / "drafts").exists() else set()
    outbox_before = set((s.root / "outbox").glob("*")) if (s.root / "outbox").exists() else set()

    # --- 1. trigger
    r1 = loop.run(case_path, qwen(tampered), settings=s)
    d1 = keep(r1, "run-1-tampered")
    check1 = next(e for e in events(r1.run_dir) if e["kind"] == "check" and e["line"] == LINE)
    drafts_after = set((s.root / "drafts").glob("*")) if (s.root / "drafts").exists() else set()
    outbox_after = set((s.root / "outbox").glob("*")) if (s.root / "outbox").exists() else set()

    # --- 2. recovery A: the untampered recording, same step
    r2 = loop.run(case_path, qwen(original), settings=s)
    d2 = keep(r2, "run-2-untampered-replay")
    check2 = next((e for e in events(r2.run_dir) if e["kind"] == "check" and e["line"] == LINE), None)

    # --- 3. recovery B: the rule decider completes the case
    r3 = loop.run(case_path, RuleDecider(), settings=s)
    d3 = keep(r3, "run-3-rules-recovery")
    truth = json.loads(case_path.read_text(encoding="utf-8"))["expected"]["issues"]

    summary = {
        "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "prediction": "packet/06-premortem.md (committed 5a97c2a before this run)",
        "trigger": {"case": CASE, "line": LINE, "recorded_amount": TRUE_AMOUNT, "tampered_amount": WRONG_AMOUNT,
                    "exit": r1.exit, "reason": r1.reason, "check_event": check1,
                    "new_drafts": len(drafts_after - drafts_before), "new_outbox_files": len(outbox_after - outbox_before)},
        "recovery_untampered_replay": {"exit": r2.exit, "reason": r2.reason,
                                       "check_event_for_line": check2,
                                       "issues_accepted": [i.to_dict() for i in r2.issues]},
        "recovery_rules": {"exit": r3.exit, "issues": [i.to_dict() for i in r3.issues], "ground_truth": truth},
    }
    (OUT / "result.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")

    ok = (r1.exit == "reconciliation_mismatch" and not check1["ok"] and summary["trigger"]["new_drafts"] == 0
          and summary["trigger"]["new_outbox_files"] == 0 and check2 is not None and check2["ok"]
          and r3.exit == "complete"
          and sorted((i["rule"], i["bill_lines"], i["amount"]) for i in summary["recovery_rules"]["issues"])
          == sorted((i["rule"], i["bill_lines"], i["amount"]) for i in truth))
    print(f"1. trigger   : {r1.exit} | check on {LINE}: claimed {check1['claimed_amount']}, "
          f"recomputed {check1['recomputed']}, ok={check1['ok']} | new drafts={summary['trigger']['new_drafts']}, "
          f"new outbox files={summary['trigger']['new_outbox_files']}  -> {d1.relative_to(ROOT)}")
    print(f"2. untampered: {r2.exit} ({r2.reason}) | same step: claimed {check2['claimed_amount']}, ok={check2['ok']}"
          f"  -> {d2.relative_to(ROOT)}")
    print(f"3. rules     : {r3.exit} | issues {[(i.rule, i.bill_lines, f'{i.amount:.2f}') for i in r3.issues]}"
          f"  -> {d3.relative_to(ROOT)}")
    print("prediction held:", ok)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
