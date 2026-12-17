"""Human gates G1 (letter approval) and G3 (send to the model API) (packet/05-gates.md).

An approval is bound to a SHA-256 of exactly what the person saw. No input, or anything
other than a clear "a", never counts as approval.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

PRIVACY_URL = "https://privacy.claude.com/en/articles/7996866"


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------- G1

def render_view(draft: dict) -> str:
    """The exact screen the approver sees. Its hash is what an approval binds to."""
    lines = [
        "=" * 64,
        "BillRight - approve this dispute letter?",
        "=" * 64,
        f"Case: {draft['case_id']}    Patient: {draft['patient']}",
        f"Provider: {draft['provider']}",
        "",
        "FLAGGED ISSUES (amounts recomputed by code from the bill and EOB):",
    ]
    for i in draft["issues"]:
        where = ", ".join(i["bill_lines"]) or "bill total"
        eob = ", ".join(i["eob_lines"]) or "-"
        lines.append(f"  - {i['rule']}: bill {where} / EOB {eob}: ${i['amount']}")
    lines.append(f"  Total possible overcharge: ${draft['total']}")
    lines += ["", "NOT CHECKED by BillRight:"]
    lines += [f"  - {x}" for x in draft["not_checked"]]
    lines += ["", "LETTER:", "-" * 64, draft["letter_text"], "-" * 64, "",
              "Approving writes this letter to the outbox folder. It does not send it. You send it."]
    return "\n".join(lines)


def view_hash(text: str) -> str:
    return sha256(text)


def _ask(prompt: str, input_fn) -> str | None:
    try:
        return input_fn(prompt).strip()
    except (EOFError, KeyboardInterrupt, OSError):
        return None


def _decide(input_fn) -> tuple[str, str]:
    answer = _ask("Approve (a), refuse (r) or defer (d)? ", input_fn)
    if answer is None:
        return "defer", "no input (treated as defer, never approve)"
    answer = answer.lower()
    if answer in ("a", "approve"):
        return "approve", ""
    decision = "refuse" if answer in ("r", "refuse") else "defer"
    reason = _ask(f"Reason for {decision}: ", input_fn)
    if reason is None:
        return "defer", "no reason given (treated as defer)"
    if decision == "defer" and answer not in ("d", "defer"):
        reason = f"unrecognised answer {answer!r}; treated as defer. {reason}"
    return decision, reason or "(none given)"


def record_g1(draft: dict, approvals_dir: Path, decision: str, reason: str, shown_hash: str,
              approver: str = "local user", channel: str = "cli") -> dict:
    """Record a G1 decision. `shown_hash` is the hash of the view the person actually saw.
    If the draft has changed since then, the decision is recorded as defer, never approve."""
    if decision not in ("approve", "refuse", "defer"):
        decision, reason = "defer", f"unknown decision treated as defer. {reason}"
    current = view_hash(render_view(draft))
    if shown_hash != current:
        decision, reason = "defer", "the draft changed after it was shown; nothing approved"
    if decision != "approve" and not reason.strip():
        decision, reason = "defer", "no reason given (treated as defer)"
    record = {"gate": "G1", "draft_id": draft["draft_id"], "view_hash": shown_hash,
              "decision": decision, "reason": reason, "approver": approver, "channel": channel,
              "decided_at": now(), "used": False}
    approvals_dir = Path(approvals_dir)
    approvals_dir.mkdir(parents=True, exist_ok=True)
    (approvals_dir / f"{draft['draft_id']}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def ask_g1(draft: dict, approvals_dir: Path, input_fn=input, output_fn=print, approver: str = "local user") -> dict:
    view = render_view(draft)
    output_fn(view)
    decision, reason = _decide(input_fn)
    record = record_g1(draft, approvals_dir, decision, reason or ("" if decision == "approve" else "(none)"),
                       view_hash(view), approver)
    output_fn(f"Recorded: {record['decision']}.")
    return record


def load_approval(approvals_dir: Path, draft_id: str) -> dict | None:
    p = Path(approvals_dir) / f"{draft_id}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


# ---------------------------------------------------------------- G3

def canonical(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, ensure_ascii=False, indent=1)


def payload_hash(payload: dict) -> str:
    return sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")))


def ask_g3(payload: dict, input_fn=input, output_fn=print) -> dict:
    output_fn("=" * 64)
    output_fn("BillRight - send this to the AI? (gate G3)")
    output_fn("The text below would be sent to Anthropic's API so the AI can help check your bill.")
    output_fn("Without this you still get the full offline report.")
    output_fn("Data sent to the API is handled under Anthropic's data policy, not this project's: "
              f"by default deleted within 30 days, with exceptions. See {PRIVACY_URL}")
    output_fn("-" * 64)
    output_fn(canonical(payload))
    output_fn("-" * 64)
    decision, reason = _decide(input_fn)
    return {"gate": "G3", "decision": decision, "reason": reason,
            "payload_hash": payload_hash(payload), "decided_at": now()}
