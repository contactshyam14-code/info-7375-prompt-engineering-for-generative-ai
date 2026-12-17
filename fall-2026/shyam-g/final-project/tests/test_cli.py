"""End-to-end through the command line, with scripted gate answers."""
import json

from conftest import Answers, dev_case_paths, load
from billright import cli


def _case_with_issues(root):
    for p in dev_case_paths(root):
        if load(p)["expected"]["issues"]:
            return p
    raise AssertionError


def test_case_with_approval_writes_one_letter_to_outbox(settings):
    p = _case_with_issues(settings.root)
    code = cli.main(["case", str(p), "--decider", "rules"], input_fn=Answers("a"),
                    output_fn=lambda *a: None, settings=settings)
    assert code == 0
    assert len(list((settings.root / "outbox").glob("*.txt"))) == 1


def test_case_with_refusal_writes_nothing_to_outbox(settings):
    p = _case_with_issues(settings.root)
    cli.main(["case", str(p), "--decider", "rules"], input_fn=Answers("r", "not now"),
             output_fn=lambda *a: None, settings=settings)
    assert not list((settings.root / "outbox").glob("*.txt")) if (settings.root / "outbox").exists() else True


def test_eval_dev_with_rules_writes_evidence(settings):
    code = cli.main(["eval", "--split", "dev", "--decider", "rules"], input_fn=Answers(),
                    output_fn=lambda *a: None, settings=settings)
    assert code == 0
    files = list((settings.root / "evidence" / "eval").glob("eval-dev-rules-*.json"))
    assert len(files) == 1
    report = json.loads(files[0].read_text(encoding="utf-8"))
    assert report["split"] == "dev" and report["cases"] == 20
    assert "recall" in report and "wilson_95" in report["recall"]


def test_eval_heldout_refuses_if_the_seal_is_missing(settings):
    (settings.cases_dir / "heldout").mkdir()
    (settings.cases_dir / "heldout" / "case-heldout-001.json").write_text("{}", encoding="utf-8")
    code = cli.main(["eval", "--split", "heldout", "--decider", "rules"], input_fn=Answers(),
                    output_fn=lambda *a: None, settings=settings)
    assert code != 0


def test_view_writes_a_self_contained_html_trace(settings):
    p = _case_with_issues(settings.root)
    cli.main(["case", str(p), "--decider", "rules"], input_fn=Answers("d", "later"),
             output_fn=lambda *a: None, settings=settings)
    run_dir = sorted((settings.root / "runs").iterdir())[-1]
    assert cli.main(["view", str(run_dir)], input_fn=Answers(), output_fn=lambda *a: None, settings=settings) == 0
    html = (run_dir / "trace.html").read_text(encoding="utf-8")
    assert "<html" in html and "#0F766E" in html
    assert 'src="http' not in html and "<link" not in html  # no external assets


def test_console_output_survives_a_cp1252_windows_console(root):
    # Regression test added AFTER implementation (2026-12-15): `billright eval` crashed with
    # UnicodeEncodeError on a cp1252 console when printing the target line.
    import os
    import subprocess
    import sys
    from conftest import ROOT
    env = dict(os.environ, PYTHONIOENCODING="cp1252", BILLRIGHT_ROOT=str(root), PYTHONPATH=str(ROOT))
    r = subprocess.run([sys.executable, "-m", "billright", "eval", "--split", "dev", "--decider", "rules"],
                       cwd=root, env=env, capture_output=True)
    assert r.returncode == 0, r.stderr.decode(errors="replace")


def test_dotenv_is_read_only_for_live_runs_and_never_overrides(tmp_path, monkeypatch):
    # Added after implementation (2026-12-16): --live reads ANTHROPIC_API_KEY from .env.
    monkeypatch.delenv("BILLRIGHT_TEST_KEY", raising=False)
    monkeypatch.setenv("BILLRIGHT_TEST_KEEP", "from-env")
    env = tmp_path / ".env"
    env.write_text('# comment\nBILLRIGHT_TEST_KEY="abc"\nBILLRIGHT_TEST_KEEP=from-file\n', encoding="utf-8")
    import os
    assert cli.load_dotenv(env)
    assert os.environ["BILLRIGHT_TEST_KEY"] == "abc"
    assert os.environ["BILLRIGHT_TEST_KEEP"] == "from-env"
    monkeypatch.delenv("BILLRIGHT_TEST_KEY")
