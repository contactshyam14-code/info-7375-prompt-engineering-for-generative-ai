r"""Build the Canvas zip from the committed HEAD only (no caches, no untracked files).

  python make_zip.py      -> ..\JayaramanGopalakrishnan_ShyamSundar_INFO7375_JS4.zip
Run it AFTER committing SIGNOFF.md and FRICTIONAL.md. The zip comment holds the full commit id.
"""
import pathlib
import subprocess
import zipfile

here = pathlib.Path(__file__).resolve().parent
out = here.parent / "JayaramanGopalakrishnan_ShyamSundar_INFO7375_JS4.zip"
if subprocess.run(["git", "status", "--porcelain"], cwd=here, capture_output=True, text=True).stdout.strip():
    raise SystemExit("uncommitted changes: commit first, so the zip matches GitHub")
head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=here, capture_output=True, text=True).stdout.strip()
subprocess.run(["git", "archive", "--format=zip", "--prefix=js4-plan-evidence-memory/", "-o", str(out), "HEAD"],
               cwd=here, check=True)
with zipfile.ZipFile(out, "a") as z:
    z.comment = f"js4-plan-evidence-memory @ {head}".encode()
    names = z.namelist()
bad = [n for n in names if any(s in n for s in ("__pycache__", ".pytest_cache", ".venv", ".env", "private/"))]
print(f"{out.name}: {len(names)} entries, commit {head}, {out.stat().st_size // 1024} KB, forbidden entries: {bad or 'none'}")
