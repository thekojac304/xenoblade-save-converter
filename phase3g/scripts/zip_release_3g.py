"""Zip the portable folder of release_candidate_3G for the GitHub release (Phase 3G). Read-only on the release
candidate; writes a new folder only.

  python phase3g/scripts/zip_release_3g.py [out folder, default phase3g/work/release]

Writes XCSaveConverter-3G-rc1-win-x64.zip (top folder XCSaveConverter/, like 3F-rc1.1) and SHA256SUMS.txt. Refuses if
the zip exists, if any file name looks like a save or a game table, or if the folder's own SHA256SUMS entries do not
match.
"""
import hashlib
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
RC = os.path.join(ROOT, "release_candidate_3G")
APP = os.path.join(RC, "XCSaveConverter")
NAME = "XCSaveConverter-3G-rc1-win-x64.zip"
FORBIDDEN = ("monado0", "bfsgame", "bfssystem", ".sav", ".bin", "bdat_", ".sidecar.json", ".record.json")


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main(out):
    zp = os.path.join(out, NAME)
    if os.path.exists(zp):
        raise SystemExit(f"{zp} exists; not replacing it")
    listed = {}
    for line in open(os.path.join(RC, "SHA256SUMS.txt"), encoding="utf-8"):
        h, p = line.rstrip("\n").split(" *", 1)
        listed[p] = h
    files = []
    for r, ds, fs in os.walk(APP):
        ds.sort()
        for f in sorted(fs):
            p = os.path.join(r, f)
            rel = os.path.relpath(p, RC).replace("\\", "/")
            if any(x in f.lower() for x in FORBIDDEN):
                raise SystemExit(f"refusing: {rel} looks like a save or game data")
            if listed.get(rel) != sha(p):
                raise SystemExit(f"refusing: {rel} does not match release_candidate_3G/SHA256SUMS.txt")
            files.append((p, rel))
    os.makedirs(out, exist_ok=True)
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p, rel in files:
            z.write(p, rel)
    h = sha(zp)
    with open(os.path.join(out, "SHA256SUMS.txt"), "w", newline="\n") as f:
        f.write(f"{h} *{NAME}\n")
    print(f"{len(files)} files -> {zp}\nsha256 {h}  size {os.path.getsize(zp)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "phase3g", "work", "release")))
