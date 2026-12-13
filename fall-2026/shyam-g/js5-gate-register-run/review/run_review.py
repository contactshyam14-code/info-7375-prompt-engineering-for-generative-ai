"""Reviewer run: one fresh, tool-less `claude -p` reads the packet and the gate code, and lists findings.

  python review/run_review.py      # saves review/review-<time>.prompt.txt and .response.txt
"""
import datetime as dt
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from js5.claude_cli import ask_claude  # noqa: E402

FILES = ["packet/brief.md", "packet/data-boundary.md", "packet/action-surface-map.md", "packet/plan.md",
         "packet/gates.md", "packet/premortem.md", "packet/evidence.md", "packet/artifact.md",
         "packet/transfer-reflection.md", "APPROVAL.md", "REGISTER.md", "CONTROLLED-FAILURE.md", "CLAIMS.md",
         "js5/gate.py", "js5/livecheck.py", "js5/screen.py", "agent.py"]

ASK = """You are reviewing a student's capstone packet for a small job-search agent with a human approval gate.
Below are its documents and code. You have no tools; judge only what is in front of you.

List the 6 to 10 most important problems a careful reviewer would raise: places where a claim is not supported by
the evidence shown, where the gate or check could be bypassed or would give a wrong answer, where the register is
weak, or where the decision is under-supported. For each finding give: a number, a one-line title, the file(s),
why it matters, and what evidence would settle it. Do not praise. Do not invent files or results that are not shown.
"""


def main():
    t = dt.datetime.now().astimezone()
    parts = [ASK]
    for f in FILES:
        parts.append(f"\n===== FILE: {f} =====\n" + (ROOT / f).read_text(encoding="utf-8"))
    prompt = "\n".join(parts)
    stem = ROOT / "review" / f"review-{t.strftime('%Y-%m-%dT%H%M%S')}"
    stem.with_suffix(".prompt.txt").write_text(prompt, encoding="utf-8")
    ans = ask_claude(prompt, timeout=600)
    stem.with_suffix(".response.txt").write_text(f"# claude -p, tool-less, {t.isoformat(timespec='seconds')}\n\n{ans}\n",
                                                 encoding="utf-8")
    print(ans)
    print(f"\nsaved {stem.name}.prompt.txt / .response.txt")


if __name__ == "__main__":
    main()
