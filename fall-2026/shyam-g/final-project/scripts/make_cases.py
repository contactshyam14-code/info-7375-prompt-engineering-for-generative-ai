#!/usr/bin/env python3
"""Generate synthetic bill + EOB cases with planted discrepancies.

Every value comes from this script and data/codes.csv. No third-party data is
used (see packet/02-data-boundary.md, "Licensing decision"). Standard library only.

Usage:
    python scripts/make_cases.py --split dev --count 20 --seed dev-2026
    python scripts/make_cases.py --split heldout --count 10 --seed heldout-2026
    python scripts/make_cases.py --own-bill-sample data/cases/dev/case-dev-001.json

Each case file holds:
    bill, eob           -> what the agent may see
    expected            -> ground truth for evaluation. The agent must never see it.
    generation_notes    -> distractors and other notes. The agent must never see them.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import random
import sys
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

GENERATOR_VERSION = 1
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
CENT = Decimal("0.01")

# Fictional people and organizations. The "(fictional)" suffix appears in every output.
PERSONAS = ["Dana Rivera", "Sam Okafor", "Priya Natarajan", "Lee Morgan",
            "Alex Chen", "Jordan Diaz", "Riley Brooks", "Maya Haddad"]
PROVIDERS = {
    "emergency": "Example Community Hospital",
    "office": "Example Family Clinic",
    "outpatient": "Example Imaging & Lab Center",
}
INSURERS = ["Sample Health Plan", "Example Mutual Insurance"]
PLACE = {"emergency": "emergency department", "office": "office", "outpatient": "outpatient"}

ISSUE_WEIGHTS = {  # how often each planted issue type is chosen
    "duplicate_charge": 3, "not_on_eob": 2, "units_mismatch": 2,
    "balance_billing": 3, "possible_surprise_bill": 2, "total_mismatch": 1,
}
ISSUE_COUNT_WEIGHTS = {0: 25, 1: 35, 2: 25, 3: 15}  # cases with 0 issues measure false flags


def money(x) -> Decimal:
    return Decimal(x).quantize(CENT, rounding=ROUND_HALF_UP)


def fmt(d: Decimal) -> str:
    return f"{money(d):.2f}"


def fictional(name: str) -> str:
    return f"{name} (fictional)"


def load_codes() -> list[dict]:
    with open(DATA / "codes.csv", encoding="utf-8", newline="") as f:
        rows = [ln for ln in f if not ln.startswith("#")]
    return list(csv.DictReader(rows))


def weighted(rng: random.Random, weights: dict):
    keys = list(weights)
    return rng.choices(keys, weights=[weights[k] for k in keys], k=1)[0]


# ---------------------------------------------------------------- generation

def _make_service(rng, code_row, when, setting, network, coinsurance):
    units = rng.choices([1, 2, 3], weights=[75, 18, 7])[0]
    unit_price = Decimal(rng.randint(int(code_row["unit_price_min"]), int(code_row["unit_price_max"])))
    charge = unit_price * units
    allowed = money(charge * Decimal(str(round(rng.uniform(0.35, 0.75), 3))))
    patient_resp = money(allowed * coinsurance)
    if network == "out":
        patient_resp = money(allowed * Decimal("0.40"))
    return {
        "code": code_row["code"], "description": code_row["description"],
        "date": when, "units": units, "unit_price": unit_price,
        "charge": charge, "allowed": allowed,
        "patient_resp": patient_resp, "plan_paid": allowed - patient_resp,
        "patient_due": patient_resp, "network": network, "setting": setting,
    }


def make_case(case_id: str, split: str, seed: str, codes: list[dict], forced: list[str] | None = None) -> dict:
    """forced: plant exactly these issue types (used by --min-per-rule). None = random."""
    rng = random.Random(f"{seed}:{case_id}")
    setting = rng.choice(["emergency", "emergency", "office", "outpatient"])
    if forced and "possible_surprise_bill" in forced:
        setting = "emergency"
    pool = [c for c in codes if c["setting"] in (setting, "any")]
    visit = date(2026, 1, 5) + timedelta(days=rng.randint(0, 300))
    coinsurance = Decimal(rng.choice(["0.10", "0.20", "0.30"]))

    # Clean services: each has one bill line and one matching EOB line.
    services = []
    for code_row in rng.sample(pool, k=min(len(pool), rng.randint(3, 7))):
        network = "out" if setting == "emergency" and rng.random() < 0.3 else "in"
        services.append(_make_service(rng, code_row, visit, setting, network, coinsurance))
    if forced:
        # Make sure each forced type has a line it can be planted on.
        need_out = "possible_surprise_bill" in forced
        need_in = sum(k in ("units_mismatch", "balance_billing") for k in forced)
        if need_out and not any(s["network"] == "out" for s in services):
            s = services[0]
            services[0] = _make_service(rng, next(c for c in codes if c["code"] == s["code"]),
                                        visit, setting, "out", coinsurance)
        while sum(s["network"] == "in" for s in services) < need_in + 1:
            code_row = rng.choice([c for c in pool if c["code"] not in {s["code"] for s in services}])
            services.append(_make_service(rng, code_row, visit, setting, "in", coinsurance))

    notes = {"distractors": []}
    # Distractor: the same code on a different date is legitimate and must NOT be flagged.
    if rng.random() < 0.35:
        base = rng.choice(services)
        later = visit + timedelta(days=rng.randint(1, 10))
        code_row = next(c for c in codes if c["code"] == base["code"])
        rep = _make_service(rng, code_row, later, setting, base["network"], coinsurance)
        services.append(rep)
        notes["distractors"].append(f"{base['code']} repeated on {later.isoformat()} (legitimate)")

    for i, s in enumerate(services):
        s["key"] = f"s{i}"

    bill_extra = []  # bill lines with no EOB line of their own
    issues = []
    used = set()

    def pick(pred):
        cands = [s for s in services if s["key"] not in used and pred(s)]
        if not cands:
            return None
        s = rng.choice(cands)
        used.add(s["key"])
        return s

    if forced is not None:
        # Plant the most constrained types first, so a duplicate can't take the only line they fit.
        order = ["possible_surprise_bill", "units_mismatch", "balance_billing",
                 "duplicate_charge", "not_on_eob", "total_mismatch"]
        kinds = sorted(forced, key=order.index)
    else:
        kinds = [weighted(rng, ISSUE_WEIGHTS) for _ in range(weighted(rng, ISSUE_COUNT_WEIGHTS))]
    planted_total = False
    for kind in kinds:
        if kind == "total_mismatch" and planted_total:
            kind = "balance_billing"
        if kind == "possible_surprise_bill" and not any(
                s["network"] == "out" and s["setting"] == "emergency" and s["key"] not in used for s in services):
            kind = "balance_billing"

        if kind == "duplicate_charge":
            t = pick(lambda s: True)
            if not t:
                continue
            dup = {**t, "key": f"dup-{t['key']}", "dup_of": t["key"]}
            bill_extra.append(dup)
            issues.append({"rule": kind, "bill": [dup["key"]], "eob": [t["key"]], "amount": dup["patient_due"]})
        elif kind == "not_on_eob":
            on_bill = {s["code"] for s in services}
            choices = [c for c in pool if c["code"] not in on_bill]
            if not choices:
                continue
            code_row = rng.choice(choices)
            extra = _make_service(rng, code_row, visit, setting, "in", coinsurance)
            extra["units"] = 1
            extra["charge"] = extra["unit_price"]
            extra["patient_due"] = extra["charge"]  # insurer never processed it
            extra["key"] = f"extra{len(bill_extra)}"
            bill_extra.append(extra)
            issues.append({"rule": kind, "bill": [extra["key"]], "eob": [], "amount": extra["patient_due"]})
        elif kind == "units_mismatch":
            t = pick(lambda s: s["network"] == "in")
            if not t:
                continue
            t["bill_units"] = t["units"] + 1
            t["bill_charge"] = t["charge"] + t["unit_price"]
            t["patient_due"] = t["patient_resp"] + t["unit_price"]
            issues.append({"rule": kind, "bill": [t["key"]], "eob": [t["key"]], "amount": t["unit_price"]})
        elif kind in ("balance_billing", "possible_surprise_bill"):
            if kind == "possible_surprise_bill":
                t = pick(lambda s: s["network"] == "out" and s["setting"] == "emergency")
            else:
                t = pick(lambda s: s["network"] == "in")
            if not t:
                continue
            gap = t["charge"] - t["allowed"]
            t["patient_due"] = t["patient_resp"] + gap
            issues.append({"rule": kind, "bill": [t["key"]], "eob": [t["key"]], "amount": gap})
        elif kind == "total_mismatch":
            planted_total = True
            issues.append({"rule": kind, "bill": [], "eob": [], "amount": Decimal(rng.randint(15, 250))})

    # ---- lay out the bill (services in order, each duplicate right after its original)
    bill_rows = []
    for s in services:
        bill_rows.append(s)
        bill_rows.extend(d for d in bill_extra if d.get("dup_of") == s["key"])
    bill_rows.extend(d for d in bill_extra if "dup_of" not in d)
    bill_id = {r["key"]: f"B{i + 1}" for i, r in enumerate(bill_rows)}

    # ---- lay out the EOB in a different order, as real EOBs often are
    eob_rows = services[:]
    rng.shuffle(eob_rows)
    eob_id = {r["key"]: f"E{i + 1}" for i, r in enumerate(eob_rows)}

    line_sum = sum((r["patient_due"] for r in bill_rows), Decimal(0))
    total_issue = next((x for x in issues if x["rule"] == "total_mismatch"), None)
    stated_total = line_sum + (total_issue["amount"] if total_issue else Decimal(0))

    flagged = {k for x in issues for k in x["bill"]}
    case = {
        "synthetic": True,
        "case_id": case_id,
        "split": split,
        "generator": {"script": "scripts/make_cases.py", "version": GENERATOR_VERSION, "seed": seed},
        "patient": {"name": fictional(rng.choice(PERSONAS))},
        "bill": {
            "provider": fictional(PROVIDERS[setting]),
            "statement_date": (visit + timedelta(days=rng.randint(20, 45))).isoformat(),
            "lines": [{
                "line_id": bill_id[r["key"]],
                "date": r["date"].isoformat(),
                "code": r["code"],
                "description": r["description"],
                "units": r.get("bill_units", r["units"]),
                "charge": fmt(r.get("bill_charge", r["charge"])),
                "patient_amount_due": fmt(r["patient_due"]),
                "place_of_service": PLACE[r["setting"]],
                "note": "",
            } for r in bill_rows],
            "stated_total_due": fmt(stated_total),
        },
        "eob": {
            "insurer": fictional(rng.choice(INSURERS)),
            "claim_ref": f"SYN-CLM-{rng.randint(10000, 99999)}",
            "lines": [{
                "line_id": eob_id[r["key"]],
                "date": r["date"].isoformat(),
                "code": r["code"],
                "units": r["units"],
                "billed": fmt(r["charge"]),
                "allowed": fmt(r["allowed"]),
                "plan_paid": fmt(r["plan_paid"]),
                "patient_responsibility": fmt(r["patient_resp"]),
                "network": "in-network" if r["network"] == "in" else "out-of-network",
            } for r in eob_rows],
            "total_patient_responsibility": fmt(sum((r["patient_resp"] for r in eob_rows), Decimal(0))),
        },
        "expected": {
            "issues": [{
                "rule": x["rule"],
                "bill_lines": [bill_id[k] for k in x["bill"]],
                "eob_lines": [eob_id[k] for k in x["eob"]],
                "amount": fmt(x["amount"]),
            } for x in issues],
            "total_overcharge": fmt(sum((x["amount"] for x in issues), Decimal(0))),
            "clean_bill_lines": [bill_id[r["key"]] for r in bill_rows if r["key"] not in flagged],
        },
        "generation_notes": notes,
    }
    validate_case(case)
    if forced is not None:
        got = sorted(x["rule"] for x in case["expected"]["issues"])
        assert got == sorted(forced), f"{case_id}: wanted {sorted(forced)}, planted {got}"
    return case


def coverage_plan(rng: random.Random, count: int, min_per_rule: int, clean_share: float = 0.3) -> list:
    """Decide in advance which issue types each case gets, so every rule appears at
    least min_per_rule times. About clean_share of cases get no issues (they measure
    false flags). The plan depends only on the seed, never on how the agent does."""
    rules = list(ISSUE_WEIGHTS)
    n_clean = round(count * clean_share)
    n_flag = count - n_clean
    if n_flag * 3 < len(rules) * min_per_rule:
        raise SystemExit(f"cannot fit {min_per_rule} of each rule into {n_flag} cases (max 3 issues per case)")
    for _ in range(1000):
        bag = rules * min_per_rule
        rng.shuffle(bag)
        slots = [[] for _ in range(n_flag)]
        for i, r in enumerate(bag):
            slots[i % n_flag].append(r)
        if all(len(s) == len(set(s)) and len(s) <= 3 for s in slots):
            plan = slots + [[] for _ in range(n_clean)]
            rng.shuffle(plan)
            return plan
    raise SystemExit("could not build a coverage plan")


# ---------------------------------------------------------------- self-check

def validate_case(case: dict) -> None:
    """Consistency checks on one generated case. Raises AssertionError on failure.

    This guards the generator only. It is NOT the agent's reconciler, and passing
    it does not show that the agent is correct.
    """
    D = Decimal
    bill = {l["line_id"]: l for l in case["bill"]["lines"]}
    eob = {l["line_id"]: l for l in case["eob"]["lines"]}
    exp = case["expected"]
    assert case["synthetic"] is True

    for e in eob.values():
        assert D(e["allowed"]) == D(e["plan_paid"]) + D(e["patient_responsibility"]), e
        assert D(e["billed"]) >= D(e["allowed"]), e

    flagged = [b for x in exp["issues"] for b in x["bill_lines"]]
    assert len(flagged) == len(set(flagged)), "a bill line is in two issues"
    assert set(flagged).isdisjoint(exp["clean_bill_lines"])
    assert set(flagged) | set(exp["clean_bill_lines"]) == set(bill), "every bill line must be classified"

    # Each clean bill line matches exactly one EOB line, and no EOB line is used twice.
    used = set()
    for bid in exp["clean_bill_lines"]:
        b = bill[bid]
        m = [e for e in eob.values() if e["line_id"] not in used and e["date"] == b["date"]
             and e["code"] == b["code"] and e["units"] == b["units"] and e["billed"] == b["charge"]
             and e["patient_responsibility"] == b["patient_amount_due"]]
        assert len(m) >= 1, f"clean line {bid} has no exact EOB match"
        used.add(m[0]["line_id"])

    for x in exp["issues"]:
        amt = D(x["amount"])
        assert amt > 0, x
        if x["rule"] == "total_mismatch":
            s = sum(D(l["patient_amount_due"]) for l in bill.values())
            assert D(case["bill"]["stated_total_due"]) - s == amt
            continue
        b = bill[x["bill_lines"][0]]
        if x["rule"] == "not_on_eob":
            assert not any(e["date"] == b["date"] and e["code"] == b["code"] for e in eob.values())
            assert D(b["patient_amount_due"]) == amt
        elif x["rule"] == "duplicate_charge":
            twins = [o for o in bill.values() if o is not b and all(
                o[k] == b[k] for k in ("date", "code", "units", "charge"))]
            assert twins, "duplicate has no twin"
            assert D(b["patient_amount_due"]) == amt
        else:
            e = eob[x["eob_lines"][0]]
            assert D(b["patient_amount_due"]) - D(e["patient_responsibility"]) == amt
            if x["rule"] == "units_mismatch":
                assert b["units"] > e["units"]
            if x["rule"] == "possible_surprise_bill":
                assert e["network"] == "out-of-network" and b["place_of_service"] == "emergency department"

    assert D(exp["total_overcharge"]) == sum(D(x["amount"]) for x in exp["issues"])


# ---------------------------------------------------------------- own-bill CSV

OWN_BILL_COLUMNS = ["source", "line_ref", "date", "code", "description", "units",
                    "amount_charged", "allowed", "plan_paid", "you_owe",
                    "network", "place_of_service", "note"]


def case_to_own_bill_csv(case: dict) -> str:
    """Render a case in the own-bill template format (what a patient would type in)."""
    desc = {c["code"]: c["description"] for c in load_codes()}
    buf = io.StringIO()
    buf.write("# SYNTHETIC\n")
    w = csv.DictWriter(buf, fieldnames=OWN_BILL_COLUMNS, lineterminator="\n")
    w.writeheader()
    for l in case["bill"]["lines"]:
        w.writerow({"source": "bill", "line_ref": l["line_id"], "date": l["date"], "code": l["code"],
                    "description": l["description"], "units": l["units"], "amount_charged": l["charge"],
                    "you_owe": l["patient_amount_due"], "place_of_service": l["place_of_service"],
                    "note": l["note"]})
    w.writerow({"source": "bill_total", "you_owe": case["bill"]["stated_total_due"]})
    for l in case["eob"]["lines"]:
        w.writerow({"source": "eob", "line_ref": l["line_id"], "date": l["date"], "code": l["code"],
                    "description": desc.get(l["code"], ""), "units": l["units"],
                    "amount_charged": l["billed"], "allowed": l["allowed"], "plan_paid": l["plan_paid"],
                    "you_owe": l["patient_responsibility"], "network": l["network"]})
    return buf.getvalue()


# ---------------------------------------------------------------- CLI

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--split", choices=["dev", "heldout"])
    ap.add_argument("--count", type=int)
    ap.add_argument("--seed")
    ap.add_argument("--force", action="store_true", help="overwrite an existing held-out set (breaks the seal)")
    ap.add_argument("--min-per-rule", type=int, default=0,
                    help="guarantee every discrepancy rule appears at least this many times in the split")
    ap.add_argument("--own-bill-sample", metavar="CASE_JSON",
                    help="write data/samples/sample-own-bill.csv from this case and exit")
    a = ap.parse_args(argv)

    if a.own_bill_sample:
        case = json.loads(Path(a.own_bill_sample).read_text(encoding="utf-8"))
        out = DATA / "samples" / "sample-own-bill.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(case_to_own_bill_csv(case), encoding="utf-8", newline="\n")
        print(f"wrote {out.relative_to(ROOT)} from {case['case_id']}")
        return 0

    if not (a.split and a.count and a.seed):
        ap.error("--split, --count and --seed are required")

    out_dir = DATA / "cases" / a.split
    if a.split == "heldout" and any(out_dir.glob("*.json")) and not a.force:
        print("refusing: data/cases/heldout/ already has cases. Regenerating breaks the seal. "
              "Use --force only if you have not run anything against it yet.", file=sys.stderr)
        return 2
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*.json"):
        old.unlink()

    codes = load_codes()
    plan = (coverage_plan(random.Random(f"{a.seed}:plan"), a.count, a.min_per_rule)
            if a.min_per_rule else [None] * a.count)
    counts: dict[str, int] = {}
    clean = 0
    for i in range(1, a.count + 1):
        cid = f"case-{a.split}-{i:03d}"
        case = make_case(cid, a.split, a.seed, codes, forced=plan[i - 1])
        case["generator"]["min_per_rule"] = a.min_per_rule
        (out_dir / f"{cid}.json").write_text(json.dumps(case, indent=2) + "\n", encoding="utf-8", newline="\n")
        if not case["expected"]["issues"]:
            clean += 1
        for x in case["expected"]["issues"]:
            counts[x["rule"]] = counts.get(x["rule"], 0) + 1
    print(f"wrote {a.count} cases to {out_dir.relative_to(ROOT)} (seed={a.seed!r})")
    print(f"  cases with no issues: {clean}")
    for rule, n in sorted(counts.items()):
        print(f"  {rule}: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
