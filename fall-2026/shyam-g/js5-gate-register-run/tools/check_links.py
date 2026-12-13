"""Packet link check: python tools/check_links.py

1. Every markdown link [x](target) in packet/*.md and the top-level docs resolves to an existing file.
2. Every row of a packet doc's "Links" table (| link | claim | phrase in target |) is checked: the target file
   must CONTAIN the phrase. A link is a claim, and this checks only that the phrase is there. Whether the target
   supports the claim is still a person's reading.
"""
from __future__ import annotations

import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = sorted((ROOT / "packet").glob("*.md")) + [ROOT / n for n in
        ("README.md", "APPROVAL.md", "REGISTER.md", "CONTROLLED-FAILURE.md", "CLAIMS.md", "SIGNOFF.md", "SOURCES.md",
         "FRICTIONAL.md") if (ROOT / n).exists()]
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*(.+?)\s*\|\s*$")


def main() -> int:
    problems, n_links, n_rows = [], 0, 0
    for doc in DOCS:
        text = doc.read_text(encoding="utf-8")
        for m in LINK.finditer(text):
            t = m.group(1).split("#")[0]
            if not t or t.startswith(("http://", "https://", "mailto:")):
                continue
            n_links += 1
            if not (doc.parent / t).resolve().exists():
                problems.append(f"{doc.relative_to(ROOT)}: link target missing: {t}")
        if doc.parent.name != "packet" or "## Links" not in text:
            continue
        for line in text.split("## Links", 1)[1].splitlines():
            r = ROW.match(line)
            if not r or r.group(1) in ("link",) or set(r.group(1)) <= set("-: "):
                continue
            n_rows += 1
            target, phrase = (doc.parent / r.group(1)).resolve(), r.group(3)
            if not target.exists():
                problems.append(f"{doc.relative_to(ROOT)}: Links row target missing: {r.group(1)}")
            elif phrase.lower() not in target.read_text(encoding="utf-8", errors="replace").lower():
                problems.append(f"{doc.relative_to(ROOT)}: '{phrase}' not found in {r.group(1)} (claim: {r.group(2)})")
    print(f"{len(DOCS)} docs, {n_links} links, {n_rows} link-claims checked; {len(problems)} problems")
    for p in problems:
        print("  " + p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
