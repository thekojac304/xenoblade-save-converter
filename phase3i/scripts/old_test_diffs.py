"""Phase 3I: the earlier tests that compare a Wii -> DE output with a frozen hash or with the frozen 2F-rc1 CLI.
Builds the same outputs with the 3H-rc1 engine and the 3I engine and classifies every differing byte (parity_3h
classes). Writes nothing (outputs stay in memory).
   python phase3i/scripts/old_test_diffs.py"""
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import parity_3h as PH  # noqa: E402

O = os.path.join(ROOT, "work", "originals")
JOBS = {"phase2d_baseline": (os.path.join(O, "monado01"), os.path.join(ROOT, "work", "template", "bfsgame00.sav"))}
CHILD = r'''
import os, sys, json, hashlib
src, out, wii, tpl = sys.argv[1:5]
sys.path.insert(0, os.path.join(src, "tools"))
import convert
out_b, log, fail = convert.build(open(wii, "rb").read(), open(tpl, "rb").read(), convert.load_tables(), (), "clear",
                                 wii, tpl)
assert not fail, fail
print(json.dumps({"hex": out_b.hex()}))
'''


def main():
    res = {}
    wii, tpl = JOBS["phase2d_baseline"]
    outs = {}
    for tag, src in (("3h", os.path.join(ROOT, "release_candidate_3H", "source")), ("3i", ROOT)):
        r = subprocess.run([sys.executable, "-c", CHILD, src, "-", wii, tpl], capture_output=True, text=True,
                           env={**os.environ, "XCCONV_DATA": os.path.join(ROOT, "data"), "PYTHONDONTWRITEBYTECODE": "1"})
        if r.returncode:
            sys.exit(r.stderr[-2000:])
        outs[tag] = bytes.fromhex(json.loads(r.stdout.strip().splitlines()[-1])["hex"])
    a, b = outs["3h"], outs["3i"]
    kinds = {}
    for i in range(min(len(a), len(b))):
        if a[i] != b[i]:
            c = PH.classify(a, i)
            kinds[c] = kinds.get(c, 0) + 1
    res["phase2d_baseline"] = {"3h": hashlib.sha256(a).hexdigest(), "3i": hashlib.sha256(b).hexdigest(),
                               "same_length": len(a) == len(b), "differing_bytes": kinds}
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
