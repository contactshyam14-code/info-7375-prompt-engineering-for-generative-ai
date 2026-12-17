#!/usr/bin/env python3
"""Render a synthetic case as two simple text PDFs (bill and EOB) to test the upload-and-scan flow.

Standard library only: writes a minimal PDF with Helvetica text. Every value is synthetic.
Usage:  python scripts/make_sample_pdfs.py [data/cases/dev/case-dev-001.json]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "samples"


def pdf(lines: list[str]) -> bytes:
    def esc(s: str) -> str:
        return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    ops = ["BT", "/F1 10 Tf", "13 TL", "50 790 Td"]
    for ln in lines:
        ops.append(f"({esc(ln)}) Tj T*")
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    for off in offsets:
        out += b"%010d 00000 n \n" % off
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    return bytes(out)


def bill_lines(c: dict) -> list[str]:
    b = c["bill"]
    out = ["SYNTHETIC SAMPLE - NOT A REAL BILL", "", b["provider"], "ITEMIZED STATEMENT",
           f"Patient: {c['patient']['name']}    Statement date: {b['statement_date']}", "",
           "Line  Date        Code      Description                         Units   Charge     You owe"]
    for l in b["lines"]:
        out.append(f"{l['line_id']:<5} {l['date']}  {l['code']}  {l['description'][:34]:<34}  {l['units']:>5}  "
                   f"${l['charge']:>9}  ${l['patient_amount_due']:>8}   ({l['place_of_service']})")
    out += ["", f"TOTAL AMOUNT DUE: ${b['stated_total_due']}"]
    return out


def eob_lines(c: dict) -> list[str]:
    e = c["eob"]
    out = ["SYNTHETIC SAMPLE - NOT A REAL EOB", "", e["insurer"], "EXPLANATION OF BENEFITS - THIS IS NOT A BILL",
           f"Member: {c['patient']['name']}    Claim: {e['claim_ref']}", "",
           "Line  Date        Code      Units  Billed      Allowed    Plan paid   You may owe  Network"]
    for l in e["lines"]:
        out.append(f"{l['line_id']:<5} {l['date']}  {l['code']}  {l['units']:>5}  ${l['billed']:>9}  ${l['allowed']:>8}  "
                   f"${l['plan_paid']:>8}   ${l['patient_responsibility']:>8}   {l['network']}")
    out += ["", f"TOTAL YOU MAY OWE: ${e['total_patient_responsibility']}"]
    return out


def main(argv: list[str]) -> int:
    src = Path(argv[1]) if len(argv) > 1 else ROOT / "data" / "cases" / "dev" / "case-dev-001.json"
    case = json.loads(src.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "sample-bill.pdf").write_bytes(pdf(bill_lines(case)))
    (OUT / "sample-eob.pdf").write_bytes(pdf(eob_lines(case)))
    print(f"wrote data/samples/sample-bill.pdf and sample-eob.pdf from {case['case_id']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
