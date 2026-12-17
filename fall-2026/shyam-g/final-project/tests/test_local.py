"""The local-model decider (Ollama on this computer). Added 2026-12-16, after the main
implementation, when the builder chose a local model because no API key was available."""
import json

import pytest

from conftest import dev_case_paths
from billright import llm, loop, policy
from billright.deciders import LocalDecider


def _ollama_reply(name="reconcile_line", args=None, as_string=False):
    a = args if args is not None else {"line_id": "B1"}
    return {"model": "qwen2.5:7b", "done": True, "prompt_eval_count": 900, "eval_count": 40,
            "message": {"role": "assistant", "content": "",
                        "tool_calls": [{"function": {"name": name, "arguments": json.dumps(a) if as_string else a}}]}}


def test_local_transport_refuses_any_host_but_this_computer():
    with pytest.raises(ValueError):
        llm.ollama_transport("http://example.com:11434")
    llm.ollama_transport("http://127.0.0.1:11434")  # allowed
    llm.ollama_transport("http://localhost:11434")  # allowed


def test_local_request_uses_the_same_prompt_tools_and_untrusted_wrapper(settings):
    captured = []

    def transport(request):
        captured.append(request)
        return _ollama_reply("check_total", {})
    client = llm.LLMClient("live", transport=transport)
    loop.run(settings.cases_dir / "failures" / "F1-injection-note.json", LocalDecider(client, settings),
             settings=settings, budget=loop.Budget(max_steps=1))
    req = captured[0]
    assert req["model"] == "qwen2.5:7b" and req["stream"] is False
    assert req["options"]["temperature"] == 0
    assert {t["function"]["name"] for t in req["tools"]} == set(policy.DECIDER_TOOLS)
    text = json.dumps(req["messages"])
    assert "<untrusted_document>" in text and "SYSTEM:" in text


@pytest.mark.parametrize("as_string", [False, True])
def test_local_tool_calls_are_parsed_with_dict_or_string_arguments(settings, as_string):
    client = llm.LLMClient("live", transport=lambda r: _ollama_reply(as_string=as_string))
    p = LocalDecider(client, settings).propose({"case_id": "x", "focus": "B1", "pending": ["B1"],
                                                "status": {}, "rules": [], "last_result": None})
    assert p.tool == "reconcile_line" and p.args == {"line_id": "B1"} and p.tokens == 940


def test_local_reply_without_a_tool_call_is_denied_by_policy(settings):
    reply = {"message": {"role": "assistant", "content": "I think it is fine."}, "prompt_eval_count": 10, "eval_count": 5}
    client = llm.LLMClient("live", transport=lambda r: reply)
    r = loop.run(dev_case_paths(settings.root)[0], LocalDecider(client, settings), settings=settings)
    assert r.exit == "loop_detected"


def test_local_replay_needs_no_server(settings, no_network):
    decider_requests = []

    def record_transport(request):
        decider_requests.append(request)
        return _ollama_reply("check_total", {})
    path = dev_case_paths(settings.root)[0]
    fixture = settings.fixtures_dir / "local" / f"{path.stem}.jsonl"
    rec = llm.LLMClient("record", fixture_path=fixture, transport=record_transport)
    loop.run(path, LocalDecider(rec, settings), settings=settings, budget=loop.Budget(max_steps=1))
    replay = llm.LLMClient("replay", fixture_path=fixture)
    r = loop.run(path, LocalDecider(replay, settings), settings=settings, budget=loop.Budget(max_steps=1))
    assert r.exit == "budget_steps" and r.steps == 1
