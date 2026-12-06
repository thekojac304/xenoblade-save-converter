"""Phase 3I clean-directory checks of the packaged application (in addition to the 3B and 3A package tests, which are
run against the same build): the packaged xcconv.exe gives the 3I engine results, without Python.

  python phase3h\\scripts\\package_test_3h.py <portable folder> <clean test root> <result json>

  * every 3G check (version stamp now 3I-rc1): Fiora's later form away (288), stored equipment (269), character 8
    (291), B2/B3 3DS returns, issue-1 slots 01/02 with linked skills, DE 291 -> Wii link rows, older link-row layout,
    packaged output = source engine;
  * 3H (GitHub issue 1 slot 03, L-R, guest party): the slot with party entry 42 (Alvis travelling with the party)
    converts to the DE with the same members and guest list, returns unchanged byte for byte, and the packaged output
    = source engine; a DE story-232 save (Alvis in its guest list) reaches the Wii with Alvis in party words 9-11 and
    their THUM copy, and returns to the DE byte for byte; the Wii game's save of a 2F export of that DE save (which
    dropped Alvis) returns to the DE with Alvis kept;
  * 3I (post-3H audit): Wii -> DE leaves no DE-only mirror flag without its partner and keeps the template's award
    counters; a return onto the DE game's own 156 save keeps its mirror flags; DE 232's award-130 counter (508)
    survives a Wii trip with progress; DE 269 onto the 3D-era Wii 291 save converts with the DE's links; an
    unfinished DE return is refused by name; packaged output = source engine for the new results;
  * the license files are in the folder; the window starts and reports 3I-rc1.
The reporter's saves are read from phase3g/inputs/issue1 (not distributed); their checks are skipped (FAIL) if absent.
"""
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
P3I = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3I)
P3D = os.path.join(ROOT, "phase3d")
P3C = os.path.join(ROOT, "phase3c")
FX = os.path.join(P3D, "fixtures")
sys.path.insert(0, os.path.join(P3C, "tests"))
sys.path.insert(0, os.path.join(ROOT, "phase3b", "scripts"))
import package_test_3b as P  # noqa: E402  (clean_env, tree, sha)
import p3cfix as F  # noqa: E402
from p3cfix import H, T, rd  # noqa: E402
import canon  # noqa: E402
import xc3dservice as s3  # noqa: E402
import xcservice as xs  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "phase3g", "scripts"))
import link_order_evidence as ev  # noqa: E402
import de_save  # noqa: E402
import wii_save  # noqa: E402

GAMES = (1, 2, 4, 5, 7, 6)


def link_fields(chars):
    return {k: {f: c[f] for f in ("links", "link_unlock", "skill_learned")} for k, c in chars.items()}


