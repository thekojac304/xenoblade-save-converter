"""Phase 3G byte parity: 3F release engine (release_candidate_3F/source) vs 3G engine (research tree), on the 3F parity
cases plus the issue-1 saves. Every differing byte must be part of a skill-link row (Wii/3DS: record +0x1F4 + 13*(5..10);
DE: character record +0xA4..+0xEC, unlock indexes and link slots) or a Wii section CRC that covers one. 3DS outputs are
compared in their decompressed Wii layout.
   python phase3g/scripts/parity_3f.py -> phase3g/work/parity_3f.json"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P3G = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3G)
sys.path.insert(0, os.path.join(ROOT, "phase3f", "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(1, os.path.join(ROOT, "phase3a", "src"))
import parity_3e as P  # noqa: E402  (CASES, CHILD)
import wii_save  # noqa: E402
import xc3d  # noqa: E402

WORK = os.path.join(P3G, "work", "parity")
ISSUE1 = os.path.join(P3G, "inputs", "issue1")
CASES = P.CASES + [("wii_to_de", f"issue1_{n}", os.path.join(ISSUE1, n), P.TPL) for n in ("monado01", "monado02")]
DE_CHARS, DE_REC = 0x152728, 0x138
WII_LINKS = [(wii_save.CHAR_BASE + wii_save.CHAR_SIZE * k + 0x1F4 + 13 * 5,
              wii_save.CHAR_BASE + wii_save.CHAR_SIZE * k + 0x1F4 + 13 * 11) for k in range(1, 9)]
WII_CRCS = {hdr + 0xE + i for _, hdr, _, _ in wii_save.SECTIONS for i in (0, 1)}


def run(src, tag):
    w = os.path.join(WORK, tag)
    if os.path.isdir(w):
        shutil.rmtree(w)
    os.makedirs(w)
    r = subprocess.run([sys.executable, "-c", P.CHILD, src, w, json.dumps(CASES)], capture_output=True, text=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


def classify(b, i):
    if b[:4] == b"USRD":
        if any(lo <= i < hi for lo, hi in WII_LINKS):
            return "link_rows"
        return "section_crc" if i in WII_CRCS else "other"
    if i >= DE_CHARS and (i - DE_CHARS) // DE_REC < 8 and 0xA4 <= (i - DE_CHARS) % DE_REC < 0xEC:
        return "link_rows"
    return "other"


def layout(b):
    return xc3d.transcode(xc3d.unpack(b), "wii") if b[:4] == b"!qzb" else b


def main():
    a = run(os.path.join(ROOT, "release_candidate_3F", "source"), "3f_rc")
    b = run(ROOT, "3g")
    out = {}
    for k in a:
        x, y = a[k], b[k]
        if x["ok"] and y["ok"]:
            bx, by = layout(bytes.fromhex(x["main"])), layout(bytes.fromhex(y["main"]))
            kinds = {}
            for i in range(min(len(bx), len(by))):
                if bx[i] != by[i]:
                    c = classify(bx, i)
                    kinds[c] = kinds.get(c, 0) + 1
            out[k] = {"3f_rc": "ok", "3g": "ok", "identical": bx == by, "same_length": len(bx) == len(by),
                      "differing_bytes": kinds, "only_link_rows": len(bx) == len(by) and "other" not in kinds,
                      "sha_3g": hashlib.sha256(by).hexdigest()[:16]}
        else:
            out[k] = {"3f_rc": "ok" if x["ok"] else x["error"], "3g": "ok" if y["ok"] else y["error"]}
    json.dump(out, open(os.path.join(P3G, "work", "parity_3f.json"), "w"), indent=1)
    for k, v in out.items():
        print(k, {kk: (vv[:80] if isinstance(vv, str) else vv) for kk, vv in v.items() if not kk.startswith("sha")})
    both = [v for v in out.values() if v.get("3g") == "ok" and v.get("3f_rc") == "ok"]
    print(f"{len(both)} cases converted by both: {sum(v['identical'] for v in both)} identical, "
          f"{sum(v['only_link_rows'] and not v['identical'] for v in both)} differ only in link rows, "
          f"{sum(not v['only_link_rows'] for v in both)} differ elsewhere")


if __name__ == "__main__":
    main()
