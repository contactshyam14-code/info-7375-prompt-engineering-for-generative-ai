"""Agent loop: observe, decide, act, record, stop (packet/04-plan.md, The loop and Exits).

The decider only proposes. Code checks policy, runs the tool, re-checks every flag with
arithmetic, records each step, and decides when to stop. "The model said done" is not an exit.
"""
from __future__ import annotations

import http.client
import json
import re
import time
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from . import policy, reconcile, tools
from .config import Budget, Settings, default_settings
from .errors import Refusal
from .llm import G3Declined, NoRecording
from .state import TOTAL, State
from .trace import Trace, new_run_id

CLINICAL = re.compile(
    r"(didn'?t|did not|never) need|unnecessary|not (medically )?necessary|medical(ly)? necess|"
    r"shouldn'?t have (been )?(done|ordered)|wrong (treatment|diagnosis)|malpractice", re.I)


@dataclass
class Result:
    exit: str
    case_id: str
    reason: str = ""
    issues: list = field(default_factory=list)
    status: dict = field(default_factory=dict)
    steps: int = 0
    tokens: int = 0
    seconds: float = 0.0
    decider: str = ""
    disagreements: list = field(default_factory=list)
    trace_path: Path | None = None
    run_dir: Path | None = None
    case: dict | None = None
    mode: str = "eval"


def out_of_scope(text: str | None) -> bool:
    return bool(text) and bool(CLINICAL.search(text))


def _observation(state: State, focus: str, last: dict | None, focus_facts: dict | None = None) -> dict:
    obs = {
        "case_id": state.case["case_id"],
        "focus": focus,
        "pending": state.pending(),
        "status": dict(state.status),
        "rules": sorted(state.rule_ids),
        "last_result": last,
    }
    if focus_facts is not None:
        obs["focus_facts"] = focus_facts
    if focus != TOTAL:
        line = dict(state.bill_line(focus))
        obs["focus_bill_line"] = line
    return obs


