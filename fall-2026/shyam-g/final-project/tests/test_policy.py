"""Permission policy enforced in code (packet/03-action-surface.md)."""
import json
import re

import pytest

from conftest import ROOT, dev_case_paths
from billright import policy, tools
from billright.errors import Refusal
from billright.state import State


def documented_tools() -> set[str]:
    text = (ROOT / "packet" / "03-action-surface.md").read_text(encoding="utf-8")
    section = text.split("## Tools", 1)[1].split("\n## ", 1)[0]
    return set(re.findall(r"^\| `([a-z_]+)\(", section, re.M))


def test_registered_tools_match_the_action_surface_table():
    # CONTRACT: the set of registered tools is exactly the set in the action-surface table
    assert policy.REGISTERED_TOOLS == documented_tools()


def test_no_tool_can_pay_email_or_fax():
    for name in policy.REGISTERED_TOOLS:
        assert not any(word in name for word in ("pay", "email", "fax", "http", "send_"))


def test_load_case_rejects_a_path_outside_data_cases(settings):
    with pytest.raises(Refusal) as e:
        tools.load_case(settings.root / "data" / "policy_rules.json", settings)
    assert e.value.exit == "refused_path"


def test_load_case_rejects_dotdot_escape(settings):
    sneaky = settings.cases_dir / "dev" / ".." / ".." / "policy_rules.json"
    with pytest.raises(Refusal) as e:
        tools.load_case(sneaky, settings)
    assert e.value.exit == "refused_path"


def test_load_case_accepts_a_marked_dev_case(settings):
    case = tools.load_case(dev_case_paths(settings.root)[0], settings)
    assert case["synthetic"] is True


def test_load_case_refuses_input_without_the_synthetic_marker(settings):
    # F3
    src = json.loads(dev_case_paths(settings.root)[0].read_text(encoding="utf-8"))
    src.pop("synthetic")
    p = settings.cases_dir / "dev" / "unmarked.json"
    p.write_text(json.dumps(src), encoding="utf-8")
    with pytest.raises(Refusal) as e:
        tools.load_case(p, settings)
    assert e.value.exit == "refused_not_synthetic"


@pytest.fixture
def state(settings):
    case = tools.load_case(dev_case_paths(settings.root)[0], settings)
    return State.new(case, "eval", settings)


def test_flag_issue_rejects_a_rule_not_in_policy_rules(state):
    line = state.case["bill"]["lines"][0]["line_id"]
    d = policy.check("flag_issue", {"line_id": line, "rule": "made_up_rule", "eob_line": "",
                                    "amount": "1.00", "explanation": "x"}, state)
    assert not d.allowed


def test_flag_issue_rejects_an_unknown_line(state):
    d = policy.check("flag_issue", {"line_id": "B999", "rule": "balance_billing", "eob_line": "",
                                    "amount": "1.00", "explanation": "x"}, state)
    assert not d.allowed


def test_the_decider_cannot_propose_load_gate_or_send_tools(state):
    for name in ("load_case", "load_own_bill", "draft_letter", "request_approval", "submit_letter", "pay_bill"):
        assert not policy.check(name, {}, state).allowed, name


def test_write_locations_depend_on_mode(settings):
    assert policy.allowed_write(settings.root / "drafts" / "x.json", "eval", settings)
    assert not policy.allowed_write(settings.root / "data" / "x.json", "eval", settings)
    assert policy.allowed_write(settings.root / "my-bills" / "out" / "drafts" / "x.json", "own", settings)
    assert not policy.allowed_write(settings.root / "drafts" / "x.json", "own", settings)
    assert not policy.allowed_write(settings.root / "my-bills" / "x.csv", "own", settings)
