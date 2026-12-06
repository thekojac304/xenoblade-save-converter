"""Phase 3I byte parity: 3H release engine (release_candidate_3H/source) vs 3I engine (research tree).
Cases: the 3H parity cases (3E set + the three issue-1 saves) plus the audit census (every game-written DE save onto
six Wii bases, every game-written Wii save onto six DE templates). Every differing byte must belong to a 3I fix:
  DE outputs  - mirror flags 0x3550-0x3617 (finding 1) or the held award slots 70/120/130/132-134 (finding 2);
  Wii outputs - skill-link rows 5..10 of a character record or a section CRC (finding 5, era-crossing bases only).
3DS outputs are compared in their decompressed Wii layout. Read-only apart from phase3i/work and phase3i/logs.
   python phase3i/scripts/parity_3h.py -> phase3i/work/parity_3h.json, phase3i/logs/parity_3h.txt"""
import hashlib
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P3I = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3I)
sys.path.insert(0, os.path.join(ROOT, "phase3f", "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(1, os.path.join(ROOT, "phase3a", "src"))
sys.path.insert(0, HERE)
import parity_3e as P  # noqa: E402  (CASES, CHILD)
import template_dependence as TD  # noqa: E402
import wii_save  # noqa: E402
import xc3d  # noqa: E402

WORK = os.path.join(P3I, "work", "parity")
ISSUE1 = os.path.join(ROOT, "phase3g", "inputs", "issue1")
CASES = P.CASES + [("wii_to_de", f"issue1_{n}", os.path.join(ISSUE1, n), P.TPL) for n in ("monado01", "monado02",
                                                                                          "monado03")]
CASES += [("de_to_wii", f"census_{s}__{t}", sp, tp) for s, sp in TD.DE_GAME.items() for t, tp in TD.WII_BASES.items()]
CASES += [("wii_to_de", f"census_{s}__{t}", sp, tp) for s, sp in TD.WII_GAME.items() for t, tp in TD.DE_TEMPLATES.items()]
CASES = [c for c in CASES if os.path.exists(c[2]) and os.path.exists(c[3])]

WII_CRCS = {hdr + 0xE + i for _, hdr, _, _ in wii_save.SECTIONS for i in (0, 1)}
WII_LINKS = [(wii_save.CHAR_BASE + wii_save.CHAR_SIZE * k + 0x1F4 + 13 * 5,
              wii_save.CHAR_BASE + wii_save.CHAR_SIZE * k + 0x1F4 + 13 * 11) for k in range(1, 9)]
DE_MIRROR = {0x50 + 4 * ((g - 0xA20) >> 5) + (((g - 0xA20) & 31) >> 3) for g in range(0x3550, 0x3618)}
DE_AWARDS = {0xDF0 + 2 * (g - 0x20) + i for g in (0x86, 0xB8, 0xC2, 0xC4, 0xC5, 0xC6) for i in (0, 1)}


def run(src, tag):
    w = os.path.join(WORK, tag)
    if os.path.isdir(w):
        shutil.rmtree(w)
    os.makedirs(w)
    r = subprocess.run([sys.executable, "-c", P.CHILD, src, w, json.dumps(CASES)], capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(r.stderr[-2000:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def classify(b, i):
    if b[:4] == b"USRD":
        if any(lo <= i < hi for lo, hi in WII_LINKS):
            return "link_rows"
        return "section_crc" if i in WII_CRCS else "other"
    if i in DE_MIRROR:
        return "mirror_flags"
    return "award_slots" if i in DE_AWARDS else "other"


def layout(b):
    return xc3d.transcode(xc3d.unpack(b), "wii") if b[:4] == b"!qzb" else b


def main():
    a = run(os.path.join(ROOT, "release_candidate_3H", "source"), "3h_rc")
    b = run(ROOT, "3i")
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
            out[k] = {"3h_rc": "ok", "3i": "ok", "identical": bx == by, "same_length": len(bx) == len(by),
                      "differing_bytes": kinds, "only_3i_fixes": len(bx) == len(by) and "other" not in kinds,
                      "sha_3i": hashlib.sha256(by).hexdigest()[:16]}
        else:
            out[k] = {"3h_rc": "ok" if x["ok"] else x["error"], "3i": "ok" if y["ok"] else y["error"]}
    os.makedirs(os.path.join(P3I, "logs"), exist_ok=True)
    json.dump(out, open(os.path.join(P3I, "work", "parity_3h.json"), "w"), indent=1)
    lines = [f"{k} {json.dumps({kk: (vv[:100] if isinstance(vv, str) else vv) for kk, vv in v.items() if not kk.startswith('sha')})}"
             for k, v in out.items()]
    both = [v for v in out.values() if v.get("3i") == "ok" and v.get("3h_rc") == "ok"]
    lines.append(f"{len(out)} cases; {len(both)} converted by both: {sum(v['identical'] for v in both)} identical, "
                 f"{sum(v['only_3i_fixes'] and not v['identical'] for v in both)} differ only in 3I-fix bytes, "
                 f"{sum(not v['only_3i_fixes'] for v in both)} differ elsewhere; "
                 f"3I only: {[k for k, v in out.items() if v.get('3i') == 'ok' and v.get('3h_rc') != 'ok']}; "
                 f"3H only: {[k for k, v in out.items() if v.get('3h_rc') == 'ok' and v.get('3i') != 'ok']}")
    open(os.path.join(P3I, "logs", "parity_3h.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(lines[-1])


if __name__ == "__main__":
    main()
