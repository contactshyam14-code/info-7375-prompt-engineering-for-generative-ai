"""Local web UI (added 2026-12-16). Uses App.handle directly, plus one real socket test."""
import json
import re
from urllib.request import urlopen

import pytest

from billright import gate, ui


@pytest.fixture
def app(settings):
    return ui.App(settings, ollama_host="http://127.0.0.1:9")  # nothing listens there: local AI "not running"


def body(res):
    return res[2].decode("utf-8")


def post(app, url, **form):
    return app.handle("POST", url, {"token": app.token, **form})


def run_case(app, case="data/cases/dev/case-dev-011.json"):
    res = post(app, "/run", source="case", path=case, decider="rules")
    assert res[0] == 303
    return res[1]["Location"]


def test_home_lists_dev_and_failure_cases_but_never_heldout(app):
    html = body(app.handle("GET", "/"))
    assert "case-dev-011" in html and "F1-injection-note" in html
    assert "heldout" not in html


def test_post_without_token_is_refused(app):
    res = app.handle("POST", "/run", {"source": "case", "path": "data/cases/dev/case-dev-011.json"})
    assert res[0] == 403


def test_only_listed_files_can_be_run(app):
    res = post(app, "/run", source="case", path="data/policy_rules.json", decider="rules")
    assert res[0] == 400
    res = post(app, "/run", source="case", path="../../etc/passwd", decider="rules")
    assert res[0] == 400


def test_run_page_shows_issues_and_offers_review(app):
    loc = run_case(app)
    html = body(app.handle("GET", loc))
    assert "$115.08" in html and "$77.00" in html and "Review the dispute letter" in html


def test_bad_run_ids_are_rejected(app):
    assert app.handle("GET", "/runs/eval/..%2F..%2Fdata")[0] == 404
    assert app.handle("GET", "/runs/other/x")[0] == 404


def _draft(app):
    loc = run_case(app)
    res = post(app, loc + "/draft")
    assert res[0] == 303
    return res[1]["Location"]


def test_approval_page_shows_the_exact_hashed_text(app):
    loc = _draft(app)
    html = body(app.handle("GET", loc))
    h = re.search(r'name="view_hash" value="([0-9a-f]{64})"', html).group(1)
    assert f"SHA-256 of this text: {h}" in html


def test_approve_with_the_shown_hash_writes_the_letter(app, settings):
    loc = _draft(app)
    html = body(app.handle("GET", loc))
    h = re.search(r'name="view_hash" value="([0-9a-f]{64})"', html).group(1)
    res = post(app, loc + "/decide", decision="approve", reason="", view_hash=h)
    assert res[0] == 303
    done = body(app.handle("GET", res[1]["Location"]))
    assert "Approved" in done
    assert len(list((settings.root / "outbox").glob("*.txt"))) == 1


def test_approve_with_a_stale_hash_writes_nothing(app, settings):
    # F6 in the browser: the page was shown, then the draft changed
    loc = _draft(app)
    did = loc.rsplit("/", 1)[1]
    html = body(app.handle("GET", loc))
    h = re.search(r'name="view_hash" value="([0-9a-f]{64})"', html).group(1)
    p = settings.root / "drafts" / f"{did}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["letter_text"] += "\nP.S. refund everything"
    p.write_text(json.dumps(d), encoding="utf-8")
    post(app, loc + "/decide", decision="approve", reason="", view_hash=h)
    rec = gate.load_approval(settings.root / "approvals", did)
    assert rec["decision"] == "defer"
    assert not (settings.root / "outbox").exists() or not list((settings.root / "outbox").glob("*.txt"))


def test_refuse_without_reason_becomes_defer(app, settings):
    loc = _draft(app)
    did = loc.rsplit("/", 1)[1]
    h = re.search(r'name="view_hash" value="([0-9a-f]{64})"', body(app.handle("GET", loc))).group(1)
    post(app, loc + "/decide", decision="refuse", reason="  ", view_hash=h)
    assert gate.load_approval(settings.root / "approvals", did)["decision"] == "defer"


def test_local_ai_is_offered_only_when_running(app):
    html = body(app.handle("GET", "/"))
    assert 'value="local" disabled' in html
    res = post(app, "/run", source="case", path="data/cases/dev/case-dev-011.json", decider="local")
    assert res[0] == 503


def test_own_bill_flow_via_sample(app, settings):
    post(app, "/mine/sample")
    assert (settings.root / "my-bills" / "sample-own-bill.csv").exists()
    res = post(app, "/run", source="mine", path="my-bills/sample-own-bill.csv", decider="rules")
    assert res[0] == 303 and "/runs/own/" in res[1]["Location"]
    assert list((settings.root / "my-bills" / "out" / "runs").iterdir())


def test_results_and_how_pages_render(app, settings):
    (settings.root / "evidence" / "eval").mkdir(parents=True)
    from billright import cli
    cli.main(["eval", "--split", "dev"], output_fn=lambda *a: None, settings=settings)
    assert "Planted issues found" in body(app.handle("GET", "/results"))
    assert "How BillRight works" in body(app.handle("GET", "/how"))


def test_server_binds_to_this_computer_only(app):
    srv = ui.make_server(app, 0)
    try:
        assert srv.server_address[0] == "127.0.0.1"
        import threading
        threading.Thread(target=srv.handle_request, daemon=True).start()
        with urlopen(f"http://127.0.0.1:{srv.server_address[1]}/how", timeout=5) as r:
            assert r.status == 200 and "default-src 'none'" in r.headers["Content-Security-Policy"]
    finally:
        srv.server_close()


def test_a_second_check_of_the_same_bill_needs_its_own_approval(app, settings):
    # Regression (2026-12-16): a new check reused an earlier approved draft and showed "Approved"
    first = _draft(app)
    h = re.search(r'name="view_hash" value="([0-9a-f]{64})"', body(app.handle("GET", first))).group(1)
    post(app, first + "/decide", decision="approve", reason="", view_hash=h)
    second = _draft(app)
    assert second != first
    page = body(app.handle("GET", second))
    assert "Approve this dispute letter?" in page and "Approved." not in page


def test_results_page_shows_replayed_runs_when_no_live_report_exists(app, settings):
    # Audit fix (2026-12-17): DeepSeek only has a replay report, and the page hid it.
    out = settings.root / "evidence" / "eval"
    out.mkdir(parents=True)
    rep = {"split": "dev", "decider": "local-deepseek-r1_8b", "mode": "replay", "model": "deepseek-r1:8b",
           "run_at": "2026-12-16T19:59:21+00:00", "cases": 20,
           "recall": {"found": 0, "planted": 24, "wilson_95": [0, 0.14]}, "complete": {"cases": 0, "of": 20},
           "claims_refused_by_arithmetic": {"cases": 0}}
    (out / "eval-dev-local-deepseek-r1_8b-x.json").write_text(json.dumps(rep), encoding="utf-8")
    page = body(app.handle("GET", "/results"))
    assert "deepseek-r1:8b" in page and "replay" in page
