"""Upload, AI extraction checks, and gate G0 (added 2026-12-16)."""
import json
from decimal import Decimal

import pytest

from conftest import expected_set, issue_set, load
from billright import extract, ui
from billright.tools import OWN_BILL_COLUMNS


def test_pdf_text_is_read(settings):
    data = (settings.root / "data" / "samples" / "sample-bill.pdf").read_bytes()
    text = extract.document_text("sample-bill.pdf", data)
    assert "ITEMIZED STATEMENT" in text and "TOTAL AMOUNT DUE" in text


def test_a_pdf_without_text_is_refused_as_probably_scanned():
    import sys
    sys.path.insert(0, "scripts")
    from make_sample_pdfs import pdf
    with pytest.raises(extract.ScanError, match="scanned"):
        extract.document_text("scan.pdf", pdf([]))


def test_unsupported_file_types_are_refused():
    with pytest.raises(extract.ScanError):
        extract.document_text("photo.jpg", b"\xff\xd8")


def _row(**kw):
    r = {c: "" for c in OWN_BILL_COLUMNS}
    r.update(kw)
    return r


def test_an_amount_not_in_the_document_is_flagged():
    text = "Line B1 2026-03-19 SYN-0301 charge $60.00 you owe $15.46"
    rows = [_row(source="bill", line_ref="B1", date="2026-03-19", code="SYN-0301", units="1",
                 amount_charged="60.00", you_owe="99.99")]
    problems = extract.check_rows(rows, text)[0]
    assert any("99.99 does not appear" in p for p in problems)
    assert not any(extract.blocking(p) for p in problems)  # a warning the person must look at


def test_eob_arithmetic_and_missing_fields_are_checked():
    text = "100.00 60.00 30.00"
    rows = [_row(source="eob", line_ref="E1", date="2026-03-19", code="X", units="1", amount_charged="100.00",
                 allowed="60.00", plan_paid="30.00", you_owe="30.00", network="in-network"),
            _row(source="bill", date="19/03/2026", code="", amount_charged="abc", you_owe="")]
    p_eob, p_bill = extract.check_rows(rows, text)
    assert p_eob == []
    assert any("YYYY-MM-DD" in p for p in p_bill) and any("code is empty" in p for p in p_bill)
    assert any("not an amount" in p for p in p_bill) and any(extract.blocking(p) for p in p_bill)
    bad = [dict(rows[0], allowed="61.00")]
    assert any("allowed should equal" in p for p in extract.check_rows(bad, text + " 61.00")[0])


def test_ai_rows_are_parsed_and_unknown_keys_dropped():
    reply = {"message": {"content": json.dumps({"rows": [dict(_row(source="bill", code="A"), extra="x")]})},
             "prompt_eval_count": 100, "eval_count": 50}

    class C:
        def send(self, request):
            assert request["format"]["required"] == ["rows"] and "<untrusted_document>" in request["messages"][1]["content"]
            return reply
    rows, usage = extract.ai_rows("doc", C())
    assert rows[0]["code"] == "A" and "extra" not in rows[0] and usage["tokens"] == 150


@pytest.fixture
def app(settings):
    return ui.App(settings, ollama_host="http://127.0.0.1:9")


def _upload_csv(app, settings):
    data = (settings.root / "data" / "samples" / "sample-own-bill.csv").read_bytes()
    res = app.handle("POST", "/upload?csv_only=1", {"token": app.token}, {"bill": ("visit.csv", data)})
    assert res[0] == 303, res[2][:300]
    return res[1]["Location"]


def _form_from_scan(app, scan_id, **extra):
    scan = app.load_scan(scan_id)
    form = {"token": app.token, "n": str(len(scan["rows"])), "shown_hash": app.rows_hash(scan["rows"]), "decider": "rules"}
    for i, r in enumerate(scan["rows"]):
        for c in OWN_BILL_COLUMNS:
            form[f"r{i}_{c}"] = r.get(c, "")
    form.update(extra)
    return form


