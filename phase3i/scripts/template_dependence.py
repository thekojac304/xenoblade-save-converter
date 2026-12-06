"""Audit A1 (after 3H): which output bytes come from the template / base save instead of the source save?

Each game-written source save is converted several times, each time onto a different destination save (Wii -> DE:
DE templates; DE -> Wii: Wii bases). An output byte that differs between those runs depends on the destination save,
not on the source: the converter does not carry it. That is the signature of the 3H bug (DE -> Wii guest words came
from the Wii base). Fresh conversions only (no sidecar): a return with a sidecar restores its own save's bytes by
design.

Each template-dependent run of bytes is named from the decoders' layout and checked for variation across the
game-written saves of the output platform (a run that is constant in every game save is lower risk - but the guest
words were zero in all but one save).

Read-only apart from phase3i/work and phase3i/logs.   python phase3i/scripts/template_dependence.py
"""
import collections
import json
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P3I = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3I)
for p in (os.path.join(ROOT, "tools"), os.path.join(ROOT, "phase3a", "src")):
    sys.path.insert(0, p)
import de_save  # noqa: E402
import wii_save as W  # noqa: E402
import xcservice as xs  # noqa: E402

WORK = os.path.join(P3I, "work", "template_dependence")
F2 = os.path.join(ROOT, "phase2f", "fixtures", "real")
ISS = os.path.join(ROOT, "phase3g", "inputs", "issue1")
# Game-written saves with no converter in their history
WII_GAME = {"w006": os.path.join(ROOT, "phase3a", "fixtures", "wii_d7_s006.bin"),
            "w018": os.path.join(ROOT, "phase3a", "fixtures", "wii_user_s018.bin"),
            "w150": os.path.join(ROOT, "phase3a", "fixtures", "wii_user_s150.bin"),
            "w150t": os.path.join(ROOT, "phase3c", "fixtures", "wii_s150_dolphin_dD_travel_unconverted"),
            "i160": os.path.join(ISS, "monado01"), "i170": os.path.join(ISS, "monado03"),
            "i332": os.path.join(ISS, "monado02")}
DE_GAME = {"d020": os.path.join(F2, "s020_v10_monado.sav"),
           "d156": os.path.join(ROOT, "phase3c", "fixtures", "de_s156_monado_autosave.sav"),
           "d206": os.path.join(F2, "s206_v10_monado.sav"), "d232": os.path.join(F2, "s232_v10_monado.sav"),
           "d233": os.path.join(ROOT, "phase3c", "fixtures", "de_s233_monado_autosave_l1.sav"),
           "d241": os.path.join(F2, "s241_v10_monado.sav"), "d258": os.path.join(F2, "s258_v10_monado.sav"),
           "d269": os.path.join(F2, "s269_v10_monado.sav"),
           "d288": os.path.join(ROOT, "phase3d", "fixtures", "de_s288_v10_monado.sav"),
           "d291": os.path.join(ROOT, "phase3d", "fixtures", "de_s291_v10_monado.sav")}
DE_TEMPLATES = {"tpl": os.path.join(ROOT, "work", "template", "bfsgame00.sav"),
                **{k: DE_GAME[k] for k in ("d020", "d156", "d232", "d269", "d291")}}
WII_BASES = {**{k: WII_GAME[k] for k in ("w018", "w150", "i160", "i170", "i332")},
             "w291g": os.path.join(ROOT, "phase3d", "fixtures", "wii_s291_dolphin_wd_game_save")}


def rd(p):
    with open(p, "rb") as f:
        return f.read()


# ---- naming -------------------------------------------------------------------------------------------------------
WII_CRC = {hdr + 0xE + i: name for name, hdr, _, _ in W.SECTIONS for i in (0, 1)}
WII_CHAR_FIELDS = sorted(W.CHAR_FIELDS)
DE_CHAR_SIZE = 0x138
DE_L = {"party": 0x1526D8, "chars": 0x152728, "arts": 0x153AA8}


def wii_name(o):
    if o in WII_CRC:
        return f"{WII_CRC[o]} section CRC"
    if o < 0x10:
        return "file header"
    for name, hdr, start, end in W.SECTIONS:
        if hdr <= o < start:
            return f"{name} section header +0x{o - hdr:X}"
        if start <= o < end:
            if name == "GAME":
                if o < W.CHAR_BASE:
                    return f"GAME object +0x{o - W.GAME:X}"
                k, r = divmod(o - W.CHAR_BASE, W.CHAR_SIZE)
                f = [n for off, sz, n, _ in WII_CHAR_FIELDS if off <= r < off + sz]
                return f"GAME char {k} ({W.CHAR_NAMES.get(k, '#%d' % k)}) +0x{r:X} {f[0] if f else '?'}"
            if name == "ITEM":
                rel = o - W.ITEM
                for bn, _, bo, rs, _slots in W.BOXES:
                    nxt = min([b[2] for b in W.BOXES if b[2] > bo] + [W.ITEM_TAIL])
                    if bo <= rel < nxt:
                        s, r = divmod(rel - bo, rs)
                        return f"ITEM {bn} slot {s} +0x{r:X}"
                return f"ITEM tail +0x{rel - W.ITEM_TAIL:X}"
            return f"{name} +0x{o - start:X} (file 0x{o:X})"
    return "between sections (memory leftovers)"


