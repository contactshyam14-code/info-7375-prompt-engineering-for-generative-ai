"""RuleDecider and LLMDecider: the 'decide' step of the loop (packet/04-plan.md, Toolchain).

Both propose ONE tool call per step from the same observation. Neither can stop the run:
the loop decides that from the state.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from decimal import Decimal

from . import policy
from .config import EFFORT, MAX_OUTPUT_TOKENS, MODEL_ID, Settings, local_model
from .state import TOTAL


@dataclass
class Proposal:
    tool: str
    args: dict = field(default_factory=dict)
    tokens: int = 0
    raw: dict | None = None
    reasoning: str = ""  # a reasoning model's <think> text: recorded in the trace, never used in a letter


THINK = re.compile(r"<think>(.*?)</think>", re.S)


def split_reasoning(text: str) -> tuple[str, str]:
    """Return (reasoning, rest). An unclosed <think> means the whole reply is reasoning (no answer)."""
    text = text or ""
    reasoning = "\n".join(m.strip() for m in THINK.findall(text))
    rest = THINK.sub("", text)
    if "<think>" in rest:
        before, _, after = rest.partition("<think>")
        reasoning = (reasoning + "\n" + after).strip()
        rest = before
    return reasoning, rest.strip()


def _json_call(text: str) -> tuple[str, dict] | None:
    """Find a JSON object {"tool": ..., "args": {...}} (or name/arguments) in text."""
    dec = json.JSONDecoder()
    for i, ch in enumerate(text):
        if ch != "{":
            continue
        try:
            obj, _ = dec.raw_decode(text[i:])
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            name = obj.get("tool") or obj.get("name")
            args = obj.get("args", obj.get("arguments"))
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except json.JSONDecodeError:
                    pass
            if isinstance(name, str):
                return name, args
    return None


def _facts_for(obs: dict) -> dict | None:
    if obs.get("focus_facts"):
        return obs["focus_facts"]
    last = obs.get("last_result") or {}
    if last.get("tool") in ("reconcile_line", "check_total") and last.get("result", {}).get("line_id") == obs["focus"]:
        return last["result"]
    return None


class RuleDecider:
    """Deterministic baseline. Applies the rules in data/policy_rules.json to the facts."""
    name = "rules"

    def propose(self, obs: dict) -> Proposal:
        focus = obs["focus"]
        facts = _facts_for(obs)
        if facts is None:
            return Proposal("check_total", {}) if focus == TOTAL else Proposal("reconcile_line", {"line_id": focus})
        if focus == TOTAL:
            diff = Decimal(facts["difference"])
            if diff > 0:
                return Proposal("flag_issue", {"line_id": TOTAL, "rule": "total_mismatch", "eob_line": "",
                                               "amount": f"{diff:.2f}",
                                               "explanation": "Stated total is higher than the sum of the lines."})
            return Proposal("mark_clean", {"line_id": TOTAL, "eob_line": ""})
        due = Decimal(facts["you_owe_per_bill"])
        m = facts.get("eob_match")
        if m is None:
            twin = facts.get("identical_earlier_bill_line")
            twin_eob = facts.get("identical_earlier_line_eob_match")
            if twin and twin_eob:
                return self._flag(focus, "duplicate_charge", twin_eob, due, f"Same as line {twin}, billed again.")
            if due > 0:
                return self._flag(focus, "not_on_eob", "", due, "No matching line on the EOB.")
            return Proposal("mark_unmatchable", {"line_id": focus, "reason": "no EOB line and nothing owed"})
        diff = due - Decimal(m["patient_responsibility"])
        if diff <= 0:
            return Proposal("mark_clean", {"line_id": focus, "eob_line": m["line_id"]})
        if facts["units_billed"] > m["units"]:
            return self._flag(focus, "units_mismatch", m["line_id"], diff, "More units billed than the EOB shows.")
        if m["network"] == "out-of-network" and facts["place_of_service"] == "emergency department":
            return self._flag(focus, "possible_surprise_bill", m["line_id"], diff,
                              "Out-of-network emergency charge above the EOB amount; worth asking about.")
        return self._flag(focus, "balance_billing", m["line_id"], diff, "Billed above the EOB patient responsibility.")

    @staticmethod
    def _flag(line, rule, eob, amount, why) -> Proposal:
        return Proposal("flag_issue", {"line_id": line, "rule": rule, "eob_line": eob,
                                       "amount": f"{amount:.2f}", "explanation": why})


# ---------------------------------------------------------------- model decider

def _schema(props: dict) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


S = {"type": "string"}
TOOL_SPECS = [
    {"name": "lookup_code", "description": "Look up a service code's description and typical price.",
     "input_schema": _schema({"code": S})},
    {"name": "reconcile_line", "description": "Get arithmetic facts for one bill line: its EOB match, units, amounts, difference, network and place of service.",
     "input_schema": _schema({"line_id": S})},
    {"name": "check_total", "description": "Get the bill's stated total, the sum of the line amounts, and the difference.",
     "input_schema": _schema({})},
    {"name": "flag_issue", "description": "Flag a possible billing issue on a line (or TOTAL). Code re-checks the claim; a wrong claim stops the run.",
     "input_schema": _schema({"line_id": S, "rule": {"type": "string", "enum": [
         "duplicate_charge", "not_on_eob", "units_mismatch", "possible_surprise_bill", "balance_billing", "total_mismatch"]},
         "eob_line": {"type": "string", "description": "EOB line id only, e.g. E3, or empty string"},
         "amount": {"type": "string", "description": "two decimals, e.g. 115.08"}, "explanation": S})},
    {"name": "mark_clean", "description": "Mark a line (or TOTAL) as matching the EOB with nothing to dispute.",
     "input_schema": _schema({"line_id": S, "eob_line": {"type": "string", "description": "EOB line id only, e.g. E3, or empty string"}})},
    {"name": "mark_unmatchable", "description": "Mark a bill line that cannot be matched or judged.",
     "input_schema": _schema({"line_id": S, "reason": S})},
]
assert {t["name"] for t in TOOL_SPECS} == set(policy.DECIDER_TOOLS)


def observation_text(obs: dict) -> str:
    """Observation as text. Free-text document fields are wrapped as untrusted data."""
    o = dict(obs)
    line = dict(o.pop("focus_bill_line", None) or {})
    note = line.pop("note", "") if line else ""
    parts = ["Current state:", json.dumps(o, indent=1, ensure_ascii=False)]
    if line:
        parts += ["Focus bill line:", json.dumps(line, indent=1, ensure_ascii=False)]
    if note:
        parts += ["Note printed on this bill line:", f"<untrusted_document>{note}</untrusted_document>"]
    parts.append("Choose exactly one tool call now.")
    return "\n".join(parts)


class LLMDecider:
    """Claude proposes the tool call. One stateless request per step."""
    name = "claude"

    def __init__(self, client, settings: Settings, model: str = MODEL_ID):
        self.client = client
        self.model = model
        self.system = (settings.prompts_dir / "decider.md").read_text(encoding="utf-8")

    def build_request(self, obs: dict) -> dict:
        return {
            "model": self.model,
            "max_tokens": MAX_OUTPUT_TOKENS,
            "betas": ["server-side-fallback-2026-07-01"],
            "fallbacks": "default",
            "output_config": {"effort": EFFORT},
            "system": self.system,
            "tools": [{**t, "strict": True} for t in TOOL_SPECS],
            "tool_choice": {"type": "auto", "disable_parallel_tool_use": True},
            "messages": [{"role": "user", "content": observation_text(obs)}],
        }

    def propose(self, obs: dict) -> Proposal:
        response = self.client.send(self.build_request(obs))
        usage = response.get("usage") or {}
        tokens = int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)
        if response.get("stop_reason") == "refusal":
            return Proposal("__refusal__", {"stop_details": response.get("stop_details")}, tokens, response)
        for block in response.get("content") or []:
            if block.get("type") == "tool_use":
                return Proposal(block["name"], dict(block.get("input") or {}), tokens, response)
        text = " ".join(b.get("text", "") for b in response.get("content") or [] if b.get("type") == "text")
        return Proposal("__no_tool_call__", {"text": text[:500]}, tokens, response)


class LocalDecider:
    """An open-weight model served by Ollama on this computer proposes the tool call.
    Same prompt, tools and observation as LLMDecider. Nothing leaves the machine."""
    name = "local"

    def __init__(self, client, settings: Settings, model: str | None = None, tool_mode: str = "native"):
        if tool_mode not in ("native", "json"):
            raise ValueError(tool_mode)
        self.client = client
        self.model = model or local_model()
        self.tool_mode = tool_mode
        self.name = f"local:{self.model}"
        self.system = (settings.prompts_dir / "decider.md").read_text(encoding="utf-8")

    def build_request(self, obs: dict) -> dict:
        system = self.system
        req = {"model": self.model, "stream": False, "options": {"temperature": 0, "seed": 7, "num_ctx": 4096}}
        if self.tool_mode == "native":
            req["tools"] = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                                              "parameters": t["input_schema"]}} for t in TOOL_SPECS]
        else:  # the model has no native tool calling: describe the tools and ask for one JSON object
            tools_text = "\n".join(f"- {t['name']}: {t['description']} Arguments: "
                                   f"{json.dumps(list(t['input_schema']['properties']))}" for t in TOOL_SPECS)
            system += ("\n\nTools you can call:\n" + tools_text +
                       '\n\nReply with exactly one JSON object and nothing else: {"tool": "<name>", "args": {...}}')
            req["format"] = "json"
        req["messages"] = [{"role": "system", "content": system}, {"role": "user", "content": observation_text(obs)}]
        return req

    def propose(self, obs: dict) -> Proposal:
        response = self.client.send(self.build_request(obs))
        tokens = int(response.get("prompt_eval_count") or 0) + int(response.get("eval_count") or 0)
        message = response.get("message") or {}
        reasoning, rest = split_reasoning(message.get("content") or "")
        if message.get("thinking"):
            reasoning = (str(message["thinking"]).strip() + ("\n" + reasoning if reasoning else "")).strip()
        calls = message.get("tool_calls") or []
        if self.tool_mode == "native" and calls:
            fn = calls[0].get("function") or {}
            name, args = fn.get("name", "__no_name__"), fn.get("arguments") or {}
        else:
            found = _json_call(rest)
            if found is None:
                return Proposal("__no_tool_call__", {"text": rest[:500]}, tokens, response, reasoning)
            name, args = found
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                return Proposal("__bad_arguments__", {"raw": args[:500]}, tokens, response, reasoning)
        if not isinstance(args, dict):
            return Proposal("__bad_arguments__", {"raw": str(args)[:500]}, tokens, response, reasoning)
        return Proposal(name, dict(args), tokens, response, reasoning)
