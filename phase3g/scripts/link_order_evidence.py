"""Phase 3G evidence for G1: which character each Wii/3DS skill-link row belongs to. Compares id order (2C..3F) with the
games' order (canon.WII_LINK_ORDER) on game-written data only; converter output cannot discriminate (it is written in
whichever order the converter assumed).

  A  genuine Wii saves (GitHub issue 1, phase3g/inputs/issue1): every linked skill id names its source character
     ((id - 1) // 25 + 1); a row's unlocked slots must not exceed what its pair affinity allows.
  B  the 3DS game's own re-derivation: x3_s291_export_3d (3D engine output, id order) was loaded and saved by the 3DS
     game with the skill screens viewed (x3_s291_azahar_x5_game_save); the game raised nine rows. A raise means the
     game's partner for that row has a higher affinity than what the row held.

Pair affinity: Wii 16-bit flags 0x29 + p, pairs in lexicographic id order (1,2)=0 ... (6,7)=20 (JNL_PCrelatelist
on_pain columns); Fiora-8 uses Fiora's pairs. Slots allowed ~ min(5, 1 + affinity // 1000) (2C; the games may lag).
Usage: python phase3g/scripts/link_order_evidence.py   -> phase3g/logs/link_order_evidence.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P3G = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3G)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(1, os.path.join(ROOT, "phase3a", "src"))
import canon  # noqa: E402
import flagmap as fm  # noqa: E402
import wii_save  # noqa: E402
import xc3d  # noqa: E402

ISSUE1 = os.path.join(P3G, "inputs", "issue1")
F3D = os.path.join(ROOT, "phase3d", "fixtures")
PAIR = {}
for a in range(1, 8):
    for b in range(a + 1, 8):
        PAIR[(a, b)] = len(PAIR)


def pair_affinity(w, a, b):
    a, b = (3 if a == 8 else a), (3 if b == 8 else b)
    return fm.wii_get(w, 0x29 + PAIR[(min(a, b), max(a, b))])


def slots_allowed(w, a, b):
    return min(5, 1 + pair_affinity(w, a, b) // 1000)


def orders(k, mc):
    fiora = 8 if 8 in mc else 3
    return {"id_order": [x for x in mc if x != k],
            "games_order": [x for x in canon.WII_LINK_ORDER + (fiora,) if x != k]}


def wii_bytes(p):
    b = open(p, "rb").read()
    return xc3d.transcode(xc3d.unpack(b), "wii") if b[:4] == b"!qzb" else b


def records(w):
    mc = canon.main_chars(fm.wii_get(w, 0x20))
    return {c["id"]: c for c in wii_save.decode_bytes(w)["characters"] if c["id"] in mc}, mc


def part_a():
    out = {}
    for f in sorted(os.listdir(ISSUE1)) if os.path.isdir(ISSUE1) else []:
        w = open(os.path.join(ISSUE1, f), "rb").read()
        recs, mc = records(w)
        res = {"story": fm.wii_get(w, 0x20)}
        for name in ("id_order", "games_order"):
            fit = misfit = over = 0
            for k, c in recs.items():
                for j, src in enumerate(orders(k, mc)[name]):
                    nodes = c["skill_rows"][5 + j]["nodes"]
                    for v, _ in nodes:
                        if v:
                            fit, misfit = (fit + 1, misfit) if (v - 1) // 25 + 1 == src else (fit, misfit + 1)
                    over += sum(1 for _, s in nodes if s) > slots_allowed(w, k, src)
            res[name] = {"linked_skills_in_source_row": fit, "linked_skills_elsewhere": misfit,
                         "rows_above_affinity": over}
        out[f] = res
    return out


def part_b():
    a, b = (os.path.join(F3D, n) for n in ("x3_s291_export_3d", "x3_s291_azahar_x5_game_save"))
    if not (os.path.exists(a) and os.path.exists(b)):
        return None
    wa, wb = wii_bytes(a), wii_bytes(b)
    ra, mc = records(wa)
    rb, _ = records(wb)
    raised = []
    for k in ra:
        o = orders(k, mc)
        for j in range(6):
            before = sum(1 for _, s in ra[k]["skill_rows"][5 + j]["nodes"] if s)
            after = sum(1 for _, s in rb[k]["skill_rows"][5 + j]["nodes"] if s)
            if after != before:
                ip, gp = o["id_order"][j], o["games_order"][j]
                raised.append({"char": k, "row": j, "before": before, "after": after,
                               "id_order_partner": ip, "id_order_allows": slots_allowed(wb, k, ip),
                               "games_order_partner": gp, "games_order_allows": slots_allowed(wb, k, gp)})
    return {"raised_rows": raised,
            "raise_needed_under_id_order": sum(r["before"] < r["id_order_allows"] for r in raised),
            "raise_needed_under_games_order": sum(r["before"] < r["games_order_allows"] and
                                                  r["after"] <= r["games_order_allows"] for r in raised)}


def main():
    res = {"A_genuine_wii_saves": part_a(), "B_3ds_game_rederivation": part_b()}
    os.makedirs(os.path.join(P3G, "logs"), exist_ok=True)
    json.dump(res, open(os.path.join(P3G, "logs", "link_order_evidence.json"), "w", encoding="utf-8"), indent=1)
    for f, r in res["A_genuine_wii_saves"].items():
        print(f"A {f} (story {r['story']}): id order {r['id_order']} | games' order {r['games_order']}")
    b = res["B_3ds_game_rederivation"]
    if b:
        print(f"B 3DS game raised {len(b['raised_rows'])} rows: a raise is due under id order for "
              f"{b['raise_needed_under_id_order']}, under the games' order for {b['raise_needed_under_games_order']}")


if __name__ == "__main__":
    main()
