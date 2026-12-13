"""The screen (APPROVAL.md section 5) and proposal bookkeeping. All inputs SYNTHETIC."""
from js5 import proposal as prop, screen
from tests.helpers import CONSTRAINTS, GATE_CFG, T0, WATCHERS, job, write_board

BENEFITS = "Our perks: Regular sponsored professional development opportunities."


def test_js4_false_friend_is_not_about_visas():
    assert screen.work_authorization(BENEFITS)[0] == "not_stated"


def test_authorization_readings():
    assert screen.work_authorization("We are unable to sponsor visas for this role.")[0] == "no_sponsorship"
    assert screen.work_authorization("Candidates must be authorized to work in the US without sponsorship.")[0] == "no_sponsorship"
    assert screen.work_authorization("We will sponsor visas for the right candidate.")[0] == "sponsors"
    assert screen.work_authorization("Visa sponsorship may be considered for exceptional candidates.")[0] == "unclear"


def test_screen_rules():
    s = lambda title, text: screen.screen(title, text, CONSTRAINTS)
    assert s("Supply Chain Analyst", "We do not sponsor visas.")["rule"] == "authorization"
    assert s("Supply Chain Analyst", "Visa sponsorship may be considered.")["outcome"] == "escalate"
    assert s("Mechanical Project Manager", "Bachelor's degree in Business.")["rule"] == "discipline_title"
    assert s("Supply Chain Engineer", "Bachelor's degree in Chemical Engineering, Chemistry, or a closely related field")["rule"] == "degree_field"
    assert s("Sourcing Lead", "Bachelor's degree in Engineering, Supply Chain Management, Business, or a related field")["outcome"] == "pass"
    assert s("Program Manager", "B.S. degree or higher in an engineering or science related field")["rule"] == "degree_field"
    assert s("Planner", "work with a high degree of autonomy")["outcome"] == "pass"


def test_counts_add_up_and_empty_board_is_flagged(tmp_path):
    jobs = [job(1), job(2, loc="Austin, TX"), job(3, title="Mechanical Project Manager"),
            job(4, content="Visa sponsorship may be considered. SQL Excel forecasting inventory"), job(5, title="Director of Supply Chain")]
    raw = write_board(tmp_path, jobs)
    p, evals = prop.build(raw, WATCHERS, "SEEDED-test", GATE_CFG, tmp_path / "constraints.json", now=T0)
    c = p["counts"]
    assert c["evaluated"] == 5
    assert c["skipped"] + c["escalated"] + c["candidates"] == c["evaluated"]
    assert [i["key"] for i in p["items"]] == ["greenhouse:testboard:1"]
    assert c["by_rule"] == {"authorization_unclear": 1, "discipline_title": 1, "reject:location": 1,
                            "reject:seniority_title": 1}
    raw2 = write_board(tmp_path / "e", [job(1)])
    (raw2 / "greenhouse-testboard.json").write_bytes(b'{"jobs": []}')
    import hashlib, json
    m = json.loads((raw2 / "greenhouse-testboard.meta.json").read_text())
    m["sha256"] = hashlib.sha256(b'{"jobs": []}').hexdigest()
    (raw2 / "greenhouse-testboard.meta.json").write_text(json.dumps(m))
    p2, _ = prop.build(raw2, WATCHERS, "SEEDED-test", GATE_CFG, tmp_path / "e" / "constraints.json", now=T0)
    assert p2["scope"]["boards"][0]["warning"] and p2["items"] == []


def test_raw_file_must_match_its_meta(tmp_path):
    raw = write_board(tmp_path, [job(1)])
    (raw / "greenhouse-testboard.json").write_bytes(b'{"jobs": []} ')
    try:
        prop.build(raw, WATCHERS, "SEEDED-test", GATE_CFG, tmp_path / "constraints.json", now=T0)
    except ValueError as e:
        assert "does not match" in str(e)
    else:
        raise AssertionError("a raw file that changed after fetch must not be proposed from")


def test_degree_window_stops_at_sentence_end():
    # eval R-KW-3 (real, formlabs 8359876): v1.0.0 read "Warehouse Management" from the NEXT sentence as an accepted field
    text = ("Bachelor's degree in Computer Science, Software Engineering, or a related engineering field. "
            "NetSuite Admin Certification and experience across Warehouse Management, Inventory.")
    assert screen.degree_reading(text, ["management", "business"])[0] == "mismatch"
    assert screen.degree_reading("B.S. degree in Business required.", ["business"])[0] == "accepted"


def test_favorable_sentence_with_distant_not_is_not_a_refusal():
    # review finding 6 (2026-12-13): v1.0.1 read this as no_sponsorship and would skip it
    assert screen.work_authorization("Candidates not currently authorized to work will be considered for sponsorship.")[0] == "unclear"
    assert screen.work_authorization("We will not be able to sponsor visas.")[0] == "no_sponsorship"
