#!/usr/bin/env python3
"""Seal or verify the held-out set.

    python scripts/seal_heldout.py            # print the hash
    python scripts/seal_heldout.py --write    # write data/cases/heldout.SEAL.json
    python scripts/seal_heldout.py --verify   # exit 1 if the cases changed since sealing

The hash covers each file's name and its canonical JSON (sorted keys, no extra
whitespace), so a line-ending change from git on Windows does not break it,
but any change to a value does.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HELDOUT = ROOT / "data" / "cases" / "heldout"
SEAL = ROOT / "data" / "cases" / "heldout.SEAL.json"


def heldout_hash() -> tuple[str, int]:
    files = sorted(HELDOUT.glob("*.json"))
    if not files:
        raise SystemExit("no held-out cases found in data/cases/heldout/")
    h = hashlib.sha256()
    for f in files:
        canonical = json.dumps(json.loads(f.read_text(encoding="utf-8")), sort_keys=True, separators=(",", ":"))
        h.update(f.name.encode() + b"\0" + canonical.encode() + b"\0")
    return h.hexdigest(), len(files)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true")
    g.add_argument("--verify", action="store_true")
    a = ap.parse_args(argv)

    digest, n = heldout_hash()
    if a.verify:
        if not SEAL.exists():
            print("no seal file: run with --write first", file=sys.stderr)
            return 1
        seal = json.loads(SEAL.read_text(encoding="utf-8"))
        ok = seal["sha256"] == digest and seal["files"] == n
        print(f"{'OK' if ok else 'MISMATCH'}: sealed {seal['sha256']} ({seal['files']} files), now {digest} ({n} files)")
        return 0 if ok else 1
    if a.write:
        if SEAL.exists():
            print("refusing: a seal already exists. Delete it by hand only if you have not run anything "
                  "against the held-out set, and say so in FRICTIONAL.md.", file=sys.stderr)
            return 2
        SEAL.write_text(json.dumps({
            "sha256": digest, "files": n,
            "sealed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "note": "Record this hash and the commit that adds this file in packet/04-plan.md.",
        }, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(f"wrote {SEAL.relative_to(ROOT)}")
    print(f"sha256={digest} files={n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
