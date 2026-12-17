"""Own-bill mode (packet/01-brief.md 'Two modes', packet/02-data-boundary.md)."""
import json

import pytest

from conftest import Answers, expected_set, issue_set, load
from billright import cli, loop, tools
from billright.deciders import RuleDecider
from billright.errors import Refusal


@pytest.fixture
def bills(settings):
    d = settings.root / "my-bills"
    d.mkdir()
    sample = settings.root / "data" / "samples" / "sample-own-bill.csv"
    (d / "visit.csv").write_text(sample.read_text(encoding="utf-8"), encoding="utf-8")
    return d


def test_own_bill_outside_my_bills_is_refused(settings):
    with pytest.raises(Refusal) as e:
        tools.load_own_bill(settings.root / "data" / "samples" / "sample-own-bill.csv", settings)
    assert e.value.exit == "refused_path"


def test_wrong_template_columns_are_refused(settings, bills):
    (bills / "bad.csv").write_text("source,date,amount\nbill,2026-01-01,5\n", encoding="utf-8")
    with pytest.raises(Refusal) as e:
        tools.load_own_bill(bills / "bad.csv", settings)
    assert e.value.exit == "refused_bad_template"


def test_example_row_is_skipped(settings, bills):
    text = (bills / "visit.csv").read_text(encoding="utf-8").splitlines()
    text.insert(2, "bill,EXAMPLE,2026-03-02,SYN-0301,Basic blood panel,1,120.00,,,24.00,,office,example")
    (bills / "with-example.csv").write_text("\n".join(text) + "\n", encoding="utf-8")
    case = tools.load_own_bill(bills / "with-example.csv", settings)
    assert all(l["line_id"] != "EXAMPLE" for l in case["bill"]["lines"])


def test_own_bill_offline_finds_the_same_issues_as_the_source_case(settings, bills, no_network):
    r = loop.run(bills / "visit.csv", RuleDecider(), mode="own", settings=settings)
    source = load(settings.cases_dir / "dev" / "case-dev-001.json")
    assert r.exit == "complete"
    assert issue_set(r.issues) == expected_set(source)


def test_own_bill_writes_only_under_my_bills_out(settings, bills, no_network):
    before = {p for p in settings.root.rglob("*") if p.is_file()}
    code = cli.main(["mine", str(bills / "visit.csv")], input_fn=Answers("d", "later"),
                    output_fn=lambda *a: None, settings=settings)
    assert code == 0
    new = {p for p in settings.root.rglob("*") if p.is_file()} - before
    assert new, "expected a report, trace and approval record"
    out = (settings.root / "my-bills" / "out").resolve()
    assert all(out in p.resolve().parents for p in new), sorted(map(str, new))
