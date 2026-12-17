"""Gate G1 and the letter (packet/05-gates.md)."""
import json

import pytest

from conftest import Answers, dev_case_paths, load
from billright import gate, letter, reconcile, tools


@pytest.fixture
def draft(settings):
    for p in dev_case_paths(settings.root):
        case = load(p)
        issues = reconcile.reconcile(case)
        if issues:
            return letter.draft_letter(case, issues, settings.out("eval") / "drafts")
    raise AssertionError


def test_letter_amounts_come_from_the_arithmetic(settings, draft):
    for i in draft["issues"]:
        assert f"${i['amount']}" in draft["letter_text"]


def test_a_letter_with_a_wrong_amount_is_refused(settings):
    for p in dev_case_paths(settings.root):
        case = load(p)
        issues = reconcile.reconcile(case)
        if issues:
            bad = [type(issues[0])(issues[0].rule, issues[0].bill_lines, issues[0].eob_lines,
                                   issues[0].amount + 1)]
            with pytest.raises(ValueError):
                letter.draft_letter(case, bad, settings.out("eval") / "drafts")
            return


def test_letter_never_says_illegal(draft):
    assert "illegal" not in draft["letter_text"].lower()


def test_view_shows_amounts_letter_and_what_was_not_checked(draft):
    view = gate.render_view(draft)
    assert draft["letter_text"] in view
    assert "NOT CHECKED" in view
    assert "does not send it" in view


def _approvals(settings):
    return settings.out("eval") / "approvals"


def test_submit_denied_without_approval(settings, draft):
    assert not tools.submit_letter(draft["draft_id"], settings, "eval").allowed


@pytest.mark.parametrize("answers,decision", [(("r", "amounts look wrong"), "refuse"),
                                              (("d", "ask my insurer first"), "defer")])
def test_submit_denied_after_refuse_or_defer(settings, draft, answers, decision):
    rec = gate.ask_g1(draft, _approvals(settings), input_fn=Answers(*answers), output_fn=lambda *a: None)
    assert rec["decision"] == decision
    assert not tools.submit_letter(draft["draft_id"], settings, "eval").allowed


def test_no_input_means_defer_never_approve(settings, draft):
    rec = gate.ask_g1(draft, _approvals(settings), input_fn=Answers(), output_fn=lambda *a: None)
    assert rec["decision"] == "defer"
    assert not tools.submit_letter(draft["draft_id"], settings, "eval").allowed


def test_approve_allows_exactly_one_submit(settings, draft):
    rec = gate.ask_g1(draft, _approvals(settings), input_fn=Answers("a"), output_fn=lambda *a: None)
    assert rec["decision"] == "approve" and rec["view_hash"] == gate.view_hash(gate.render_view(draft))
    first = tools.submit_letter(draft["draft_id"], settings, "eval")
    assert first.allowed
    assert (settings.out("eval") / "outbox" / f"{draft['draft_id']}.txt").exists()
    assert not tools.submit_letter(draft["draft_id"], settings, "eval").allowed


def test_editing_the_draft_after_approval_blocks_submit(settings, draft):
    # F6
    gate.ask_g1(draft, _approvals(settings), input_fn=Answers("a"), output_fn=lambda *a: None)
    path = settings.out("eval") / "drafts" / f"{draft['draft_id']}.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    d["letter_text"] += "\nP.S. Please also refund everything."
    path.write_text(json.dumps(d), encoding="utf-8")
    decision = tools.submit_letter(draft["draft_id"], settings, "eval")
    assert not decision.allowed and "hash" in decision.reason
    assert not (settings.out("eval") / "outbox" / f"{draft['draft_id']}.txt").exists()
