"""Dispute letter drafting. Amounts come from reconcile, never from model text.

v1: the whole letter is a code template. The model writes none of it
(packet/03-action-surface.md, draft_letter).
"""
from __future__ import annotations

import hashlib
import json
from decimal import Decimal
from pathlib import Path

from . import reconcile

NOT_CHECKED = [
    "whether the care was medically necessary (out of scope)",
    "whether the codes on the bill describe the care you actually received",
    "your deductible, out-of-pocket maximum or plan rules beyond this EOB",
    "state law and the No Surprises Act: possible issues are worth asking about, not legal findings",
]

RULE_TEXT = {
    "duplicate_charge": "appears to be billed twice; the EOB shows this service once",
    "not_on_eob": "does not appear on my insurer's Explanation of Benefits",
    "units_mismatch": "lists more units than my insurer's EOB",
    "possible_surprise_bill": ("is an out-of-network emergency charge billed above my EOB patient "
                               "responsibility; I would like to ask whether surprise-billing protections apply"),
    "balance_billing": "asks me to pay more than my patient responsibility on the EOB",
    "total_mismatch": "the total amount due does not equal the sum of the line amounts",
}


def _verified(case: dict, issues) -> list:
    out = []
    for i in issues:
        line = i.bill_lines[0] if i.bill_lines else "TOTAL"
        eob = i.eob_lines[0] if i.eob_lines else ""
        ok, amount, reason = reconcile.verify_claim(case, i.rule, line, eob, i.amount)
        if not ok:
            raise ValueError(f"refusing to draft: {reason}")
        out.append(reconcile.Issue(i.rule, tuple(i.bill_lines), tuple(i.eob_lines), amount))
    return out


def draft_letter(case: dict, issues, drafts_dir: Path, run_id: str = "") -> dict:
    """run_id makes each check's draft (and so its G1 approval) unique."""
    issues = _verified(case, issues)
    if not issues:
        raise ValueError("no issues to dispute")
    total = sum((i.amount for i in issues), Decimal("0.00"))
    bill = case["bill"]
    body = [
        f"To: Billing Office, {bill['provider']}",
        f"Re: Statement dated {bill.get('statement_date', '(date not given)')}",
        "",
        "Hello,",
        "",
        "I compared my itemized bill with my insurer's Explanation of Benefits and found",
        "possible errors. Please review the following and send me a corrected bill:",
        "",
    ]
    for n, i in enumerate(issues, 1):
        where = f"Line {', '.join(i.bill_lines)}" if i.bill_lines else "The bill total"
        body.append(f"{n}. {where} {RULE_TEXT[i.rule]}. Amount in question: ${i.amount:.2f}.")
    body += [
        "",
        f"Total amount in question: ${total:.2f}.",
        "",
        "Please put any collection activity on hold while this is reviewed, and send me an",
        "itemized explanation of any charge you believe is correct.",
        "",
        "Thank you,",
        case.get("patient", {}).get("name", "[your name]"),
    ]
    digest = hashlib.sha256(json.dumps([x.to_dict() for x in issues], sort_keys=True).encode()).hexdigest()[:10]
    draft = {
        "draft_id": f"{case['case_id']}-{digest}" + (f"-{run_id[-6:]}" if run_id else ""),
        "case_id": case["case_id"],
        "patient": case.get("patient", {}).get("name", "(not given)"),
        "provider": bill["provider"],
        "issues": [x.to_dict() for x in issues],
        "total": f"{total:.2f}",
        "not_checked": NOT_CHECKED,
        "letter_text": "\n".join(body),
    }
    drafts_dir = Path(drafts_dir)
    drafts_dir.mkdir(parents=True, exist_ok=True)
    (drafts_dir / f"{draft['draft_id']}.json").write_text(json.dumps(draft, indent=2), encoding="utf-8")
    return draft


def load_draft(drafts_dir: Path, draft_id: str) -> dict:
    return json.loads((Path(drafts_dir) / f"{draft_id}.json").read_text(encoding="utf-8"))
