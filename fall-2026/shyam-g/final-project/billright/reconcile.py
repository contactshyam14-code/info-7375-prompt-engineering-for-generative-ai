"""Independent arithmetic check. No model calls (packet/04-plan.md, The independent check).

`analyze` walks the bill in order and pairs each line with at most one EOB line (same date
and code, first unused). The rules and their precedence follow data/policy_rules.json:
duplicate_charge, not_on_eob, units_mismatch, possible_surprise_bill, balance_billing,
total_mismatch.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from .state import TOTAL

CENT = Decimal("0.01")


def money(value) -> Decimal:
    if isinstance(value, Decimal):
        return value.quantize(CENT)
    text = str(value).strip().replace("$", "").replace(",", "")
    if text == "":
        return Decimal("0.00")
    try:
        return Decimal(text).quantize(CENT)
    except InvalidOperation as e:
        raise ValueError(f"not a money amount: {value!r}") from e


@dataclass(frozen=True)
class Issue:
    rule: str
    bill_lines: tuple
    eob_lines: tuple
    amount: Decimal

    def to_dict(self) -> dict:
        return {"rule": self.rule, "bill_lines": list(self.bill_lines),
                "eob_lines": list(self.eob_lines), "amount": f"{self.amount:.2f}"}


def analyze(case: dict) -> dict:
    """Facts and the arithmetic verdict for every bill line, plus the total."""
    eob_lines = case["eob"]["lines"]
    used: set[str] = set()
    seen: list[dict] = []
    out: dict[str, dict] = {}
    for b in case["bill"]["lines"]:
        due = money(b["patient_amount_due"])
        match = next((e for e in eob_lines if e["line_id"] not in used
                      and e["date"] == b["date"] and e["code"] == b["code"]), None)
        twin = next((s for s in seen if all(str(s[k]) == str(b[k]) for k in ("date", "code", "units"))
                     and money(s["charge"]) == money(b["charge"])), None)
        facts = {
            "line_id": b["line_id"], "date": b["date"], "code": b["code"], "units_billed": int(b["units"]),
            "charge": f"{money(b['charge']):.2f}", "you_owe_per_bill": f"{due:.2f}",
            "place_of_service": b.get("place_of_service", ""),
            "identical_earlier_bill_line": twin["line_id"] if twin else None,
            "eob_match": None,
        }
        facts["identical_earlier_line_eob_match"] = out[twin["line_id"]]["eob_line"] if twin else None
        rule, amount, eob_id = None, Decimal("0.00"), None
        if match:
            used.add(match["line_id"])
            resp = money(match["patient_responsibility"])
            diff = due - resp
            facts["eob_match"] = {
                "line_id": match["line_id"], "units": int(match["units"]),
                "billed": f"{money(match['billed']):.2f}", "allowed": f"{money(match['allowed']):.2f}",
                "patient_responsibility": f"{resp:.2f}", "network": match.get("network", ""),
            }
            facts["difference_bill_minus_eob"] = f"{diff:.2f}"
            eob_id = match["line_id"]
            if diff > 0:
                amount = diff
                if int(b["units"]) > int(match["units"]):
                    rule = "units_mismatch"
                elif match.get("network") == "out-of-network" and b.get("place_of_service") == "emergency department":
                    rule = "possible_surprise_bill"
                else:
                    rule = "balance_billing"
        elif twin and out[twin["line_id"]]["eob_line"]:
            rule, amount, eob_id = "duplicate_charge", due, out[twin["line_id"]]["eob_line"]
        elif due > 0:
            rule, amount = "not_on_eob", due
        out[b["line_id"]] = {"facts": facts, "rule": rule, "amount": amount, "eob_line": eob_id}
        seen.append(b)

    line_sum = sum((money(b["patient_amount_due"]) for b in case["bill"]["lines"]), Decimal("0.00"))
    stated = money(case["bill"].get("stated_total_due", line_sum))
    diff = stated - line_sum
    out[TOTAL] = {
        "facts": {"line_id": TOTAL, "stated_total_due": f"{stated:.2f}",
                  "sum_of_line_amounts_due": f"{line_sum:.2f}", "difference": f"{diff:.2f}"},
        "rule": "total_mismatch" if diff > 0 else None, "amount": diff if diff > 0 else Decimal("0.00"),
        "eob_line": None,
    }
    return out


def reconcile(case: dict) -> list[Issue]:
    issues = []
    for line_id, a in analyze(case).items():
        if a["rule"]:
            bill = () if line_id == TOTAL else (line_id,)
            eob = (a["eob_line"],) if a["eob_line"] else ()
            issues.append(Issue(a["rule"], bill, eob, a["amount"]))
    return issues


def line_facts(case: dict, line_id: str) -> dict:
    return analyze(case)[line_id]["facts"]


def verify_claim(case: dict, rule: str, line_id: str, eob_line: str, amount) -> tuple[bool, Decimal | None, str]:
    """Recompute a claimed issue from the raw lines. Returns (ok, recomputed_amount, reason)."""
    a = analyze(case).get(line_id)
    if a is None:
        return False, None, f"unknown line {line_id}"
    try:
        claimed = money(amount)
    except ValueError as e:
        return False, a["amount"] if a["rule"] else None, str(e)
    if a["rule"] is None:
        return False, None, f"arithmetic finds no issue on {line_id}"
    if rule != a["rule"]:
        return False, a["amount"], f"arithmetic says {a['rule']}, claim says {rule}"
    if claimed != a["amount"]:
        return False, a["amount"], f"claimed {claimed:.2f}, arithmetic {a['amount']:.2f}"
    if (eob_line or None) != (a["eob_line"] or None):
        return False, a["amount"], f"claimed EOB line {eob_line or '-'}, arithmetic {a['eob_line'] or '-'}"
    return True, a["amount"], "ok"
