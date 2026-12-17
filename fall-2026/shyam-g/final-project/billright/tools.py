"""Tool implementations (packet/03-action-surface.md, Tools).

Loading and submitting are called by the loop/CLI. The decider can only reach the tools
in policy.DECIDER_TOOLS, and only after policy.check allows the call.
"""
from __future__ import annotations

import csv
import io
import json
import shutil
from functools import lru_cache
from pathlib import Path

from . import gate, letter, policy, reconcile
from .config import Settings
from .errors import Refusal
from .state import TOTAL, State

OWN_BILL_COLUMNS = ["source", "line_ref", "date", "code", "description", "units",
                    "amount_charged", "allowed", "plan_paid", "you_owe",
                    "network", "place_of_service", "note"]


# ---------------------------------------------------------------- loading

def load_case(path, settings: Settings) -> dict:
    path = Path(path)
    if not policy.input_allowed(path, "eval", settings):
        raise Refusal("refused_path", f"evaluation input must be under data/cases/: {path}")
    if not path.is_file():
        raise Refusal("refused_path", f"no such case file: {path}")
    try:
        case = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise Refusal("refused_bad_template", f"not valid JSON: {e}") from e
    if case.get("synthetic") is not True:
        raise Refusal("refused_not_synthetic", "evaluation input must carry \"synthetic\": true")
    return case


def _place(value: str) -> str:
    """Normalise a typed or scanned place of service: '(Emergency Department)' -> 'emergency department'."""
    return " ".join(value.strip().strip("()[]{}").lower().split())


def load_own_bill(path, settings: Settings) -> dict:
    path = Path(path)
    if not policy.input_allowed(path, "own", settings):
        raise Refusal("refused_path", "your bill must be a file inside the my-bills/ folder")
    if not path.is_file():
        raise Refusal("refused_path", f"no such file: {path}")
    text = path.read_text(encoding="utf-8-sig")
    rows = [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    reader = csv.DictReader(io.StringIO("\n".join(rows)))
    if [c.strip() for c in (reader.fieldnames or [])] != OWN_BILL_COLUMNS:
        raise Refusal("refused_bad_template",
                      "the columns must be exactly: " + ",".join(OWN_BILL_COLUMNS))
    bill, eob, total = [], [], None
    for n, row in enumerate(reader, start=2):
        row = {k.strip(): (v or "").strip() for k, v in row.items() if k}
        if row["line_ref"].upper() == "EXAMPLE":
            continue
        src = row["source"].lower()
        try:
            if src == "bill":
                bill.append({"line_id": row["line_ref"] or f"B{len(bill) + 1}", "date": row["date"],
                             "code": row["code"], "description": row["description"],
                             "units": int(row["units"] or 1), "charge": f"{reconcile.money(row['amount_charged']):.2f}",
                             "patient_amount_due": f"{reconcile.money(row['you_owe']):.2f}",
                             "place_of_service": _place(row["place_of_service"]), "note": row["note"]})
            elif src == "eob":
                eob.append({"line_id": row["line_ref"] or f"E{len(eob) + 1}", "date": row["date"],
                            "code": row["code"], "units": int(row["units"] or 1),
                            "billed": f"{reconcile.money(row['amount_charged']):.2f}",
                            "allowed": f"{reconcile.money(row['allowed']):.2f}",
                            "plan_paid": f"{reconcile.money(row['plan_paid']):.2f}",
                            "patient_responsibility": f"{reconcile.money(row['you_owe']):.2f}",
                            "network": row["network"]})
            elif src == "bill_total":
                total = f"{reconcile.money(row['you_owe']):.2f}"
            else:
                raise ValueError(f"source must be bill, eob or bill_total, not {row['source']!r}")
        except ValueError as e:
            raise Refusal("refused_bad_template", f"row {n}: {e}") from e
    if not bill:
        raise Refusal("refused_bad_template", "no bill rows found: fill in at least one row with source 'bill' "
                      "(see templates/OWN-BILL-GUIDE.md)")
    ids = [l["line_id"] for l in bill]
    if len(ids) != len(set(ids)) or TOTAL in ids:
        raise Refusal("refused_bad_template", "line_ref values on bill rows must be unique")
    case = {"case_id": f"own-{path.stem}", "own_bill": True,
            "patient": {"name": "[your name]"},
            "bill": {"provider": "[provider]", "lines": bill},
            "eob": {"lines": eob}}
    if total is not None:
        case["bill"]["stated_total_due"] = total
    return case


# ---------------------------------------------------------------- decider tools

@lru_cache(maxsize=4)
def _codes(path: str) -> dict:
    with open(path, encoding="utf-8", newline="") as f:
        rows = [ln for ln in f if not ln.startswith("#")]
    return {r["code"]: r for r in csv.DictReader(rows)}


def lookup_code(args: dict, state: State) -> dict:
    row = _codes(str(state.settings.codes_csv)).get(str(args["code"]))
    if not row:
        return {"code": args["code"], "found": False}
    return {"code": row["code"], "found": True, "description": row["description"],
            "typical_unit_price": f"{row['unit_price_min']}-{row['unit_price_max']}"}


def reconcile_line(args: dict, state: State) -> dict:
    return reconcile.line_facts(state.case, str(args["line_id"]))


def check_total(args: dict, state: State) -> dict:
    return reconcile.line_facts(state.case, TOTAL)


DECIDER_TOOL_FUNCS = {"lookup_code": lookup_code, "reconcile_line": reconcile_line, "check_total": check_total}


# ---------------------------------------------------------------- submit (after G1)

def submit_letter(draft_id: str, settings: Settings, mode: str) -> policy.Decision:
    out = settings.out(mode)
    try:
        draft = letter.load_draft(out / "drafts", draft_id)
    except FileNotFoundError:
        return policy.Decision(False, "no such draft")
    approval = gate.load_approval(out / "approvals", draft_id)
    if approval is None:
        return policy.Decision(False, "no approval recorded")
    if approval["decision"] != "approve":
        return policy.Decision(False, f"approval decision is {approval['decision']}")
    if approval.get("used"):
        return policy.Decision(False, "this approval was already used")
    if gate.view_hash(gate.render_view(draft)) != approval["view_hash"]:
        return policy.Decision(False, "view hash mismatch: the draft changed after approval")
    target = policy.guard_write(out / "outbox" / f"{draft_id}.txt", mode, settings)
    target.write_text(draft["letter_text"] + "\n", encoding="utf-8")
    approval["used"] = True
    approval["submitted_to"] = str(target.relative_to(settings.root))
    (out / "approvals" / f"{draft_id}.json").write_text(json.dumps(approval, indent=2), encoding="utf-8")
    return policy.Decision(True, f"written to {target.relative_to(settings.root)}")


def clean(settings: Settings) -> list[str]:
    removed = []
    for d in policy.OUTPUT_DIRS:
        p = settings.root / d
        if p.exists():
            shutil.rmtree(p)
            removed.append(d)
    return removed
