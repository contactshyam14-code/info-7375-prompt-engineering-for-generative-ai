"""Controlled-failure trigger (CONTROLLED-FAILURE.md section 1). SEEDED: the insertion is the only fabricated part.

  python tools/plant_dead.py LIVE_RAW_DIR NOV_RAW_FILE POSTING_ID OUT_DIR

Copies a live run's raw/ to OUT_DIR, inserts one real posting object from an older saved formlabs response into
the formlabs list, and writes a meta that says so (seeded: true, planted: {...}). The fetch time stays the live
one, because the planted posting stands for "a posting the list still showed when the proposal was built".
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
    old = json.loads(old_file.read_bytes())
    obj = next(j for j in old["jobs"] if str(j["id"]) == pid)
    if any(str(j["id"]) == pid for j in data["jobs"]):
        sys.exit(f"{pid} is still listed live; it cannot stand for a dead posting")
    data["jobs"].append(obj)
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    src.write_bytes(body)
    meta_p = out / "greenhouse-formlabs.meta.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8"))
    meta.update(seeded=True, sha256=hashlib.sha256(body).hexdigest(), bytes=len(body),
                planted={"id": pid, "title": obj["title"], "from_file": old_file.as_posix(),
                         "from_file_sha256": hashlib.sha256(old_file.read_bytes()).hexdigest(),
                         "live_raw_sha256_before_plant": hashlib.sha256((live_raw / "greenhouse-formlabs.json").read_bytes()).hexdigest(),
                         "why": "controlled failure: a dead posting on a list the proposal trusted"})
    meta_p.write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8")
    print(f"planted {pid} ({obj['title']}) into {src}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
