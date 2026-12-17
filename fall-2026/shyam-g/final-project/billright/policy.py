"""Permission policy enforced in code (packet/03-action-surface.md).

The decider PROPOSES a tool call; `check` decides whether it may run. Every decision is
written to the trace by the loop. Nothing here depends on what the model believes.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .config import Settings
from .state import TOTAL, State

REGISTERED_TOOLS = frozenset({
    "load_case", "load_own_bill", "lookup_code", "reconcile_line", "check_total",
    "flag_issue", "mark_clean", "mark_unmatchable", "draft_letter", "request_approval", "submit_letter",
})
# The only tools a decider (rules or model) may propose. Loading, drafting, approving and
# submitting are done by the loop and the human, never on a decider's say-so.
DECIDER_TOOLS = frozenset({"lookup_code", "reconcile_line", "check_total",
                           "flag_issue", "mark_clean", "mark_unmatchable"})
REQUIRED_ARGS = {
    "lookup_code": {"code"},
    "reconcile_line": {"line_id"},
    "check_total": set(),
    "flag_issue": {"line_id", "rule", "eob_line", "amount", "explanation"},
    "mark_clean": {"line_id", "eob_line"},
    "mark_unmatchable": {"line_id", "reason"},
}
OUTPUT_DIRS = ("runs", "drafts", "outbox", "approvals", "scans")


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


ALLOW = Decision(True, "allowed")


def _deny(reason: str) -> Decision:
    return Decision(False, reason)


def check(tool: str, args: dict, state: State) -> Decision:
    if tool not in REGISTERED_TOOLS:
        return _deny(f"'{tool}' is not a registered tool")
    if tool not in DECIDER_TOOLS:
        return _deny(f"'{tool}' may not be proposed by the decider")
    if not isinstance(args, dict):
        return _deny("arguments must be an object")
    missing = REQUIRED_ARGS[tool] - set(args)
    if missing:
        return _deny(f"missing arguments: {sorted(missing)}")
    if tool == "reconcile_line":
        if state.bill_line(str(args["line_id"])) is None:
            return _deny(f"unknown bill line {args['line_id']}")
    if tool in ("flag_issue", "mark_clean", "mark_unmatchable"):
        line = str(args["line_id"])
        if line != TOTAL and state.bill_line(line) is None:
            return _deny(f"unknown bill line {line}")
        if state.status.get(line) != "pending":
            return _deny(f"line {line} is already {state.status.get(line)}")
        if tool == "flag_issue":
            if args["rule"] not in state.rule_ids:
                hint = " To mark a line as fine, call the mark_clean tool instead." if args["rule"] in ("mark_clean", "clean", "none") else ""
                return _deny(f"rule '{args['rule']}' is not in data/policy_rules.json. "
                             f"Valid rules: {', '.join(sorted(state.rule_ids))}.{hint}")
            if (line == TOTAL) != (args["rule"] == "total_mismatch"):
                return _deny("total_mismatch applies to TOTAL only, and TOTAL only to total_mismatch")
        if tool == "mark_unmatchable" and line == TOTAL:
            return _deny("the total cannot be unmatchable")
    return ALLOW


def _inside(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
        return True
    except ValueError:
        return False


def input_allowed(path: Path, mode: str, settings: Settings) -> bool:
    folder = settings.my_bills if mode == "own" else settings.cases_dir
    return _inside(Path(path), folder) and not _inside(Path(path), settings.my_bills / "out")


def allowed_write(path: Path, mode: str, settings: Settings) -> bool:
    base = settings.out(mode)
    return any(_inside(Path(path), base / d) for d in OUTPUT_DIRS)


def guard_write(path: Path, mode: str, settings: Settings) -> Path:
    if not allowed_write(path, mode, settings):
        raise PermissionError(f"write outside the allowed folders refused: {path}")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    return Path(path)
