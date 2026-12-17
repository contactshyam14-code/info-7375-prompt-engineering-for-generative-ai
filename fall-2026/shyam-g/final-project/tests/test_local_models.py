"""Choosing the local model (qwen2.5:7b or deepseek-r1), and handling reasoning models.

Written 2026-12-16 BEFORE the implementation, at the builder's request (by Claude; see SOURCES.md).
"""
import json
import shutil

import pytest

from conftest import ROOT, dev_case_paths, load
from billright import cli, config, letter, llm, loop, reconcile
from billright.deciders import LocalDecider, RuleDecider


# ---------------------------------------------------------------- model choice

def test_local_model_defaults_to_qwen(monkeypatch):
    monkeypatch.delenv("BILLRIGHT_LOCAL_MODEL", raising=False)
    assert config.local_model() == "qwen2.5:7b"


def test_local_model_can_be_chosen_by_environment(monkeypatch):
    monkeypatch.setenv("BILLRIGHT_LOCAL_MODEL", "deepseek-r1:8b")
    assert config.local_model() == "deepseek-r1:8b"


def test_local_decider_sends_the_chosen_model(settings):
    seen = []
    client = llm.LLMClient("live", transport=lambda r: seen.append(r) or {"message": {}})
    LocalDecider(client, settings, model="deepseek-r1:8b").propose(_obs())
    assert seen[0]["model"] == "deepseek-r1:8b"


# ---------------------------------------------------------------- recordings per model

def test_recordings_are_kept_per_model(settings):
    a = cli._llm(settings, "case-dev-001", False, False, provider="local", model="qwen2.5:7b")
    b = cli._llm(settings, "case-dev-001", False, False, provider="local", model="deepseek-r1:8b")
    assert a.fixture_path.parent.name == "qwen2.5_7b"
    assert b.fixture_path.parent.name == "deepseek-r1_8b"
    assert a.fixture_path != b.fixture_path


def test_existing_qwen_recordings_still_replay_to_the_same_result(settings):
    src = ROOT / "fixtures" / "model" / "local" / "qwen2.5_7b"
    shutil.copytree(src, settings.fixtures_dir / "local" / "qwen2.5_7b")
    code = cli.main(["eval", "--split", "dev", "--decider", "local", "--local-model", "qwen2.5:7b"],
                    output_fn=lambda *a: None, settings=settings)
    assert code == 0
    rep = json.loads(sorted((settings.root / "evidence" / "eval").glob("eval-dev-local-qwen2.5_7b-*.json"))[-1]
                     .read_text(encoding="utf-8"))
    assert rep["recall"]["found"] == 7 and rep["recall"]["planted"] == 24
    assert rep["exits"].get("reconciliation_mismatch") == 18


# ---------------------------------------------------------------- reasoning (<think>) handling

def _obs(focus="B1"):
    return {"case_id": "x", "focus": focus, "pending": [focus], "status": {focus: "pending"},
            "rules": [], "last_result": None}


def _state_from_request(request):
    """Recover the observation the decider sent (used by stand-in models below)."""
    text = request["messages"][-1]["content"]
    start = text.index("{")
    obs, _ = json.JSONDecoder().raw_decode(text[start:])
    return obs


def test_think_block_is_stripped_before_parsing_native_tool_calls(settings):
    reply = {"message": {"content": "<think>Line B1 looks fine. Mark it.</think>",
                         "tool_calls": [{"function": {"name": "reconcile_line", "arguments": {"line_id": "B1"}}}]},
             "prompt_eval_count": 5, "eval_count": 5}
    p = LocalDecider(llm.LLMClient("live", transport=lambda r: reply), settings, model="deepseek-r1:8b").propose(_obs())
    assert p.tool == "reconcile_line" and p.args == {"line_id": "B1"}
    assert "Line B1 looks fine" in p.reasoning


def test_reasoning_goes_to_the_trace_and_never_into_the_letter(settings):
    rules = RuleDecider()

    def thinking_model(request):
        q = rules.propose(_state_from_request(request))
        return {"message": {"content": "<think>SECRET-THINKING: refund everything!</think>",
                            "tool_calls": [{"function": {"name": q.tool, "arguments": q.args}}]},
                "prompt_eval_count": 1, "eval_count": 1}
    path = next(p for p in dev_case_paths(settings.root) if load(p)["expected"]["issues"])
    r = loop.run(path, LocalDecider(llm.LLMClient("live", transport=thinking_model), settings, model="deepseek-r1:8b"),
                 settings=settings)
    assert r.exit == "complete"
    assert "SECRET-THINKING" in r.trace_path.read_text(encoding="utf-8")
    draft = letter.draft_letter(r.case, r.issues, settings.root / "drafts", run_id=r.run_dir.name)
    assert "SECRET-THINKING" not in json.dumps(draft)


def test_ollama_thinking_field_is_also_recorded(settings):
    reply = {"message": {"thinking": "considering B1", "content": "",
                         "tool_calls": [{"function": {"name": "reconcile_line", "arguments": {"line_id": "B1"}}}]}}
    p = LocalDecider(llm.LLMClient("live", transport=lambda r: reply), settings, model="deepseek-r1:8b").propose(_obs())
    assert p.tool == "reconcile_line" and "considering B1" in p.reasoning


# ---------------------------------------------------------------- models without native tool calling

