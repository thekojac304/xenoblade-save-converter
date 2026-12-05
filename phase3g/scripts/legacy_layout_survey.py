"""Phase 3G: how well can a Wii/3DS save's link-row layout (games' order vs the id order of 3B-3F exports) be told
apart, per character? For every fixture: linked skills that fit each order, unlocked slots above the pair's affinity
under each order, and what canon.wii_link_sources decides.   python phase3g/scripts/legacy_layout_survey.py"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import link_order_evidence as ev  # noqa: E402
import canon  # noqa: E402

FILES = {
    "native": ["phase3a/fixtures/wii_user_s150.bin", "phase3c/fixtures/wii_s150_dolphin_dD_travel_unconverted",
               "phase3g/inputs/issue1/monado01", "phase3g/inputs/issue1/monado02", "phase3g/inputs/issue1/monado03"],
    "old_export": ["phase3c/fixtures/wii_s154_export_3c", "phase3c/fixtures/x3_s154_export_3c",
                   "phase3d/fixtures/wii_s276_export_3d", "phase3d/fixtures/wii_s283_export_3d",
                   "phase3d/fixtures/wii_s288_export_3d", "phase3d/fixtures/wii_s291_export_3d",
                   "phase3d/fixtures/x3_s291_export_3d", "phase3e/fixtures/wii_s156_export_3e",
                   "phase3e/fixtures/x3_s156_export_3e", "phase3f/fixtures/wii_s288_export_3f",
                   "phase3f/fixtures/x3_s288_export_3e_engine", "phase3f/fixtures/x3_s288_export_3f"],
    "game_save_of_old_export": [
        "phase3b/fixtures/wii_dolphin_walked_monado01", "phase3b/fixtures/x3_azahar_battle_monado01",
        "phase3c/fixtures/wii_s156_dolphin_d1_game_save", "phase3c/fixtures/wii_s156_dolphin_d2_reload_save",
        "phase3c/fixtures/x3_s156_azahar_x1_game_save", "phase3d/fixtures/wii_s276_dolphin_wd_game_save",
        "phase3d/fixtures/wii_s283_dolphin_wd_game_save", "phase3d/fixtures/wii_s288_dolphin_wd_game_save",
        "phase3d/fixtures/wii_s291_dolphin_wd_game_save", "phase3d/fixtures/x3_s291_azahar_x5_game_save",
        "phase3e/fixtures/wii_s158_dolphin_a1_game_save", "phase3e/fixtures/wii_s160_dolphin_a5c_game_save",
        "phase3e/fixtures/wii_s160_dolphin_a6_reload_save", "phase3e/fixtures/x3_s158_azahar_x2_game_save",
        "phase3e/fixtures/x3_s160_azahar_x6c_game_save", "phase3e/fixtures/x3_s160_azahar_x7_reload_save",
        "phase3f/fixtures/x3_s291_azahar_x2_reunion_save", "phase3f/fixtures/x3_s291_azahar_x3_reunion_save",
        "phase3f/fixtures/x3_s291_azahar_x4_reload_save"],
}


def survey(w):
    recs, mc = ev.records(w)
    out = {}
    for k, c in recs.items():
        rows = c["skill_rows"]
        o = ev.orders(k, mc)
        r = {}
        for name, order in o.items():
            counts = [sum(1 for _, s in rows[5 + j]["nodes"] if s) for j in range(len(order))]
            r[name] = {"links_fit": canon._links_fit(rows, order),
                       "over_affinity": [src for j, src in enumerate(order)
                                         if counts[j] > ev.slots_allowed(w, k, src)]}
        r["links"] = sum(1 for j in range(6) for v, _ in rows[5 + j]["nodes"] if v)
        r["unlocked"] = [sum(1 for _, s in rows[5 + j]["nodes"] if s) for j in range(6)]
        r["permutation_matters"] = any(r["unlocked"][j] != r["unlocked"][o["id_order"].index(src)]
                                       for j, src in enumerate(o["games_order"]))
        r["decided"] = "games" if canon.wii_link_sources(k, mc, rows, canon.wii_link_slots(w)) == o["games_order"] else "id"
        out[k] = r
    return out


def main():
    res = {}
    for kind, files in FILES.items():
        for f in files:
            p = os.path.join(ROOT, f)
            if not os.path.exists(p):
                continue
            w = ev.wii_bytes(p)
            s = survey(w)
            res[f] = {"kind": kind, "chars": s}
            amb = [k for k, r in s.items() if r["games_order"]["links_fit"] and r["id_order"]["links_fit"]]
            matter = [k for k in amb if s[k]["permutation_matters"]]
            og = sum(len(r["games_order"]["over_affinity"]) for r in s.values())
            oi = sum(len(r["id_order"]["over_affinity"]) for r in s.values())
            dec = "".join(r["decided"][0] for r in s.values())
            print(f"{kind:24s} {os.path.basename(f):38s} links-ambiguous {amb} (unlocks differ: {matter}) "
                  f"over-affinity games {og} id {oi} decided {dec}")
    os.makedirs(os.path.join(ROOT, "phase3g", "logs"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, "phase3g", "logs", "legacy_layout_survey.json"), "w"), indent=1,
              default=str)


if __name__ == "__main__":
    main()
