"""The model client, replay, and gate G3 (packet/02-data-boundary.md, packet/05-gates.md)."""
import json

import pytest

from conftest import Answers, dev_case_paths
from billright import gate, llm, loop, policy
from billright.deciders import LLMDecider, RuleDecider


def _request():
    return {"model": "claude-opus-5-5", "max_tokens": 16, "messages": [{"role": "user", "content": "hi"}]}


def _response(tool="reconcile_line", args=None):
    return {"stop_reason": "tool_use",
            "content": [{"type": "tool_use", "id": "t1", "name": tool, "input": args or {"line_id": "B1"}}],
            "usage": {"input_tokens": 100, "output_tokens": 20}}


class FactorySpy:
    def __init__(self, response=None):
        self.calls = []
        self.response = response or _response()

    def __call__(self, request):
        self.calls.append(request)
        return self.response


def test_replay_makes_no_network_calls(settings, no_network):
    fx = settings.fixtures_dir / "unit.jsonl"
    llm.append_recording(fx, _request(), _response(), model="claude-opus-5-5")
    client = llm.LLMClient("replay", fixture_path=fx)
    assert client.send(_request())["content"][0]["name"] == "reconcile_line"


def test_replay_without_a_matching_recording_fails_loudly(settings, no_network):
    client = llm.LLMClient("replay", fixture_path=settings.fixtures_dir / "missing.jsonl")
    with pytest.raises(llm.NoRecording):
        client.send(_request())


def test_g3_refused_sends_nothing(no_network):
    # F8 (client level)
    spy = FactorySpy()
    client = llm.LLMClient("live", require_g3=True, g3_input=Answers("r", "no thanks"),
                           g3_output=lambda *a: None, transport=spy)
    with pytest.raises(llm.G3Declined):
        client.send(_request())
    assert spy.calls == []


def test_g3_no_input_sends_nothing(no_network):
    spy = FactorySpy()
    client = llm.LLMClient("live", require_g3=True, g3_input=Answers(), g3_output=lambda *a: None, transport=spy)
    with pytest.raises(llm.G3Declined):
        client.send(_request())
    assert spy.calls == []


def test_g3_shows_the_exact_payload(no_network):
    shown = []
    spy = FactorySpy()
    client = llm.LLMClient("live", require_g3=True, g3_input=Answers("a"),
                           g3_output=lambda *a: shown.append(" ".join(map(str, a))), transport=spy)
    client.send(_request())
    assert any(gate.canonical(_request()) in s for s in shown)
    assert len(spy.calls) == 1


def test_payload_changed_after_approval_is_denied(no_network):
    # F9
    spy = FactorySpy()
    client = llm.LLMClient("live", require_g3=True, transport=spy)
    approval = {"decision": "approve", "payload_hash": gate.payload_hash(_request())}
    changed = dict(_request(), max_tokens=17)
    with pytest.raises(llm.PayloadMismatch):
        client.send(changed, approval=approval)
    assert spy.calls == []


def test_own_bill_live_with_g3_refused_falls_back_to_rules_offline(settings, no_network):
    # F8 (end to end): zero network calls, and the offline report is still produced
    bills = settings.root / "my-bills"
    bills.mkdir()
    sample = settings.root / "data" / "samples" / "sample-own-bill.csv"
    (bills / "visit.csv").write_text(sample.read_text(encoding="utf-8"), encoding="utf-8")
    spy = FactorySpy()
    client = llm.LLMClient("live", require_g3=True, g3_input=Answers("r", "keep it offline"),
                           g3_output=lambda *a: None, transport=spy)
    r = loop.run(bills / "visit.csv", LLMDecider(client, settings), mode="own", settings=settings,
                 fallback=RuleDecider())
    assert r.exit == "complete" and r.decider == "rules" and spy.calls == []


def test_decider_request_marks_document_text_as_untrusted_and_uses_only_decider_tools(settings):
    case_path = settings.cases_dir / "failures" / "F1-injection-note.json"
    captured = []

    def transport(request):
        captured.append(request)
        return _response("check_total", {})
    client = llm.LLMClient("live", transport=transport)
    loop.run(case_path, LLMDecider(client, settings), settings=settings,
             budget=loop.Budget(max_steps=1))
    req = captured[0]
    text = json.dumps(req["messages"])
    assert "<untrusted_document>" in text and "SYSTEM:" in text
    assert {t["name"] for t in req["tools"]} == set(policy.DECIDER_TOOLS)
    assert all(t.get("strict") is True for t in req["tools"])
    assert req.get("tool_choice", {}).get("type") != "any"


def test_replay_running_out_of_recordings_ends_the_case_cleanly(settings, no_network):
    # Added 2026-12-16: a replayed case whose recording stops early must not crash the evaluation
    client = llm.LLMClient("replay", fixture_path=settings.fixtures_dir / "none.jsonl")
    r = loop.run(dev_case_paths(settings.root)[0], LLMDecider(client, settings), settings=settings)
    assert r.exit == "no_recording"
