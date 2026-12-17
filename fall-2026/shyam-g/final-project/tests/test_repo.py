"""Repository hygiene: secrets and personal data stay out of git (packet/02-data-boundary.md)."""
import shutil
import subprocess
import sys

import pytest

from conftest import ROOT, Answers
from billright import cli


def test_gitignore_covers_secrets_outputs_and_personal_data():
    lines = {l.strip() for l in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()}
    for entry in (".env", "my-bills/", "runs/", "drafts/", "outbox/", "approvals/"):
        assert entry in lines, entry


@pytest.mark.skipif(shutil.which("git") is None, reason="git not installed")
def test_no_file_under_my_bills_is_tracked():
    out = subprocess.run(["git", "ls-files", "--", "my-bills"], cwd=ROOT, capture_output=True, text=True)
    assert out.stdout.strip() == ""


def test_clean_never_touches_my_bills(settings):
    (settings.root / "my-bills").mkdir()
    keep = settings.root / "my-bills" / "visit.csv"
    keep.write_text("x", encoding="utf-8")
    (settings.root / "runs" / "r1").mkdir(parents=True)
    assert cli.main(["clean"], input_fn=Answers(), output_fn=lambda *a: None, settings=settings) == 0
    assert keep.exists() and not (settings.root / "runs").exists()


def test_forget_asks_first_and_keeps_the_template(settings):
    out = settings.root / "my-bills" / "out" / "runs"
    out.mkdir(parents=True)
    tmpl = settings.root / "my-bills" / "visit.csv"
    tmpl.write_text("x", encoding="utf-8")
    cli.main(["forget"], input_fn=Answers("n"), output_fn=lambda *a: None, settings=settings)
    assert out.exists()
    cli.main(["forget"], input_fn=Answers("y"), output_fn=lambda *a: None, settings=settings)
    assert not (settings.root / "my-bills" / "out").exists() and tmpl.exists()


def test_heldout_seal_still_verifies():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "seal_heldout.py"), "--verify"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
