"""The approval predicate (APPROVAL.md section 2) and the fingerprint (section 3). All inputs SYNTHETIC."""
import datetime as dt
import json

from js5 import gate, proposal as prop
from tests.helpers import GATE_CFG, GOOD, T0, WATCHERS, job, write_board


def build(tmp, jobs, now=None):
    raw = write_board(tmp, jobs)
    p, _ = prop.build(raw, WATCHERS, "SEEDED-test", GATE_CFG, tmp / "constraints.json", now=now or T0)
    return p


def approve(p, at=None, **kw):
    args = dict(approver="Owner Name", decision="approve", typed_prefix=p["fingerprint"][:12],
                approved_items=[i["key"] for i in p["items"]], note="t", simulated=False,
                now=at or T0 + dt.timedelta(minutes=10))
    args.update(kw)
    return gate.make_approval(p, **args)


def ev(p, a, tmp, now=None, **kw):
    return gate.evaluate(p, a, GATE_CFG, tmp, now=now or T0 + dt.timedelta(minutes=20), **kw)


def test_valid_approval_holds(tmp_path):
    p = build(tmp_path, [job(1), job(2)])
    assert ev(p, approve(p), tmp_path)["verdict"] == "PREDICATE_HOLDS"


def test_one_posting_changes_changes_fingerprint_and_old_yes_is_refused(tmp_path):
    p = build(tmp_path, [job(1), job(2)])
    a = approve(p)
    p2 = build(tmp_path / "b", [job(1), job(2, content=GOOD + " Now requires 8+ years.")])
    assert p2["fingerprint"] != p["fingerprint"]
    r = ev(p2, a, tmp_path)
    assert r["verdict"] == "REFUSED" and any("fingerprint mismatch" in x for x in r["reasons"])


def test_editing_the_proposal_file_is_detected(tmp_path):
    p = build(tmp_path, [job(1)])
    a = approve(p)
    p["items"][0]["url"] = "https://evil.invalid/1"          # stored fingerprint left as it was
    r = ev(p, a, tmp_path)
    assert r["verdict"] == "REFUSED"
    assert any("edited after it was built" in x for x in r["reasons"])
    assert any("fingerprint mismatch" in x for x in r["reasons"])


def test_expiry(tmp_path):
    p = build(tmp_path, [job(1)])
    r = ev(p, approve(p), tmp_path, now=T0 + dt.timedelta(hours=49))
    assert r["verdict"] == "REFUSED" and any("expired" in x for x in r["reasons"])
    late = approve(p, at=T0 + dt.timedelta(hours=48, minutes=1))
    assert any("after expiry" in x for x in ev(p, late, tmp_path, now=T0 + dt.timedelta(hours=47))["reasons"])


def test_approval_older_than_proposal(tmp_path):
    p = build(tmp_path, [job(1)], now=T0 + dt.timedelta(hours=1))
    r = ev(p, approve(p, at=T0), tmp_path, now=T0 + dt.timedelta(hours=2))
    assert any("older than the proposal" in x for x in r["reasons"])


def test_only_listed_approvers_and_typed_prefix(tmp_path):
    p = build(tmp_path, [job(1)])
    assert any("not in config" in x for x in ev(p, approve(p, approver="Someone Else"), tmp_path)["reasons"])
    assert any("typed fingerprint" in x for x in ev(p, approve(p, typed_prefix="000000000000"), tmp_path)["reasons"])


def test_refuse_defer_escalate_never_count(tmp_path):
    p = build(tmp_path, [job(1)])
    assert ev(p, approve(p, decision="refuse"), tmp_path)["verdict"] == "REFUSED"
    assert ev(p, approve(p, decision="defer"), tmp_path)["verdict"] == "DEFERRED"
    assert ev(p, approve(p, decision="escalate"), tmp_path)["verdict"] == "ESCALATED"
    assert ev(p, None, tmp_path)["verdict"] == "DEFERRED"


def test_attention_budget_defers_extra_and_they_cannot_be_approved(tmp_path):
    p = build(tmp_path, [job(i) for i in range(1, 9)])
    assert len(p["items"]) == 5 and len(p["deferred"]) == 3
    a = approve(p, approved_items=[i["key"] for i in p["items"]] + [p["deferred"][0]["key"]])
    r = ev(p, a, tmp_path)
    assert r["verdict"] == "REFUSED" and any("not in this review" in x for x in r["reasons"])


def test_over_budget_proposal_refused(tmp_path):
    p = build(tmp_path, [job(i) for i in range(1, 9)])
    p["items"] = p["items"] + p["deferred"]
    p["deferred"] = []
    p["fingerprint"] = prop.fingerprint(p)
    a = approve(p)
    assert any("over the attention budget" in x for x in ev(p, a, tmp_path)["reasons"])


def test_escalated_item_is_never_approvable(tmp_path):
    unclear = job(7, content=GOOD + " Visa sponsorship may be considered for exceptional candidates.")
    p = build(tmp_path, [job(1), unclear])
    assert [e["key"] for e in p["escalated"]] == ["greenhouse:testboard:7"]
    a = approve(p, approved_items=["greenhouse:testboard:1", "greenhouse:testboard:7"])
    assert ev(p, a, tmp_path)["verdict"] == "REFUSED"


def test_revoked_and_pause_and_simulated(tmp_path):
    p = build(tmp_path, [job(1)])
    a = approve(p)
    (tmp_path / "approvals").mkdir()
    (tmp_path / "approvals" / "revoked.json").write_text(json.dumps([a["fingerprint"]]))
    assert any("revoked" in x for x in ev(p, a, tmp_path)["reasons"])
    (tmp_path / "approvals" / "revoked.json").unlink()
    (tmp_path / "PAUSE").write_text("paused by Owner Name")
    r = ev(p, a, tmp_path)
    assert r["verdict"] == "REFUSED" and "paused" in r["reasons"][0]
    (tmp_path / "PAUSE").unlink()
    s = approve(p, simulated=True)
    assert ev(p, s, tmp_path)["verdict"] == "REFUSED"
    assert ev(p, s, tmp_path, allow_simulated=True)["verdict"] == "PREDICATE_HOLDS"


def test_fingerprint_is_order_and_whitespace_stable(tmp_path):
    p = build(tmp_path, [job(1), job(2)])
    q = json.loads(json.dumps(p, indent=4))
    assert prop.fingerprint(q) == p["fingerprint"]