def misplaced(w):
    recs, mc = ev.records(w)
    fiora = 8 if 8 in mc else 3
    return [(k, j, v) for k, c in recs.items() for j, src in enumerate([x for x in GAMES + (fiora,) if x != k])
            for v, _ in c["skill_rows"][5 + j]["nodes"] if v and (v - 1) // 25 + 1 != src]


def over_affinity(w):
    recs, mc = ev.records(w)
    return [(k, src) for k, c in recs.items() for j, src in enumerate(canon.wii_link_sources(k, mc))
            if sum(1 for _, st in c["skill_rows"][5 + j]["nodes"] if st) > ev.slots_allowed(w, k, src)]


def wii_out(d):
    names = sorted(f for f in os.listdir(d) if f.startswith("monado0")) if os.path.isdir(d) else []
    return os.path.join(d, names[0]) if len(names) == 1 else os.path.join(d, "<missing>")


def main(portable, root, result_path):
    t0 = time.time()
    portable, root, result_path = (os.path.abspath(p) for p in (portable, root, result_path))
    if os.path.exists(root):
        shutil.rmtree(root)
    app = os.path.join(root, "app", "XCSaveConverter")
    shutil.copytree(portable, app)
    inp = os.path.join(root, "inputs")
    os.makedirs(os.path.join(inp, "x3"))
    shutil.copyfile(H.DE_S232, os.path.join(inp, "s232.sav"))
    for n in ("monado01", "monado02", "monado03"):
        shutil.copyfile(os.path.join(os.path.dirname(H.X3_USER), n), os.path.join(inp, "x3", n))
    os.makedirs(os.path.join(inp, "a5"))
    with open(os.path.join(inp, "a5", "monado01"), "wb") as f:
        f.write(H.x3_a5_played())
    for n in ("de_s288_v10_monado.sav", "de_s291_v10_monado.sav", "x3_s291_azahar_x5_game_save",
              "x3_s291_export_3d.de_to_3ds.record.json"):
        shutil.copyfile(os.path.join(FX, n), os.path.join(inp, n))
    shutil.copyfile(os.path.join(P3D, "fixtures", "de_s269_v10_monado.sav"), os.path.join(inp, "de_s269.sav"))
    shutil.copyfile(os.path.join(ROOT, "phase2f", "fixtures", "real", "s269_v10_monado.sav"),
                    os.path.join(inp, "de_s269_census.sav"))          # Phase 3I: the audit census's DE 269
    F3F = os.path.join(ROOT, "phase3f", "fixtures")
    for n in ("x3_s291_azahar_x4_reload_save", "x3_s288_export_3f.de_to_3ds.record.json",
              "x3_s291_azahar_x2_reunion_save", "x3_s288_export_3e_engine.de_to_3ds.record.json"):
        shutil.copyfile(os.path.join(F3F, n), os.path.join(inp, n))
    shutil.copyfile(os.path.join(F3F, "de_s291_monado_m1b_native_reunion.sav"), os.path.join(inp, "de_s291_native.sav"))
    shutil.copyfile(os.path.join(ROOT, "phase3c", "fixtures", "de_s156_monado_autosave.sav"), os.path.join(inp, "de_s156.sav"))
    ISS = os.path.join(ROOT, "phase3g", "inputs", "issue1")
    os.makedirs(os.path.join(inp, "issue1"))
    for n in ("monado01", "monado02", "monado03"):
        if os.path.exists(os.path.join(ISS, n)):
            shutil.copyfile(os.path.join(ISS, n), os.path.join(inp, "issue1", n))
    shutil.copyfile(os.path.join(ROOT, "work", "template", "bfsgame00.sav"), os.path.join(inp, "de_template.sav"))
    shutil.copyfile(os.path.join(FX, "wii_s291_dolphin_wd_game_save"), os.path.join(inp, "wii_s291_game_save"))
    shutil.copyfile(os.path.join(ROOT, "phase3a", "fixtures", "wii_user_s150.bin"), os.path.join(inp, "wii_s150"))
    CHAIN = os.path.join(ROOT, "phase2f", "fixtures", "real", "game_chain_s232")
    os.makedirs(os.path.join(inp, "chain232"))
    for n in ("de_to_wii.sidecar.json", "w_saved_by_wii_game"):
        shutil.copyfile(os.path.join(CHAIN, n), os.path.join(inp, "chain232", n))
    inputs_before = P.tree(inp)
    data = os.path.join(root, "mydata")
    os.makedirs(data)
    for n in ("bdat_wii.json", "bdat_de.json"):
        shutil.copyfile(os.path.join(ROOT, "data", n), os.path.join(data, n))
    app_before = P.tree(app)
    exe = os.path.join(app, "xcconv.exe")
    res = {"portable": portable, "clean_root": root, "checks": []}

    def check(name, ok, **detail):
        res["checks"].append({"name": name, "ok": bool(ok), **detail})
        print(("PASS " if ok else "FAIL ") + name, flush=True)

    def run(*args):
        return subprocess.run([exe, *args], cwd=root, env=P.clean_env(data), capture_output=True, text=True,
                              timeout=900)

    s232, x3t = os.path.join(inp, "s232.sav"), os.path.join(inp, "x3", "monado01")
    o1 = os.path.join(root, "o1")
    r1 = run("de-to-3ds", "--de", s232, "--template", x3t, "--out", o1, "--overflow", "sidecar")
    check("xcconv.exe de-to-3ds (s232, overflow kept in the record)", r1.returncode == 0, out=r1.stdout[-400:],
          err=r1.stderr[-400:])
    check("version stamp 3I-rc1 (console and record)", "3I-rc1" in r1.stdout and
          json.load(open(os.path.join(o1, "de_to_3ds.record.json")))["converter_version"] == "3I-rc1")
    rec = os.path.join(o1, "de_to_3ds.record.json")
    o2 = os.path.join(root, "o2")
    r2 = run("3ds-to-de", "--3ds", os.path.join(o1, "3ds", "monado01"), "--record", rec, "--current-de", s232,
             "--out", o2)
    out2 = os.path.join(o2, "save_0", "bfsgame00.sav")
    check("B2: unplayed DE -> 3DS -> DE return is byte-identical (3B refused it)",
          r2.returncode == 0 and os.path.exists(out2) and rd(out2) == rd(s232), err=r2.stderr[-400:])
    o3 = os.path.join(root, "o3")
    r3 = run("3ds-to-de", "--3ds", os.path.join(inp, "a5", "monado01"), "--record", rec, "--current-de", s232,
             "--out", o3)
    out3 = os.path.join(o3, "save_0", "bfsgame00.sav")
    ok3 = r3.returncode == 0 and os.path.exists(out3)
    n_cr = len(canon.from_de(rd(out3), T)["de_only"]["items"].get("crystal", {})) if ok3 else None
    diffs = sum(F.de_only_bytes_equal(rd(s232), rd(out3), b)[1] for b in F.DBOX) if ok3 else None
    check("B3: 3DS game save -> DE keeps every DE-only item record (176 crystal entries, 0 records differ)",
          ok3 and n_cr == 176 and diffs == 0, crystal_entries=n_cr, records_differing=diffs, err=r3.stderr[-400:])
    src = os.path.join(root, "src_run")
    s1 = s3.convert3(s3.ThreeDSRequest("de_to_3ds", source=s232, out=os.path.join(src, "a"), template=x3t,
                                       overflow="sidecar"))
    s2 = s3.convert3(s3.ThreeDSRequest("3ds_to_de", source=os.path.join(inp, "a5", "monado01"),
                                       out=os.path.join(src, "b"), record=s1.sidecar_path, current=s232))
    check("packaged output identical to the source engine (3DS export and DE return)",
          ok3 and rd(s1.main_output) == rd(os.path.join(o1, "3ds", "monado01")) and rd(s2.main_output) == rd(out3))
    # Phase 3D: character 8 and D2
    s291 = os.path.join(inp, "de_s291_v10_monado.sav")
    o4 = os.path.join(root, "o4")
    r4 = run("de-to-3ds", "--de", s291, "--template", x3t, "--out", o4, "--overflow", "sidecar")
    o5 = os.path.join(root, "o5")
    r5 = run("3ds-to-de", "--3ds", os.path.join(o4, "3ds", "monado01"), "--record",
             os.path.join(o4, "de_to_3ds.record.json"), "--current-de", s291, "--out", o5)
    out5 = os.path.join(o5, "save_0", "bfsgame00.sav")
    check("character 8 (story 291): DE -> 3DS -> DE unplayed is byte-identical",
          r4.returncode == 0 and r5.returncode == 0 and os.path.exists(out5) and rd(out5) == rd(s291),
          err=(r4.stderr + r5.stderr)[-400:])
    o6 = os.path.join(root, "o6")
    r6 = run("3ds-to-de", "--3ds", os.path.join(inp, "x3_s291_azahar_x5_game_save"), "--record",
             os.path.join(inp, "x3_s291_export_3d.de_to_3ds.record.json"), "--current-de", s291, "--out", o6)
    out6 = os.path.join(o6, "save_0", "bfsgame00.sav")
    ok6 = r6.returncode == 0 and os.path.exists(out6)
    a, b = (canon.from_de(rd(p), T)["shared"] for p in (s291, out6)) if ok6 else ({}, {})
    check("3DS game's save with character 8 returns to DE (party, items)",
          ok6 and a["party"] == b["party"] == [8, 6, 5, 7, 2, 1, 4] and
          {x: sorted(map(str, map(canon.strip_order, v.values()))) for x, v in a["inventory"].items()} ==
          {x: sorted(map(str, map(canon.strip_order, v.values()))) for x, v in b["inventory"].items()},
          err=r6.stderr[-400:])
    o7 = os.path.join(root, "o7")
    r7 = run("de-to-3ds", "--de", os.path.join(inp, "de_s288_v10_monado.sav"), "--template", x3t, "--out", o7,
             "--overflow", "sidecar")
    s288 = os.path.join(inp, "de_s288_v10_monado.sav")
    o7b = os.path.join(root, "o7b")
    r7b = run("3ds-to-de", "--3ds", os.path.join(o7, "3ds", "monado01"), "--record",
              os.path.join(o7, "de_to_3ds.record.json"), "--current-de", s288, "--out", o7b)
    out7b = os.path.join(o7b, "save_0", "bfsgame00.sav")
    check("Fiora's later form away (288): DE -> 3DS -> DE unplayed is byte-identical (3E refused it)",
          r7.returncode == 0 and r7b.returncode == 0 and os.path.exists(out7b) and rd(out7b) == rd(s288),
          err=(r7.stderr + r7b.stderr)[-400:])
    import de_to_wii as _d2w
    import stored_gear as _sg
    import wii_save as _ws
    import xc3d as _x
    ok7 = r7.returncode == 0
    w7 = _x.transcode(_x.unpack(rd(os.path.join(o7, "3ds", "monado01"))), "wii") if ok7 else b""
    room_ok = False
    if ok7:
        ir7, caps7 = _ws.decode_bytes(w7), _d2w.wii_capacity(w7)
        need = _sg.reunion_room(canon.from_wii(w7, T)["shared"]["stored_gear"])
        room_ok = all(len([r for r in ir7["items"][bx] if r["index"] < 150 and r["header"]["gid"]]) <= caps7[bx] - n
                      for bx, n in need.items())
    check("F1: the 288 export leaves room in every pocket for the gear the game gives back", room_ok)
    o7c = os.path.join(root, "o7c")
    r7c = run("3ds-to-de", "--3ds", os.path.join(inp, "x3_s291_azahar_x4_reload_save"), "--record",
              os.path.join(inp, "x3_s288_export_3f.de_to_3ds.record.json"), "--current-de", s288, "--out", o7c)
    out7c = os.path.join(o7c, "save_0", "bfsgame00.sav")
    ok7c = r7c.returncode == 0 and os.path.exists(out7c)
    a7, n7 = (canon.from_de(rd(p), T)["shared"] for p in (out7c, os.path.join(inp, "de_s291_native.sav"))) \
        if ok7c else ({}, {})
    check("3DS game's save after the 288 reunion -> DE: party and every item = the native DE reunion",
          ok7c and a7["party"] == n7["party"] == [4, 6, 7, 1, 2, 5, 8] and "stored_gear" not in a7 and
          {x: sorted(map(str, map(canon.strip_order, v.values()))) for x, v in a7["inventory"].items()} ==
          {x: sorted(map(str, map(canon.strip_order, v.values()))) for x, v in n7["inventory"].items()},
          err=r7c.stderr[-400:])
    o7d = os.path.join(root, "o7d")
    r7d = run("3ds-to-de", "--3ds", os.path.join(inp, "x3_s291_azahar_x2_reunion_save"), "--record",
              os.path.join(inp, "x3_s288_export_3e_engine.de_to_3ds.record.json"), "--current-de", s288, "--out", o7d)
    check("F1: a save where the game skipped Shulk's and Reyn's return is refused with the names, nothing written",
          r7d.returncode == 2 and "Shulk, Reyn: back in the party" in (r7d.stdout + r7d.stderr) and
          not os.path.exists(o7d), out=(r7d.stdout + r7d.stderr)[-400:])
    # Phase 3E: stored equipment
    import shutil as _sh
    s269 = os.path.join(inp, "de_s269.sav")
    o8, o9 = os.path.join(root, "o8"), os.path.join(root, "o9")
    r8 = run("de-to-3ds", "--de", s269, "--template", x3t, "--out", o8, "--overflow", "sidecar")
    r9 = run("3ds-to-de", "--3ds", os.path.join(o8, "3ds", "monado01"), "--record",
             os.path.join(o8, "de_to_3ds.record.json"), "--current-de", s269, "--out", o9)
    out9 = os.path.join(o9, "save_0", "bfsgame00.sav")
    check("stored equipment: DE 269 (five away) -> 3DS -> DE unplayed is byte-identical",
          r8.returncode == 0 and r9.returncode == 0 and os.path.exists(out9) and rd(out9) == rd(s269),
          err=(r8.stderr + r9.stderr)[-400:])
    s156 = os.path.join(inp, "de_s156.sav")
    o10, o11 = os.path.join(root, "o10"), os.path.join(root, "o11")
    r10 = run("de-to-3ds", "--de", s156, "--template", x3t, "--out", o10, "--overflow", "sidecar")
    x2 = os.path.join(ROOT, "phase3e", "fixtures", "x3_s158_azahar_x2_game_save")
    r11 = run("3ds-to-de", "--3ds", x2, "--template", os.path.join(ROOT, "work", "template", "bfsgame00.sav"),
              "--out", o11)
    ok11 = r10.returncode == 0 and r11.returncode == 0
    sh11 = canon.from_de(rd(os.path.join(o11, "save_0", "bfsgame00.sav")), T)["shared"] if ok11 else {}
    sh158 = canon.from_de(rd(os.path.join(ROOT, "phase3c", "fixtures", "de_s158_monado_autosave_c1.sav")), T)["shared"]
    check("3DS game's reunion save (Shulk back with his gear and gems) -> DE: stored gear of the others = native DE 158",
          ok11 and sh11.get("party") == [1] and
          canon.jsonable(sh11.get("stored_gear")) == canon.jsonable(sh158.get("stored_gear")),
          err=(r10.stderr + r11.stderr)[-400:])
    # Phase 3G: skill-link row order (GitHub issue 1)
    tpl = os.path.join(inp, "de_template.sav")
    for slot in ("monado01", "monado02"):
        sw = os.path.join(inp, "issue1", slot)
        if not os.path.exists(sw):
            check(f"issue 1 ({slot}): input present", False)
            continue
        oa, ob = os.path.join(root, f"g_{slot}_de"), os.path.join(root, f"g_{slot}_back")
        ra = run("wii-to-de", "--wii", sw, "--template", tpl, "--out", oa)
        de_out = os.path.join(oa, "save_0", "bfsgame00.sav")
        oka = ra.returncode == 0 and os.path.exists(de_out)
        cw = link_fields(canon.from_wii(rd(sw), T)["shared"]["characters"])
        cd = link_fields(canon.from_de(rd(de_out), T)["shared"]["characters"]) if oka else None
        check(f"issue 1 ({slot}): Wii save with linked skills converts to the DE, every link kept (3F refused it)",
              oka and cd == cw and any(any(v) for c in cw.values() for v in c["links"].values()),
              out=(ra.stdout + ra.stderr)[-400:])
        rb = run("de-to-wii", "--de", de_out, "--sidecar", os.path.join(oa, "wii_to_de.sidecar.json"),
                 "--current-wii", sw, "--out", ob)
        check(f"issue 1 ({slot}): unchanged return to the Wii is byte-identical",
              oka and rb.returncode == 0 and os.path.exists(wii_out(ob)) and rd(wii_out(ob)) == rd(sw),
              err=rb.stderr[-400:])
        if slot == "monado02":
            sr = xs.wii_to_de(xs.WiiToDeRequest(wii=sw, out=os.path.join(root, "src_g_de"), template=tpl))
            check("issue 1: packaged DE output identical to the source engine",
                  oka and rd(sr.main_output) == rd(de_out))
    # Phase 3H: guest party (issue 1 slot 03, L-R)
    s3w = os.path.join(inp, "issue1", "monado03")
    o12, o12b = os.path.join(root, "g_monado03"), os.path.join(root, "g_monado03_back")
    r12 = run("wii-to-de", "--wii", s3w, "--template", tpl, "--out", o12)
    de12 = os.path.join(o12, "save_0", "bfsgame00.sav")
    ok12 = os.path.exists(s3w) and r12.returncode == 0 and os.path.exists(de12)
    d12 = de_save.decode_bytes(rd(de12)) if ok12 else {}
    check("issue 1 (monado03): party entry 42 (Alvis travelling with the party) converts to the DE, same members and "
          "guest list (3G refused it, L-R)",
          ok12 and (d12["story"], d12["party"], d12["guests"], d12["guest_count"]) == (170, [1, 2, 5, 4, 6], [42], 1),
          out=(r12.stdout + r12.stderr)[-400:])
    r12b = run("de-to-wii", "--de", de12, "--sidecar", os.path.join(o12, "wii_to_de.sidecar.json"),
               "--current-wii", s3w, "--out", o12b)
    check("issue 1 (monado03): unchanged return to the Wii is byte-identical",
          ok12 and r12b.returncode == 0 and os.path.exists(wii_out(o12b)) and rd(wii_out(o12b)) == rd(s3w),
          err=r12b.stderr[-400:])
    if ok12:
        sr3 = xs.wii_to_de(xs.WiiToDeRequest(wii=s3w, out=os.path.join(root, "src_g3_de"), template=tpl))
    check("issue 1 (monado03): packaged DE output identical to the source engine",
          ok12 and rd(sr3.main_output) == rd(de12))
    o16, o16b = os.path.join(root, "h_d2w232"), os.path.join(root, "h_d2w232_back")
    r16 = run("de-to-wii", "--de", s232, "--base", os.path.join(inp, "wii_s150"), "--out", o16, "--overflow",
              "sidecar")
    w16 = rd(wii_out(o16)) if r16.returncode == 0 and os.path.exists(wii_out(o16)) else b""
    import struct as _st
    check("DE 232 -> Wii: Alvis in the Wii guest words 9-11 and their THUM copy (2F-3G dropped him)",
          bool(w16) and de_save.guests(rd(s232)) == [42] and wii_save.guests(w16) == [42] and
          _st.unpack_from(">3I", w16, wii_save.THUM_GUESTS) == (42, 0, 0), err=r16.stderr[-400:])
    r16b = run("wii-to-de", "--wii", wii_out(o16), "--sidecar", os.path.join(o16, "de_to_wii.sidecar.json"),
               "--no-current-de", "--out", o16b)
    out16b = os.path.join(o16b, "save_0", "bfsgame00.sav")
    check("DE 232 -> Wii -> DE unchanged is byte-identical",
          bool(w16) and r16b.returncode == 0 and os.path.exists(out16b) and rd(out16b) == rd(s232),
          err=r16b.stderr[-400:])
    o17 = os.path.join(root, "h_chain232")
    r17 = run("wii-to-de", "--wii", os.path.join(inp, "chain232", "w_saved_by_wii_game"), "--sidecar",
              os.path.join(inp, "chain232", "de_to_wii.sidecar.json"), "--no-current-de", "--out", o17)
    out17 = os.path.join(o17, "save_0", "bfsgame00.sav")
    ok17 = r17.returncode == 0 and os.path.exists(out17)
    check("older export (2F, Alvis dropped on the Wii; the Wii game's save) returns to the DE with Alvis kept",
          wii_save.guests(rd(os.path.join(inp, "chain232", "w_saved_by_wii_game"))) == [] and ok17 and
          (de_save.guests(rd(out17)), de_save.guest_count(rd(out17))) == ([42], 1), err=r17.stderr[-400:])
    o13, o14 = os.path.join(root, "g_d2w291"), os.path.join(root, "g_d2w291_back")
    r13 = run("de-to-wii", "--de", s291, "--base", os.path.join(inp, "wii_s150"), "--out", o13, "--overflow",
              "sidecar")
    w13 = rd(wii_out(o13)) if r13.returncode == 0 and os.path.exists(wii_out(o13)) else b""
    l291 = link_fields(canon.from_de(rd(s291), T)["shared"]["characters"])
    check("DE 291 -> Wii: every linked skill in its own character's row, no row above the pair's affinity",
          bool(w13) and misplaced(w13) == [] and over_affinity(w13) == [] and
          link_fields(canon.from_wii(w13, T)["shared"]["characters"]) == l291, err=r13.stderr[-400:])
    r14 = run("wii-to-de", "--wii", wii_out(o13), "--template", tpl, "--out", o14)
    out14 = os.path.join(o14, "save_0", "bfsgame00.sav")
    check("DE 291 -> Wii -> DE: the same links come back",
          r14.returncode == 0 and os.path.exists(out14) and
          link_fields(canon.from_de(rd(out14), T)["shared"]["characters"]) == l291, err=r14.stderr[-400:])
    o15 = os.path.join(root, "g_legacy")
    r15 = run("wii-to-de", "--wii", os.path.join(inp, "wii_s291_game_save"), "--template", tpl, "--out", o15)
    out15 = os.path.join(o15, "save_0", "bfsgame00.sav")
    check("older export (3D engine, Wii game's save; rows in the old order) returns to the DE with the DE's links",
          misplaced(rd(os.path.join(inp, "wii_s291_game_save"))) != [] and r15.returncode == 0 and
          os.path.exists(out15) and link_fields(canon.from_de(rd(out15), T)["shared"]["characters"]) == l291,
          err=r15.stderr[-400:])
    # Phase 3I: fixes from the post-3H audit (phase3i/AUDIT_REPORT.md)
    import flagmap as _fm
    import struct as _st3

    def played(src_path, dst_path):
        """The Wii save after a session: money changed, so a return goes through the converter."""
        wb = bytearray(rd(src_path))
        mo = wii_save.ITEM + 0x120E8
        _st3.pack_into(">I", wb, mo, _st3.unpack_from(">I", wb, mo)[0] + 1000)
        os.makedirs(os.path.dirname(dst_path), exist_ok=True)
        with open(dst_path, "wb") as fh:
            fh.write(_x.fix_wii_checksums(bytes(wb)))
        return dst_path

    def mirror(b):
        return [_fm.de_get(b, 0x3550 + i) for i in range(0xC8)]

    def mirror_orphans(b):
        return [hex(0x3550 + i) for i in range(0xC8) if _fm.de_get(b, 0x3550 + i) and not _fm.de_get(b, 0x346C + i)]

    w150 = os.path.join(inp, "wii_s150")
    o20 = os.path.join(root, "i_w150_de")
    r20 = run("wii-to-de", "--wii", w150, "--template", tpl, "--out", o20)
    de20 = os.path.join(o20, "save_0", "bfsgame00.sav")
    ok20 = r20.returncode == 0 and os.path.exists(de20)
    check("3I finding 1: Wii 150 -> DE leaves no DE-only mirror flag without its carried partner (3H kept 0x35B8 "
          "from the template)", ok20 and mirror_orphans(rd(tpl)) == [] and mirror_orphans(rd(de20)) == [],
          err=r20.stderr[-400:])
    check("3I finding 2: Wii 150 -> DE: the award-130 counter is the DE template's, not the Wii's 0/1 value",
          ok20 and _fm.wii_get(rd(w150), 0xC2) == 1 and _fm.de_get(rd(de20), 0xC2) == _fm.de_get(rd(tpl), 0xC2))
    if ok20:
        sr20 = xs.wii_to_de(xs.WiiToDeRequest(wii=w150, out=os.path.join(root, "src_i_w150_de"), template=tpl))
    check("3I: packaged DE output identical to the source engine (Wii 150 -> DE)",
          ok20 and rd(sr20.main_output) == rd(de20))
    o21, o21b = os.path.join(root, "i_d156_wii"), os.path.join(root, "i_d156_back")
    r21 = run("de-to-wii", "--de", s156, "--base", w150, "--out", o21, "--overflow", "sidecar")
    ok21 = r21.returncode == 0 and os.path.exists(wii_out(o21))
    r21b = run("wii-to-de", "--wii", played(wii_out(o21), os.path.join(root, "i_d156_played", "monado01")),
               "--sidecar", os.path.join(o21, "de_to_wii.sidecar.json"), "--no-current-de", "--out", o21b) \
        if ok21 else None
    out21 = os.path.join(o21b, "save_0", "bfsgame00.sav")
    check("3I finding 1: the DE game's own 156 save (mirror flag 0x35B8 left by an earlier conversion) -> Wii -> "
          "played -> DE keeps the DE's own mirror flags",
          ok21 and r21b.returncode == 0 and os.path.exists(out21) and mirror_orphans(rd(s156)) == ["0x35b8"] and
          mirror(rd(out21)) == mirror(rd(s156)), err=(r21.stderr + (r21b.stderr if r21b else ""))[-400:])
    o22 = os.path.join(root, "i_d232_back")
    r22 = run("wii-to-de", "--wii", played(wii_out(o16), os.path.join(root, "i_d232_played", "monado01")),
              "--sidecar", os.path.join(o16, "de_to_wii.sidecar.json"), "--no-current-de", "--out", o22) \
        if w16 else None
    out22 = os.path.join(o22, "save_0", "bfsgame00.sav")
    check("3I finding 2: DE 232 -> Wii -> played -> DE keeps the DE's own award-130 counter (508; 3H wrote the "
          "Wii's 1)", bool(w16) and r22.returncode == 0 and os.path.exists(out22) and
          _fm.de_get(rd(s232), 0xC2) == 508 and _fm.de_get(rd(out22), 0xC2) == 508,
          err=(r22.stderr if r22 else "")[-400:])
    s269c, w291g = os.path.join(inp, "de_s269_census.sav"), os.path.join(inp, "wii_s291_game_save")
    o23 = os.path.join(root, "i_d269_w291")
    r23 = run("de-to-wii", "--de", s269c, "--base", w291g, "--out", o23, "--overflow", "sidecar")
    w23 = rd(wii_out(o23)) if r23.returncode == 0 and os.path.exists(wii_out(o23)) else b""
    pick = lambda chars: {k: (c["links"], c["link_unlock"]) for k, c in chars.items() if k in (1, 2, 4, 5, 6, 7)}  # noqa: E731
    check("3I finding 5: DE 269 onto a Wii 291 save written by a 3D-era export converts (3H refused it), every link "
          "and unlock as in the DE", bool(w23) and pick(canon.from_wii(w23, T)["shared"]["characters"]) ==
          pick(canon.from_de(rd(s269c), T)["shared"]["characters"]), out=(r23.stdout + r23.stderr)[-400:])
    if w23:
        sr23 = xs.de_to_wii_convert(xs.DeToWiiRequest(de=s269c, out=os.path.join(root, "src_i_d269_w291"),
                                                      base=w291g, overflow="sidecar"))
    check("3I: packaged Wii output identical to the source engine (DE 269 onto the 3D-era 291 save)",
          bool(w23) and rd(sr23.main_output) == w23)
    b24 = bytearray(rd(s288))
    L24 = de_save.layout(b24)
    _st3.pack_into("<12H", b24, L24["party"], *([4, 6, 7, 1] + [0] * 8))
    _st3.pack_into("<I", b24, L24["party"] + 0x18, 4)
    p24 = os.path.join(root, "i_unfinished", "bfsgame00.sav")
    os.makedirs(os.path.dirname(p24))
    with open(p24, "wb") as fh:
        fh.write(bytes(b24))
    o24 = os.path.join(root, "i_unfinished_out")
    r24 = run("de-to-wii", "--de", p24, "--base", w291g, "--out", o24, "--overflow", "sidecar")
    check("3I finding 6: a DE save with Shulk back in the party but his gear still stored (unfinished return) is "
          "refused with his name, nothing written", de_save.decode_bytes(rd(s288))["party"] == [4, 6, 7] and
          r24.returncode == 2 and "Shulk" in (r24.stdout + r24.stderr) and
          "stored-equipment" in (r24.stdout + r24.stderr) and not os.path.exists(o24),
          out=(r24.stdout + r24.stderr)[-400:])
    lic = ["LICENSE.txt", "NOTICE.txt"] + [os.path.join("LICENSES", f) for f in
                                           ("GPL-3.0.txt", "LGPL-3.0.txt", "OpenSSL-Apache-2.0.txt",
                                            "Python-3.14.5-LICENSE.txt", "Qt-third-party.txt")]
    check("license files in the portable folder (MIT + third-party texts, as 3F-rc1.1)",
          all(os.path.isfile(os.path.join(app, f)) for f in lic) and
          "3I-rc1" in open(os.path.join(app, "NOTICE.txt"), encoding="utf-8").read())
    smoke = os.path.join(root, "smoke.json")
    r = subprocess.run([os.path.join(app, "XCSaveConverter.exe"), "--smoke", smoke], cwd=root, env=P.clean_env(),
                       capture_output=True, text=True, timeout=300)
    si = json.load(open(smoke)) if os.path.exists(smoke) else {}
    pv = subprocess.run(["powershell", "-NoProfile", "-Command",
                         f"(Get-Item '{os.path.join(app, 'XCSaveConverter.exe')}').VersionInfo.ProductVersion"],
                        capture_output=True, text=True).stdout.strip()
    check("window starts without Python (frozen); program version 3I-rc1",
          r.returncode == 0 and si.get("frozen") and si.get("visible") and pv == "3I-rc1", smoke=si, version=pv)
    check("inputs unchanged", P.tree(inp) == inputs_before)
    check("portable folder unchanged by running it", P.tree(app) == app_before)
    res["passed"] = sum(c["ok"] for c in res["checks"])
    res["total"] = len(res["checks"])
    res["seconds"] = round(time.time() - t0)
    json.dump(res, open(result_path, "w"), indent=1)
    print(f"{res['passed']}/{res['total']} passed in {res['seconds']} s")
    return 0 if res["passed"] == res["total"] else 1


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.exit(main(*sys.argv[1:]))
