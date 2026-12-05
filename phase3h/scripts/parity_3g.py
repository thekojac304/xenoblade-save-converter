"""Phase 3H byte parity: 3G release engine (release_candidate_3G/source) vs 3H engine (research tree), on the 3G parity
cases plus all three issue-1 saves. Every differing byte must be guest data: Wii party words 9-11 (0xD220..0xD22B), their
THUM copy (0x58..0x63) or a Wii section CRC; DE party block +0x20..+0x2F. 3DS outputs are compared in their
decompressed Wii layout. Read-only apart from phase3h/work.
   python phase3h/scripts/parity_3g.py -> phase3h/work/parity_3g.json, phase3h/logs/parity_3g.txt"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P3H = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3H)
sys.path.insert(0, os.path.join(ROOT, "phase3f", "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(1, os.path.join(ROOT, "phase3a", "src"))
import parity_3e as P  # noqa: E402  (CASES, CHILD)
import wii_save  # noqa: E402
import xc3d  # noqa: E402

WORK = os.path.join(P3H, "work", "parity")
ISSUE1 = os.path.join(ROOT, "phase3g", "inputs", "issue1")
CASES = P.CASES + [("wii_to_de", f"issue1_{n}", os.path.join(ISSUE1, n), P.TPL) for n in ("monado01", "monado02",
                                                                                          "monado03")]
WII_GUESTS = [(0xD220, 0xD22C), (0x58, 0x64)]
WII_CRCS = {hdr + 0xE + i for _, hdr, _, _ in wii_save.SECTIONS for i in (0, 1)}
DE_GUESTS = (0x1526F8, 0x152708)


def run(src, tag):
    w = os.path.join(WORK, tag)
    if os.path.isdir(w):
        shutil.rmtree(w)
    os.makedirs(w)
    r = subprocess.run([sys.executable, "-c", P.CHILD, src, w, json.dumps(CASES)], capture_output=True, text=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


def classify(b, i):
    if b[:4] == b"USRD":
        if any(lo <= i < hi for lo, hi in WII_GUESTS):
            return "guests"
        return "section_crc" if i in WII_CRCS else "other"
    return "guests" if DE_GUESTS[0] <= i < DE_GUESTS[1] else "other"


def layout(b):
    return xc3d.transcode(xc3d.unpack(b), "wii") if b[:4] == b"!qzb" else b


def main():
    a = run(os.path.join(ROOT, "release_candidate_3G", "source"), "3g_rc")
    b = run(ROOT, "3h")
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
            out[k] = {"3g_rc": "ok", "3h": "ok", "identical": bx == by, "same_length": len(bx) == len(by),
                      "differing_bytes": kinds, "only_guests": len(bx) == len(by) and "other" not in kinds,
                      "sha_3h": hashlib.sha256(by).hexdigest()[:16]}
        else:
            out[k] = {"3g_rc": "ok" if x["ok"] else x["error"], "3h": "ok" if y["ok"] else y["error"]}
    os.makedirs(os.path.join(P3H, "logs"), exist_ok=True)
    json.dump(out, open(os.path.join(P3H, "work", "parity_3g.json"), "w"), indent=1)
    lines = [f"{k} {json.dumps({kk: (vv[:100] if isinstance(vv, str) else vv) for kk, vv in v.items() if not kk.startswith('sha')})}"
             for k, v in out.items()]
    both = [v for v in out.values() if v.get("3h") == "ok" and v.get("3g_rc") == "ok"]
    lines.append(f"{len(both)} cases converted by both: {sum(v['identical'] for v in both)} identical, "
                 f"{sum(v['only_guests'] and not v['identical'] for v in both)} differ only in guest data, "
                 f"{sum(not v['only_guests'] for v in both)} differ elsewhere; "
                 f"3H only: {[k for k, v in out.items() if v.get('3h') == 'ok' and v.get('3g_rc') != 'ok']}; "
                 f"3G only: {[k for k, v in out.items() if v.get('3g_rc') == 'ok' and v.get('3h') != 'ok']}")
    open(os.path.join(P3H, "logs", "parity_3g.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