def test_template_csv_upload_needs_no_ai_and_audits_after_confirmation(app, settings):
    loc = _upload_csv(app, settings)
    scan_id = loc.rsplit("/", 1)[1]
    page = app.handle("GET", loc)[2].decode()
    assert "Check what was read" in page and "rows read by template" in page
    assert (settings.root / "my-bills" / "uploads").exists()
    res = app.handle("POST", f"/scans/{scan_id}/confirm", _form_from_scan(app, scan_id, confirmed="yes"))
    assert res[0] == 303 and "/runs/own/" in res[1]["Location"]
    run_id = res[1]["Location"].rsplit("/", 1)[1]
    trace = (settings.root / "my-bills" / "out" / "runs" / run_id / "trace.jsonl").read_text(encoding="utf-8")
    assert '"gate": "G0"' in trace
    g0 = json.loads((settings.root / "my-bills" / "out" / "approvals" / f"{scan_id}.json").read_text(encoding="utf-8"))
    assert g0["confirmed_hash"] == g0["shown_hash"] and g0["cells_changed_from_scan"] == 0
    end = [json.loads(l) for l in trace.splitlines() if '"kind": "exit"' in l][0]
    source = load(settings.cases_dir / "dev" / "case-dev-001.json")
    assert {(i["rule"], tuple(i["bill_lines"]), i["amount"]) for i in end["issues"]} == expected_set(source)


def test_confirmation_is_required(app, settings):
    scan_id = _upload_csv(app, settings).rsplit("/", 1)[1]
    res = app.handle("POST", f"/scans/{scan_id}/confirm", _form_from_scan(app, scan_id))
    assert res[0] == 400 and not list((settings.root / "my-bills").glob("scan-*.csv"))


def test_blocking_problems_must_be_fixed_before_the_audit(app, settings):
    scan_id = _upload_csv(app, settings).rsplit("/", 1)[1]
    res = app.handle("POST", f"/scans/{scan_id}/confirm", _form_from_scan(app, scan_id, confirmed="yes", r0_date="yesterday"))
    assert res[0] == 400 and b"Fix these first" in res[2]


def test_edits_by_the_person_are_counted_in_the_g0_record(app, settings):
    scan_id = _upload_csv(app, settings).rsplit("/", 1)[1]
    app.handle("POST", f"/scans/{scan_id}/confirm", _form_from_scan(app, scan_id, confirmed="yes", r0_description="Edited"))
    g0 = json.loads((settings.root / "my-bills" / "out" / "approvals" / f"{scan_id}.json").read_text(encoding="utf-8"))
    assert g0["cells_changed_from_scan"] == 1 and g0["confirmed_hash"] != g0["shown_hash"]


def test_pdf_upload_without_the_local_ai_is_refused(app, settings):
    data = (settings.root / "data" / "samples" / "sample-bill.pdf").read_bytes()
    res = app.handle("POST", "/upload", {"token": app.token}, {"bill": ("bill.pdf", data)})
    assert res[0] == 400 and b"local AI" in res[2]


def test_pdf_upload_with_a_stand_in_model_flags_an_invented_number(settings):
    # Stand-in for the local model: returns one correct row and one with an invented amount.
    rows = [_row(source="bill", line_ref="B1", date="2026-03-19", code="SYN-0301", units="1",
                 amount_charged="60.00", you_owe="15.46", place_of_service="emergency department"),
            _row(source="bill_total", you_owe="123456.78")]

    def transport(request):
        return {"message": {"content": json.dumps({"rows": rows})}, "prompt_eval_count": 1, "eval_count": 1}
    app = ui.App(settings, local_transport=transport)
    data = (settings.root / "data" / "samples" / "sample-bill.pdf").read_bytes()
    loc = app.handle("POST", "/upload", {"token": app.token}, {"bill": ("bill.pdf", data)})[1]["Location"]
    page = app.handle("GET", loc)[2].decode()
    assert "123456.78 does not appear in your document" in page


def test_multipart_parsing():
    body = (b"--XX\r\nContent-Disposition: form-data; name=\"token\"\r\n\r\nabc\r\n"
            b"--XX\r\nContent-Disposition: form-data; name=\"bill\"; filename=\"b.csv\"\r\nContent-Type: text/csv\r\n\r\n"
            b"a,b\r\n1,2\r\n--XX--\r\n")
    form, files = ui.parse_multipart("multipart/form-data; boundary=XX", body)
    assert form == {"token": "abc"} and files["bill"][0] == "b.csv" and files["bill"][1].startswith(b"a,b")