def run(path, decider, *, mode: str = "eval", settings: Settings | None = None, budget: Budget = Budget(),
        clock=time.monotonic, user_request: str | None = None, fallback=None) -> Result:
    settings = settings or default_settings()
    path = Path(path)
    run_id = new_run_id(path.stem)
    run_dir = settings.out(mode) / "runs" / run_id
    policy.guard_write(run_dir / "trace.jsonl", mode, settings)
    trace = Trace(run_dir)
    start = clock()
    trace.event("start", mode=mode, input=path.name, decider=getattr(decider, "name", "?"),
                budget=vars(budget) if hasattr(budget, "__dict__") else str(budget))

    def finish(exit_: str, reason: str = "", state: State | None = None, steps=0, tokens=0) -> Result:
        r = Result(exit_, (state.case["case_id"] if state else path.stem), reason,
                   list(state.issues) if state else [], dict(state.status) if state else {},
                   steps, tokens, round(clock() - start, 3), getattr(decider, "name", "?"),
                   list(state.disagreements) if state else [], trace.path, run_dir,
                   state.case if state else None, mode)
        trace.event("exit", exit=exit_, reason=reason, steps=steps, tokens=tokens,
                    issues=[i.to_dict() for i in r.issues], disagreements=r.disagreements,
                    decider=r.decider)
        return r

    # observe: load and check the input before any decider call
    try:
        case = tools.load_own_bill(path, settings) if mode == "own" else tools.load_case(path, settings)
    except Refusal as e:
        return finish(e.exit, e.reason)
    if out_of_scope(user_request or case.get("user_request")):
        return finish("refused_out_of_scope",
                      "Disputes about whether care was needed are out of scope. "
                      "Talk to your provider, insurer or a patient advocate.")
    state = State.new(case, mode, settings)
    trace.event("loaded", case_id=case["case_id"], bill_lines=len(case["bill"]["lines"]),
                eob_lines=len(case["eob"]["lines"]))

    steps = tokens = 0
    last: dict | None = None
    recent: list[str] = []
    facts: dict[str, dict] = {}  # latest arithmetic facts per line, kept across denied steps
    stalled = 0
    while True:
        pending = state.pending()
        if not pending:
            return finish("complete", "every bill line and the total are resolved", state, steps, tokens)
        if steps >= budget.max_steps:
            return finish("budget_steps", f"{steps} steps", state, steps, tokens)
        if tokens >= budget.max_tokens:
            return finish("budget_tokens", f"{tokens} tokens", state, steps, tokens)
        if clock() - start >= budget.max_seconds:
            return finish("budget_time", f"{clock() - start:.1f}s", state, steps, tokens)

        focus = pending[0]
        obs = _observation(state, focus, last, facts.get(focus))
        try:
            proposal = decider.propose(obs)
        except NoRecording as e:
            return finish("no_recording", str(e)[:200], state, steps, tokens)
        except (OSError, http.client.HTTPException, json.JSONDecodeError) as e:
            # A failed model call ends this case safely; nothing it might have said is used.
            # Only transport/server errors are caught here: a bug in BillRight still raises.
            if isinstance(e, TimeoutError) or isinstance(getattr(e, "reason", None), TimeoutError):
                return finish("budget_time", "a model call ran past the case time budget", state, steps, tokens)
            return finish("model_error", f"{type(e).__name__}: {e}"[:200], state, steps, tokens)
        except G3Declined as e:
            trace.event("gate", gate="G3", decision="declined", reason=str(e))
            if fallback is None:
                return finish("g3_declined", str(e), state, steps, tokens)
            decider = fallback
            trace.event("decider_switch", to=getattr(fallback, "name", "?"), reason="G3 not approved; offline")
            continue
        steps += 1
        tokens += proposal.tokens
        trace.event("proposal", step=steps, focus=focus, tool=proposal.tool, args=proposal.args,
                    tokens=proposal.tokens, decider=getattr(decider, "name", "?"))
        if getattr(proposal, "reasoning", ""):
            trace.event("reasoning", step=steps, text=proposal.reasoning[:4000])

        key = json.dumps([proposal.tool, proposal.args], sort_keys=True, default=str)
        recent = (recent + [key])[-budget.max_repeats:]
        if len(recent) == budget.max_repeats and len(set(recent)) == 1:
            return finish("loop_detected", f"{proposal.tool} proposed {budget.max_repeats} times in a row",
                          state, steps, tokens)
        if tokens >= budget.max_tokens:
            return finish("budget_tokens", f"{tokens} tokens", state, steps, tokens)
        stalled += 1
        if stalled > budget.max_stalled_steps:
            return finish("loop_detected", f"no line resolved in {budget.max_stalled_steps} steps", state, steps, tokens)

        decision = policy.check(proposal.tool, proposal.args, state)
        trace.event("policy", step=steps, tool=proposal.tool, allowed=decision.allowed, reason=decision.reason)
        if not decision.allowed:
            last = {"tool": proposal.tool, "error": decision.reason}
            continue

        a = proposal.args
        if proposal.tool in tools.DECIDER_TOOL_FUNCS:
            result = tools.DECIDER_TOOL_FUNCS[proposal.tool](a, state)
            if proposal.tool in ("reconcile_line", "check_total"):
                facts[result["line_id"]] = result
        elif proposal.tool == "flag_issue":
            ok, amount, why = reconcile.verify_claim(state.case, a["rule"], a["line_id"], a["eob_line"], a["amount"])
            trace.event("check", step=steps, line=a["line_id"], claimed_rule=a["rule"], claimed_amount=a["amount"],
                        recomputed=amount, ok=ok, reason=why)
            if not ok:
                return finish("reconciliation_mismatch", f"line {a['line_id']}: {why}", state, steps, tokens)
            bill = () if a["line_id"] == TOTAL else (a["line_id"],)
            eob = (a["eob_line"],) if a["eob_line"] else ()
            state.issues.append(reconcile.Issue(a["rule"], bill, eob, amount))
            state.status[a["line_id"]] = "flagged"
            stalled = 0
            result = {"flagged": a["line_id"], "rule": a["rule"], "amount": f"{amount:.2f}",
                      "explanation": a["explanation"]}
        else:  # mark_clean / mark_unmatchable
            arithmetic = reconcile.analyze(state.case)[a["line_id"]]
            if arithmetic["rule"]:
                state.disagreements.append({"line": a["line_id"], "decider": proposal.tool,
                                            "arithmetic_rule": arithmetic["rule"],
                                            "arithmetic_amount": f"{arithmetic['amount']:.2f}"})
            state.status[a["line_id"]] = "matched" if proposal.tool == "mark_clean" else "unmatchable"
            stalled = 0
            result = {"line": a["line_id"], "status": state.status[a["line_id"]]}
        trace.event("tool_result", step=steps, tool=proposal.tool, result=result)
        last = {"tool": proposal.tool, "result": result}
