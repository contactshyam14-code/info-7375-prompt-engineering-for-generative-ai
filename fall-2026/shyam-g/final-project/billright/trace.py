"""Writes runs/<id>/trace.jsonl: every step, tool call, policy decision and gate decision."""
from __future__ import annotations

import json
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path


def _default(o):
    if isinstance(o, Decimal):
        return f"{o:.2f}"
    if isinstance(o, (set, tuple)):
        return list(o)
    if isinstance(o, Path):
        return str(o)
    return str(o)


def new_run_id(case_id: str) -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{case_id}-{uuid.uuid4().hex[:6]}"


class Trace:
    def __init__(self, run_dir: Path):
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.run_dir / "trace.jsonl"
        self.seq = len(self.path.read_text(encoding="utf-8").splitlines()) if self.path.exists() else 0

    def event(self, kind: str, **data) -> None:
        self.seq += 1
        rec = {"seq": self.seq, "t": round(time.time(), 3), "kind": kind, **data}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, default=_default, ensure_ascii=False) + "\n")