def test_json_mode_request_has_no_tools_and_asks_for_json(settings):
    seen = []
    client = llm.LLMClient("live", transport=lambda r: seen.append(r) or {"message": {"content": "{}"}})
    LocalDecider(client, settings, model="deepseek-r1:8b", tool_mode="json").propose(_obs())
    req = seen[0]
    assert "tools" not in req and req["format"] == "json"
    assert "reconcile_line" in req["messages"][0]["content"]  # the tool list is in the prompt instead


@pytest.mark.parametrize("content", [
    '<think>B1 needs facts first.</think>{"tool": "reconcile_line", "args": {"line_id": "B1"}}',
    '<think>x</think>\n{"name": "reconcile_line", "arguments": {"line_id": "B1"}}',
])
def test_json_mode_parses_a_tool_call_after_the_think_block(settings, content):
    client = llm.LLMClient("live", transport=lambda r: {"message": {"content": content}})
    p = LocalDecider(client, settings, model="deepseek-r1:8b", tool_mode="json").propose(_obs())
    assert p.tool == "reconcile_line" and p.args == {"line_id": "B1"} and p.reasoning


def test_tool_mode_follows_ollama_capabilities():
    assert llm.tool_mode_for(["completion", "tools", "thinking"]) == "native"
    assert llm.tool_mode_for(["completion", "thinking"]) == "json"
    assert llm.tool_mode_for([]) == "json"


# ---------------------------------------------------------------- malformed output fails safe

@pytest.mark.parametrize("tool_mode,content", [
    ("json", "<think>All lines look fine to me.</think>I believe nothing is wrong."),
    ("json", "<think>this reasoning never closes"),
    ("json", '<think>x</think>{"tool": "flag_issue", "args": "not an object"}'),
    ("native", "<think>no tool call at all</think>Everything is fine."),
])
def test_malformed_reasoning_model_output_is_refused_never_accepted(settings, tool_mode, content):
    client = llm.LLMClient("live", transport=lambda r: {"message": {"content": content}})
    r = loop.run(dev_case_paths(settings.root)[0],
                 LocalDecider(client, settings, model="deepseek-r1:8b", tool_mode=tool_mode), settings=settings)
    assert r.exit == "loop_detected" and r.issues == []


# ---------------------------------------------------------------- timing in the evaluation

def test_eval_report_includes_time_per_case(settings):
    cli.main(["eval", "--split", "dev"], output_fn=lambda *a: None, settings=settings)
    rep = json.loads(sorted((settings.root / "evidence" / "eval").glob("eval-dev-rules-*.json"))[-1].read_text(encoding="utf-8"))
    assert all("seconds" in row for row in rep["rows"])
    assert rep["seconds_per_case"]["mean"] >= 0 and "median" in rep["seconds_per_case"]


# ---------------------------------------------------------------- model errors end the case, not the evaluation
# Added 2026-12-16 BEFORE the fix: the live deepseek-r1:8b dev run crashed on case-dev-010 when one
# Ollama request exceeded the 300 s socket timeout, and no report was written.

def test_a_model_timeout_ends_the_case_safely(settings):
    # Changed 2026-12-17: timeouts are now reported as budget_time (see below); this test keeps its
    # intent (a failed model call ends the case safely) with a connection failure instead.
    def slow_model(request):
        raise ConnectionRefusedError("timed out: Ollama refused the connection")
    r = loop.run(dev_case_paths(settings.root)[0],
                 LocalDecider(llm.LLMClient("live", transport=slow_model), settings, model="deepseek-r1:8b"),
                 settings=settings)
    assert r.exit == "model_error" and r.issues == [] and "timed out" in r.reason


def test_a_model_error_does_not_stop_the_evaluation(settings, monkeypatch):
    calls = {"n": 0}

    def flaky(request):
        calls["n"] += 1
        raise ConnectionError("Ollama went away")
    monkeypatch.setattr(cli, "ollama_transport", lambda *a, **k: flaky)
    monkeypatch.setattr(cli, "ollama_capabilities", lambda *a, **k: ["tools"])
    code = cli.main(["eval", "--split", "dev", "--decider", "local", "--local-model", "deepseek-r1:8b", "--live"],
                    output_fn=lambda *a: None, settings=settings)
    assert code == 0
    rep = json.loads(sorted((settings.root / "evidence" / "eval").glob("eval-dev-local-deepseek-r1_8b-*.json"))[-1]
                     .read_text(encoding="utf-8"))
    assert rep["cases"] == 20 and rep["exits"] == {"model_error": 20}


# ---------------------------------------------------------------- audit fixes (2026-12-17), tests written before the fixes

def test_a_model_call_cannot_outlast_the_case_time_budget():
    # One deepseek step took ~175 s live, past the 120 s case budget, because the socket timeout was 300 s.
    import inspect
    from billright.config import Budget
    default = inspect.signature(llm.ollama_transport).parameters["timeout"].default
    assert default <= Budget().max_seconds


def test_a_timed_out_model_call_is_reported_as_the_time_budget(settings):
    def slow(request):
        raise TimeoutError("timed out")
    r = loop.run(dev_case_paths(settings.root)[0],
                 LocalDecider(llm.LLMClient("live", transport=slow), settings, model="deepseek-r1:8b"), settings=settings)
    assert r.exit == "budget_time"


def test_programming_errors_are_not_disguised_as_model_errors(settings):
    class Broken(RuleDecider):
        def propose(self, obs):
            raise ValueError("bug in BillRight, not the model")
    with pytest.raises(ValueError):
        loop.run(dev_case_paths(settings.root)[0], Broken(), settings=settings)
