"""Fabricated test boards (SYNTHETIC test inputs, not real postings)."""
import datetime as dt
import hashlib
import json
import pathlib

GATE_CFG = {"approvers": ["Owner Name"], "pausers": ["Owner Name"], "escalate_to": {"work_authorization_unclear": "advisor"},
            "expiry_hours_after_fetch": 48, "attention_budget_items": 5, "fingerprint_prefix_to_type": 12,
            "max_act_live_checks": 10}
CONSTRAINTS = {"needs_visa_sponsorship": True, "accepted_degree_fields": ["business", "supply chain", "management"]}
WATCHERS = [{"name": "W-A", "ats": "greenhouse", "board": "testboard"}]
T0 = dt.datetime(2026, 12, 11, 9, 0, tzinfo=dt.timezone(dt.timedelta(hours=-5)))

GOOD = "Supply chain analyst work: SQL, Excel, forecasting, inventory, SAP. Bachelor's degree in Business or Supply Chain."


def job(i, title="Supply Chain Analyst", loc="Boston, MA", content=GOOD):
    return {"id": i, "title": title, "location": {"name": loc}, "content": content,
            "absolute_url": f"https://example.invalid/{i}"}


def write_board(tmp: pathlib.Path, jobs, fetched_at=T0) -> pathlib.Path:
    raw = tmp / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    body = json.dumps({"jobs": jobs}).encode()
    (raw / "greenhouse-testboard.json").write_bytes(body)
    (raw / "greenhouse-testboard.meta.json").write_text(json.dumps(
        {"url": "https://boards-api.greenhouse.io/v1/boards/testboard/jobs?content=true", "fetched_at": fetched_at.isoformat(),
         "seeded": True, "sha256": hashlib.sha256(body).hexdigest()}))
    c = tmp / "constraints.json"
    c.write_text(json.dumps(CONSTRAINTS))
    return raw
