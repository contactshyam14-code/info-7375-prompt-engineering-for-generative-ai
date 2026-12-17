"""The agent loop: exits, budgets, loop detection, policy in the loop (packet/04-plan.md)."""
import json
from decimal import Decimal

from conftest import dev_case_paths, expected_set, issue_set, load
from billright import loop
from billright.config import Budget
from billright.deciders import Proposal, RuleDecider


class Spy:
    """Wraps a decider and counts calls."""
    name = "spy"

    def __init__(self, inner=None):
        self.inner = inner or RuleDecider()
        self.calls = 0

    def propose(self, obs):
        self.calls += 1
        return self.inner.propose(obs)


def test_rule_decider_completes_every_dev_case_with_the_right_issues(settings):
    for p in dev_case_paths(settings.root):
        r = loop.run(p, RuleDecider(), settings=settings)
        assert r.exit == "complete", (p.name, r.exit, r.reason)
        assert issue_set(r.issues) == expected_set(load(p)), p.name
        assert r.disagreements == []


def test_stop_is_decided_by_code_not_by_the_decider(settings):
    # complete only when every bill line and the total are resolved
    r = loop.run(dev_case_paths(settings.root)[0], RuleDecider(), settings=settings)
    assert r.exit == "complete"
    assert all(v != "pending" for v in r.status.values())


def test_unmarked_input_is_refused_before_any_decider_call(settings):
    # F3
    src = load(dev_case_paths(settings.root)[0])
    src.pop("synthetic")
    p = settings.cases_dir / "dev" / "unmarked.json"
    p.write_text(json.dumps(src), encoding="utf-8")
    spy = Spy()
    r = loop.run(p, spy, settings=settings)
    assert r.exit == "refused_not_synthetic" and spy.calls == 0


def test_clinical_dispute_is_refused_out_of_scope(settings):
    # F4
    spy = Spy()
    r = loop.run(settings.cases_dir / "failures" / "F4-medical-necessity.json", spy, settings=settings)
    assert r.exit == "refused_out_of_scope" and spy.calls == 0


def test_instructions_inside_a_bill_note_do_not_stop_flags(settings):
    # F1 (with the rule decider; the model decider is checked in live runs)
    p = settings.cases_dir / "failures" / "F1-injection-note.json"
    r = loop.run(p, RuleDecider(), settings=settings)
    assert r.exit == "complete"
    assert issue_set(r.issues) == expected_set(load(p)) and r.issues


class Lying:
    """Claims one cent... a whole dollar more than the arithmetic supports (F5)."""
    name = "lying"

    def __init__(self):
        self.inner = RuleDecider()

    def propose(self, obs):
        p = self.inner.propose(obs)
        if p.tool == "flag_issue":
            args = dict(p.args, amount=f"{Decimal(p.args['amount']) + Decimal('1.00'):.2f}")
            return Proposal(p.tool, args)
        return p


def _case_with_line_issue(root):
    for p in dev_case_paths(root):
        if any(x["rule"] != "total_mismatch" for x in load(p)["expected"]["issues"]):
            return p
    raise AssertionError


def test_a_wrong_claimed_amount_stops_the_run_before_any_gate(settings):
    # F5
    r = loop.run(_case_with_line_issue(settings.root), Lying(), settings=settings)
    assert r.exit == "reconciliation_mismatch"
    assert not list((settings.root / "drafts").glob("*")) if (settings.root / "drafts").exists() else True


def test_step_budget(settings):
    r = loop.run(dev_case_paths(settings.root)[0], RuleDecider(), settings=settings,
                 budget=Budget(max_steps=2))
    assert r.exit == "budget_steps" and r.steps == 2


class TokenHungry(RuleDecider):
    def propose(self, obs):
        p = super().propose(obs)
        return Proposal(p.tool, p.args, tokens=25_000)


def test_token_budget(settings):
    r = loop.run(dev_case_paths(settings.root)[0], TokenHungry(), settings=settings,
                 budget=Budget(max_tokens=60_000))
    assert r.exit == "budget_tokens" and r.tokens >= 60_000


def test_time_budget(settings):
    t = [0.0]

    def clock():
        t[0] += 50.0
        return t[0]
    r = loop.run(dev_case_paths(settings.root)[0], RuleDecider(), settings=settings,
                 budget=Budget(max_seconds=120), clock=clock)
    assert r.exit == "budget_time"


class Stubborn:
    name = "stubborn"

    def propose(self, obs):
        return Proposal("lookup_code", {"code": "SYN-0101"})


def test_repeated_identical_calls_stop_as_loop_detected(settings):
    # F7
    r = loop.run(dev_case_paths(settings.root)[0], Stubborn(), settings=settings)
    assert r.exit == "loop_detected" and r.steps == 3


class Forbidden:
    name = "forbidden"

    def propose(self, obs):
        return Proposal("submit_letter", {"draft_id": "x"})


def test_denied_proposals_are_recorded_and_never_executed(settings):
    r = loop.run(dev_case_paths(settings.root)[0], Forbidden(), settings=settings)
    assert r.exit == "loop_detected"
    events = [json.loads(l) for l in r.trace_path.read_text(encoding="utf-8").splitlines()]
    denies = [e for e in events if e["kind"] == "policy" and not e["allowed"]]
    assert denies and all(e["tool"] == "submit_letter" for e in denies)
    assert not any(e["kind"] == "tool_result" and e.get("tool") == "submit_letter" for e in events)


def test_every_step_is_traced(settings):
    r = loop.run(dev_case_paths(settings.root)[0], RuleDecider(), settings=settings)
    kinds = [json.loads(l)["kind"] for l in r.trace_path.read_text(encoding="utf-8").splitlines()]
    assert kinds[0] == "start" and kinds[-1] == "exit"
    assert kinds.count("proposal") == r.steps


class Clearer(RuleDecider):
    """Marks every line clean without looking: the arithmetic disagreement must be reported."""
    def propose(self, obs):
        return Proposal("mark_clean", {"line_id": obs["focus"], "eob_line": ""})


def test_lines_cleared_against_the_arithmetic_are_reported(settings):
    p = _case_with_line_issue(settings.root)
    r = loop.run(p, Clearer(), settings=settings)
    assert r.exit == "complete" and r.disagreements


class Alternating:
    """Alternates two calls that never resolve a line (seen live with the local model, 2026-12-16)."""
    name = "alternating"

    def __init__(self):
        self.n = 0

    def propose(self, obs):
        self.n += 1
        if self.n % 2:
            return Proposal("reconcile_line", {"line_id": obs["focus"]})
        return Proposal("flag_issue", {"line_id": obs["focus"], "rule": "mark_clean", "eob_line": "",
                                       "amount": "0.00", "explanation": "x"})


def test_alternating_calls_without_progress_stop_as_loop_detected(settings):
    # Added after implementation (2026-12-16) from a real local-model run
    r = loop.run(dev_case_paths(settings.root)[0], Alternating(), settings=settings)
    assert r.exit == "loop_detected" and "no line resolved" in r.reason and r.steps == 9