def de_name(o):
    for bn, _, bo, rs, slots in de_save.BOXES:
        if bo <= o < bo + rs * slots:
            s, r = divmod(o - bo, rs)
            return f"DE box {bn} slot {s} +0x{r:X}"
    if de_save.SERIALS <= o < de_save.SERIALS + 4 * 16:
        return f"DE item serial counters +0x{o - de_save.SERIALS:X}"
    if de_save.MONEY <= o < de_save.MONEY + 4:
        return "DE money"
    if DE_L["party"] <= o < DE_L["chars"]:
        return f"DE party block +0x{o - DE_L['party']:X}"
    if DE_L["chars"] <= o < DE_L["arts"]:
        k, r = divmod(o - DE_L["chars"], DE_CHAR_SIZE)
        return f"DE char {k} +0x{r:X}"
    if DE_L["arts"] <= o:
        return f"DE art block +0x{o - DE_L['arts']:X}"
    return f"DE 0x{o:X}"


def runs(offsets, gap=3):
    out = []
    for o in sorted(offsets):
        if out and o - out[-1][1] <= gap:
            out[-1][1] = o
        else:
            out.append([o, o])
    return [(a, b + 1) for a, b in out]


# ---- conversions --------------------------------------------------------------------------------------------------
def convert_all(direction):
    srcs, dests = (WII_GAME, DE_TEMPLATES) if direction == "wii_to_de" else (DE_GAME, WII_BASES)
    outs, errors = collections.defaultdict(dict), {}
    for s, sp in srcs.items():
        if not os.path.exists(sp):
            errors[s] = "source missing"
            continue
        for t, tp in dests.items():
            if not os.path.exists(tp):
                continue
            o = os.path.join(WORK, direction, f"{s}__{t}")
            if os.path.isdir(o):
                shutil.rmtree(o)
            try:
                if direction == "wii_to_de":
                    r = xs.wii_to_de(xs.WiiToDeRequest(wii=sp, out=o, template=tp))
                else:
                    r = xs.de_to_wii_convert(xs.DeToWiiRequest(de=sp, out=o, base=tp, overflow="sidecar"))
                outs[s][t] = rd(r.main_output)
            except Exception as e:  # noqa: BLE001 - a refusal is a result here
                errors[f"{s}__{t}"] = str(e)[:300]
    return outs, errors


def analyse(direction, outs, errors):
    game = WII_GAME if direction == "de_to_wii" else DE_GAME
    game_imgs = {k: rd(p) for k, p in game.items() if os.path.exists(p)}
    name = wii_name if direction == "de_to_wii" else de_name
    dep_count = collections.Counter()
    per_source = {}
    for s, by_t in outs.items():
        imgs = list(by_t.values())
        if len(imgs) < 2:
            continue
        n = len(imgs[0])
        dep = [i for i in range(n) if any(im[i] != imgs[0][i] for im in imgs[1:])]
        per_source[s] = {"destinations": sorted(by_t), "dependent_bytes": len(dep)}
        dep_count.update(dep)
    result = []
    for a, b in runs(dep_count):
        vals = {g[a:b] for g in game_imgs.values()}
        result.append({"start": f"0x{a:X}", "end": f"0x{b:X}", "bytes": b - a, "first": name(a), "last": name(b - 1),
                       "sources_dependent": max(dep_count[i] for i in range(a, b) if i in dep_count),
                       "distinct_in_game_saves": len(vals), "nonzero_in_game_saves": sum(any(v) for v in vals)})
    return {"per_source": per_source, "errors": errors, "runs": result}


def main():
    os.makedirs(os.path.join(P3I, "logs"), exist_ok=True)
    report = {}
    for direction in ("de_to_wii", "wii_to_de"):
        outs, errors = convert_all(direction)
        report[direction] = analyse(direction, outs, errors)
        rs = report[direction]["runs"]
        print(f"{direction}: {sum(len(v) for v in outs.values())} conversions, {len(errors)} refused, "
              f"{len(rs)} template-dependent runs, {sum(r['bytes'] for r in rs)} bytes")
    json.dump(report, open(os.path.join(P3I, "work", "template_dependence.json"), "w"), indent=1)
    lines = []
    for direction, rep in report.items():
        lines.append(f"== {direction}: per source {json.dumps(rep['per_source'])}")
        lines += [f"   refused {k}: {v[:160]}" for k, v in rep["errors"].items()]
        for r in rep["runs"]:
            lines.append(f"{r['start']:>9}..{r['end']:<9} {r['bytes']:>6} B  src {r['sources_dependent']}  "
                         f"game distinct {r['distinct_in_game_saves']} nonzero {r['nonzero_in_game_saves']}  "
                         f"{r['first']}" + (f"  ->  {r['last']}" if r['last'] != r['first'] else ""))
    open(os.path.join(P3I, "logs", "template_dependence.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
