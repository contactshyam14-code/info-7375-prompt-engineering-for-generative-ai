"""APPROVAL.md section 3 demo, SEEDED: one posting differs, everything else identical.

  python tools/swap_posting.py LIVE_RAW_DIR OLDER_RAW_FILE POSTING_ID OUT_DIR

Copies a live raw/ dir and replaces ONE formlabs posting object with that posting's object from an older saved
response (a real earlier version of the same posting). The meta says seeded + which posting was swapped.
"""
import hashlib
import json
import pathlib
import shutil
import sys


def main(live_raw, old_file, pid, out):
    live_raw, old_file, out = pathlib.Path(live_raw), pathlib.Path(old_file), pathlib.Path(out)
    if out.exists():
        sys.exit(f"{out} exists; refusing to overwrite evidence")
    shutil.copytree(live_raw, out)
    src = out / "greenhouse-formlabs.json"
    data = json.loads(src.read_bytes())
    old = next(j for j in json.loads(old_file.read_bytes())["jobs"] if str(j["id"]) == pid)
    i = next(k for k, j in enumerate(data["jobs"]) if str(j["id"]) == pid)
    changed = sorted(f for f in ("title", "location", "content") if data["jobs"][i].get(f) != old.get(f))
    data["jobs"][i] = old
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    src.write_bytes(body)
    mp = out / "greenhouse-formlabs.meta.json"
    meta = json.loads(mp.read_text(encoding="utf-8"))
    meta.update(seeded=True, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body),
                planted={"swapped_id": pid, "fields_that_differ": changed, "older_version_from": old_file.as_posix(),
                         "why": "demo: one posting changes, everything else identical"})
    mp.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(f"swapped {pid}: fields that differ between versions: {changed}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
