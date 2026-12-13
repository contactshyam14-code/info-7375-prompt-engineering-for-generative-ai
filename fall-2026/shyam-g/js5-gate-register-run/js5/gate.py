"""The approval gate (APPROVAL.md sections 2 and 4).

make_approval(...)  -> an approval record (approve | refuse | defer | escalate)
evaluate(...)       -> {"verdict": "PREDICATE_HOLDS" | "REFUSED" | "DEFERRED" | "ESCALATED", "reasons": [...]}

PREDICATE_HOLDS is not APPROVED: the act still has to pass the independent live check (js5/livecheck.py).
A typed name is a claim, not authentication. A matching fingerprint proves the record was made against this
exact proposal, not who made it or that they read it.
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

from .proposal import fingerprint

DECISIONS = ("approve", "refuse", "defer", "escalate")


def paused(root: pathlib.Path) -> str | None:
    p = pathlib.Path(root) / "PAUSE"
    return p.read_text(encoding="utf-8").strip() or "PAUSE file present" if p.exists() else None


def make_approval(proposal: dict, approver: str, decision: str, typed_prefix: str, approved_items: list[str],
                  note: str, simulated: bool, now: dt.datetime | None = None) -> dict:
    if decision not in DECISIONS:
        raise ValueError(f"decision must be one of {DECISIONS}")
    now = now or dt.datetime.now().astimezone()
    return {"approval_format": "js5-approval/1",
            "fingerprint": fingerprint(proposal),
            "proposal_label": proposal.get("label"),
            "decision": decision,
            "approver": approver,
            "typed_fingerprint_prefix": typed_prefix,
            "approved_items": sorted(approved_items) if decision == "approve" else [],
            "items_shown": [i["key"] for i in proposal["items"]],
            "decided_at": now.isoformat(timespec="seconds"),
            "note": note,
            "simulated": simulated}


def evaluate(proposal: dict, approval: dict | None, cfg: dict, root: pathlib.Path,
             now: dt.datetime | None = None, allow_simulated: bool = False) -> dict:
    now = now or dt.datetime.now().astimezone()
    reasons = []
    p = paused(root)
    if p:
        return {"verdict": "REFUSED", "reasons": [f"paused by owner: {p}"]}
    fp_now = fingerprint(proposal)
    if proposal.get("fingerprint") != fp_now:
        reasons.append("proposal file was edited after it was built: stored fingerprint != recomputed")
    if approval is None:
        return {"verdict": "DEFERRED", "reasons": reasons + ["no approval record yet"]}
    if approval["decision"] == "defer":
        return {"verdict": "DEFERRED", "reasons": reasons + [f"approver deferred: {approval.get('note', '')}"]}
    if approval["decision"] == "escalate":
        return {"verdict": "ESCALATED", "reasons": reasons + [f"approver escalated: {approval.get('note', '')}"]}
    if approval["decision"] == "refuse":
        return {"verdict": "REFUSED", "reasons": reasons + [f"approver refused: {approval.get('note', '')}"]}

    # decision == approve: every predicate condition, all reasons reported (not just the first)
    if approval["approver"] not in cfg["approvers"]:
        reasons.append(f"approver {approval['approver']!r} is not in config/gate.json approvers")
    n = cfg["fingerprint_prefix_to_type"]
    if approval.get("typed_fingerprint_prefix") != approval["fingerprint"][:n]:
        reasons.append(f"typed fingerprint prefix does not match the first {n} characters")
    if approval["fingerprint"] != fp_now:
        reasons.append(f"fingerprint mismatch: approval is for {approval['fingerprint'][:12]}, "
                       f"proposal is now {fp_now[:12]} (the proposal changed after the yes)")
    created = dt.datetime.fromisoformat(proposal["created_at"])
    expires = dt.datetime.fromisoformat(proposal["expires_at"])
    decided = dt.datetime.fromisoformat(approval["decided_at"])
    if decided < created:
        reasons.append("approval is older than the proposal")
    if decided > expires:
        reasons.append(f"approval given after expiry ({proposal['expires_at']})")
    if now > expires:
        reasons.append(f"proposal expired at {proposal['expires_at']}")
    item_keys = {i["key"] for i in proposal["items"]}
    if not approval["approved_items"]:
        reasons.append("approve with no approved items")
    stray = set(approval["approved_items"]) - item_keys
    if stray:
        reasons.append(f"approved items not in this review's items (deferred/escalated/unknown): {sorted(stray)}")
    if len(proposal["items"]) > cfg["attention_budget_items"]:
        reasons.append(f"proposal has {len(proposal['items'])} items, over the attention budget "
                       f"{cfg['attention_budget_items']}")
    revoked = pathlib.Path(root) / "approvals" / "revoked.json"
    if revoked.exists() and approval["fingerprint"] in json.loads(revoked.read_text(encoding="utf-8")):
        reasons.append("approval revoked (approvals/revoked.json)")
    if approval.get("simulated") and not allow_simulated:
        reasons.append("simulated approval: does not count without --allow-simulated")
    if reasons:
        return {"verdict": "REFUSED", "reasons": reasons}
    return {"verdict": "PREDICATE_HOLDS",
            "reasons": ["all predicate conditions hold" + (" (SIMULATED APPROVAL)" if approval.get("simulated") else "")]}
