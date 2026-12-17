"""Agent state: one status per bill line plus the bill total (packet/04-plan.md, The loop)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from .config import Settings

TOTAL = "TOTAL"


def load_rule_ids(settings: Settings) -> set[str]:
    rules = json.loads(settings.rules_json.read_text(encoding="utf-8"))["rules"]
    return {r["id"] for r in rules}


@dataclass
class State:
    case: dict
    mode: str
    settings: Settings
    rule_ids: set[str]
    status: dict[str, str] = field(default_factory=dict)  # pending | matched | flagged | unmatchable
    issues: list = field(default_factory=list)
    disagreements: list[dict] = field(default_factory=list)

    @classmethod
    def new(cls, case: dict, mode: str, settings: Settings) -> "State":
        status = {l["line_id"]: "pending" for l in case["bill"]["lines"]}
        status[TOTAL] = "pending"
        return cls(case, mode, settings, load_rule_ids(settings), status)

    def pending(self) -> list[str]:
        return [k for k, v in self.status.items() if v == "pending"]

    def bill_line(self, line_id: str) -> dict | None:
        return next((l for l in self.case["bill"]["lines"] if l["line_id"] == line_id), None)
