"""The independent arithmetic check (packet/04-plan.md, 'The independent check')."""
import random
from decimal import Decimal

from conftest import dev_case_paths, expected_set, issue_set, load
from billright import reconcile

import make_cases


def test_reconcile_matches_ground_truth_on_every_dev_case(root):
    for p in dev_case_paths(root):
        case = load(p)
        assert issue_set(reconcile.reconcile(case)) == expected_set(case), p.name


def test_reconcile_matches_ground_truth_on_200_fresh_generated_cases():
    codes = make_cases.load_codes()
    for i in range(200):
        case = make_cases.make_case(f"fresh-{i}", "test", "fresh-seed", codes)
        assert issue_set(reconcile.reconcile(case)) == expected_set(case), i


def test_reconcile_on_forced_coverage_cases():
    codes = make_cases.load_codes()
    plan = make_cases.coverage_plan(random.Random("cov:plan"), 10, 2)
    for i, forced in enumerate(plan):
        case = make_cases.make_case(f"cov-{i}", "test", "cov", codes, forced=forced)
        assert issue_set(reconcile.reconcile(case)) == expected_set(case)


def _first_issue(root):
    for p in dev_case_paths(root):
        case = load(p)
        issues = reconcile.reconcile(case)
        if issues and issues[0].rule != "total_mismatch":
            return case, issues[0]
    raise AssertionError("no dev case with a line issue")


def test_verify_claim_accepts_the_correct_claim(root):
    case, issue = _first_issue(root)
    ok, amount, _ = reconcile.verify_claim(case, issue.rule, issue.bill_lines[0],
                                           issue.eob_lines[0] if issue.eob_lines else "", issue.amount)
    assert ok and amount == issue.amount


def test_verify_claim_rejects_a_wrong_amount(root):
    # F5: the model claims an amount the arithmetic does not support
    case, issue = _first_issue(root)
    ok, amount, reason = reconcile.verify_claim(case, issue.rule, issue.bill_lines[0],
                                                issue.eob_lines[0] if issue.eob_lines else "",
                                                issue.amount + Decimal("1.00"))
    assert not ok and amount == issue.amount and reason


def test_verify_claim_rejects_a_wrong_rule(root):
    case, issue = _first_issue(root)
    wrong = "not_on_eob" if issue.rule != "not_on_eob" else "balance_billing"
    ok, _, _ = reconcile.verify_claim(case, wrong, issue.bill_lines[0],
                                      issue.eob_lines[0] if issue.eob_lines else "", issue.amount)
    assert not ok


def test_same_code_on_different_dates_is_not_a_duplicate(root):
    # F2
    case = load(root / "data" / "cases" / "failures" / "F2-repeat-code-other-date.json")
    assert reconcile.reconcile(case) == []
