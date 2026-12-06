"""Assemble release_candidate_3I/ (Phase 3I). Copies only; never touches game folders or earlier releases.

release_candidate_3I/
  XCSaveConverter/   portable Windows x64 application: XCSaveConverter.exe (Sync Hub + converter), xcconv.exe,
                     xcsync.exe, LICENSE.txt, NOTICE.txt, LICENSES/ (third-party license texts, same as 3G-rc1:
                     same Python, OpenSSL, Qt/PySide6 as 3G/3H). Distributable: no game data, no saves, no game executables
  source/            tools/ (engine: 3H + the 3I fixes from the post-3H audit: DE mirror flags, award counters,
                     base link-row era, DE unfinished return), phase3a/src, phase3b/src (xcsync), phase3i/gui (3I-rc1),
                     tests (2H, 3A-3I, GUI), build spec and scripts - laid out like the research folder (no game tables)
  validation/        test logs, audit logs, parity with 3H, package tests, protected manifests
  *.md               Phase 3I summary and audit report + the 3H/3G/3F/3E/3D/3C/3B/3A reports and guides
  docs_3H/           the 3H versions of the documents 3I changed
  SHA256SUMS.txt
Usage: python phase3i/scripts/build_rc_3i.py <PyInstaller dist folder XCSaveConverter>
       python phase3i/scripts/build_rc_3i.py --app-only <dist folder> <new folder>   (the portable folder only,
       for the package tests; the release candidate's XCSaveConverter/ is assembled the same way)
"""
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
P3I = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3I)
P3H = os.path.join(ROOT, "phase3h")
P3G = os.path.join(ROOT, "phase3g")
P3F = os.path.join(ROOT, "phase3f")
P3E = os.path.join(ROOT, "phase3e")
P3D = os.path.join(ROOT, "phase3d")
P3C = os.path.join(ROOT, "phase3c")
P3B = os.path.join(ROOT, "phase3b")
P3 = os.path.join(ROOT, "phase3a")
RC = os.path.join(ROOT, "release_candidate_3I")
LIC = os.path.join(P3G, "docs", "package_licenses", "LICENSES")
CODE = ["xcconv.py", "xcservice.py", "convert.py", "de_to_wii.py", "canon.py", "sidecar.py", "reimport.py", "safeio.py",
        "wii_save.py", "de_save.py", "flagmap.py", "flag_transplant_eval.py", "phase2c.py", "quest_counters.py",
        "achievements.py", "minimap.py", "paths.py", "bdat.py", "dump_bdat.py", "itemcorr.py", "stored_gear.py",
        "monado_harness.py", "dolphin_harness.py", "route.py", "droute.py"]
SRC3 = ["qlz.py", "xc3d.py", "xc3dstats.py", "xc3dservice.py", "xcservice3.py", "xcconv3.py",
        "azahar_harness.py", "seq.py", "arm.py", "ctr.py"]
SPECS = ["wii_to_de_rules.json", "wii_layout.json", "de_v10_layout.json", "wii_award_tiers.json"]
SCRIPTS = ["protect3b.py", "package_test_3b.py", "build_rc_3b.py", "patch_gui3b.py", "make_tests_gui_3a.py",
           "erun3b.py", "az3b.py", "acceptance.py", "smoke.py"]
SCRIPTS3D = ["protect3d.py", "build_rc_3d.py", "make_build_rc_3d.py", "erun3d.py", "az3d.py", "package_test_3d.py",
             "make_tests_gui_3d.py", "patch_gui3d.py", "stash.py", "stash_scan.py", "wdiff.py", "ccmp.py",
             "itemset.py", "wii_callers.py", "bisect3ds.py", "fp_check.py", "a_char38.py", "mkstory.py",
             "mkdroute.py", "runs_summary.py"]
SCRIPTS3C = ["protect3c.py", "build_rc_3c.py", "erun3c.py", "az3c.py", "baseline3b.py", "e_parity_3b.py",
             "mkstory.py", "b_checkpoint.py", "d_flagsites.py", "a1_item_bytes.py", "a1_roundtrip_loss.py",
             "a1_exe_scan.py", "a1_fav_scan.py", "a1_slot_motion.py", "a1_age_behaviour.py", "a1_named.py",
             "package_test_3c.py"]
DOCS = ["PHASE3I_SUMMARY.md", "PHASE3H_SUMMARY.md", "PHASE3G_SUMMARY.md", "THIRD_PARTY_NOTICES.md",
        "PHASE3F_SUMMARY.md", "XC_PHASE3F_REPORT.md", "FIORA_REUNION_ANALYSIS.md", "FIORA_REUNION_GAMEPLAY_TESTS.md",
        "SYNC_HUB_REGRESSION.md",
        "PHASE3E_SUMMARY.md", "XC_PHASE3E_REPORT.md", "STORED_EQUIPMENT_MAPPING.md", "REUNION_VALIDATION.md",
        "PHASE3D_SUMMARY.md", "XC_PHASE3D_REPORT.md", "CHARACTER_STATE_MATRIX.md", "STORY_TRANSITION_RESULTS.md",
        "THREE_PLATFORM_REGRESSION.md", "PHASE3C_SUMMARY.md", "XC_PHASE3C_REPORT.md", "DE_METADATA_FIDELITY.md", "STORY_PROGRESSION_TESTS.md",
        "GAMEPLAY_COMPATIBILITY_MATRIX.md", "REGRESSION_RESULTS.md", "PHASE3B_SUMMARY.md", "XC_SYNC_HUB_PHASE3B.md", "SYNC_HUB_USER_GUIDE.md", "SYNC_TEST_RESULTS.md",
        "SYNC_HISTORY_DESIGN.md", "SYNC_KNOWN_LIMITATIONS.md", "RELEASE_READINESS.md",
        "XC_THREE_WAY_PHASE3A.md", "THREE_WAY_COMPATIBILITY.md", "SIDECAR_V3_DESIGN.md", "GUI_USER_GUIDE.md",
        "KNOWN_LIMITATIONS.md", "XC_WII_TO_DE_PHASE2C.md"]
DOCS_APP = ["SYNC_HUB_USER_GUIDE.md", "SYNC_KNOWN_LIMITATIONS.md", "GUI_USER_GUIDE.md", "KNOWN_LIMITATIONS.md",
            "PHASE3I_SUMMARY.md", "PHASE3H_SUMMARY.md", "STORED_EQUIPMENT_MAPPING.md", "CHARACTER_STATE_MATRIX.md"]
NOTICE = """XC Save Converter 3I-rc1 (with Xenoblade Sync Hub) - notices

License: MIT (LICENSE.txt), Copyright (c) 2026 thekojac304, for the converter's own code and documentation.
Source: https://github.com/thekojac304/xenoblade-save-converter (tag 3I-rc1).

Third-party software in this folder (unmodified, runtime only), license texts in LICENSES\\:
  * Python 3.14.5 runtime and standard library, including bzip2, libffi, Zstandard and xz
    - PSF License and bundled licenses: LICENSES\\Python-3.14.5-LICENSE.txt
  * OpenSSL 3.0.20 (libcrypto-3.dll, libssl-3.dll) - Apache License 2.0: LICENSES\\OpenSSL-Apache-2.0.txt
  * Qt for Python (PySide6, Shiboken6) 6.12.0 and Qt 6.12.0 - GNU LGPL v3: LICENSES\\LGPL-3.0.txt with
    LICENSES\\GPL-3.0.txt; Qt's own third-party code: LICENSES\\Qt-third-party.txt
    The Qt/PySide6 libraries are dynamically linked separate files in _internal\\ and can be replaced. The
    application's complete source is public, so it can also be rebuilt against a modified Qt. Sources:
    https://download.qt.io/official_releases/qt/6.12/6.12.0/ and https://download.qt.io/official_releases/QtForPython/
    A copy of these sources can also be requested through the project's GitHub repository.
  * Microsoft Visual C++ / Universal C runtime DLLs - Microsoft distributable code.
  * PyInstaller bootloader - GPL 2.0 with the bootloader exception (allows distributing the bundled program
    under its own license).

Formats implemented from public descriptions, no third-party code: QuickLZ 1.5 level-3 block format (qlz.py,
an independent implementation); DE save offsets from hashcade/xbde-save-editor documentation and hanyu1774
PartyMember.cs (cited in tools/de_save.py), re-verified. Syncthing is not bundled or controlled.

Not included, by design: game executables, ROMs, disc images, keys, BDAT tables or other game data, and any
save file. On first start the application asks for the user's own tables (made from the user's own game files).

Xenoblade Chronicles is a trademark of Nintendo and Monolith Soft. This project isn't affiliated with them.
"""
README_FIRST = """XC Save Converter 3I-rc1 - Xenoblade Sync Hub + converter (Wii, Definitive Edition, Xenoblade 3D)

Start XCSaveConverter.exe. No installation and no Python needed. Keep this whole folder together.
Sync Hub tab: read SYNC_HUB_USER_GUIDE.md first (setup ~10 minutes; then Open -> Sync All -> Close).
Convert one save tab: the converter (GUI_USER_GUIDE.md). What changed in 3I: PHASE3I_SUMMARY.md
(fixes from an audit of the whole save: DE-only story flags and the DE's own award counters are kept right, a DE save
before Fiora's return exports onto a later Wii/3DS save written by an older converter, and an unfinished DE story
return is refused instead of losing gear). What changed in 3H: PHASE3H_SUMMARY.md (guests such as Alvis).
SYNC_KNOWN_LIMITATIONS.md and KNOWN_LIMITATIONS.md list what is not supported. Real New 3DS and Android devices are
untested.

The program never writes into a game, emulator, SD-card or save folder and never installs saves: the Sync Hub puts
new saves into per-device ready folders inside the Sync Hub folder you choose; you copy them into the game.
xcsync.exe is the Sync Hub for the command line, xcconv.exe the converter (both: --help).
License: MIT (LICENSE.txt); third-party notices: NOTICE.txt and LICENSES\\.
"""


def cp(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)


def cptree(src, dst, exts=(".py", ".txt", ".spec", ".md", ".dsl", ".json")):
    for r, ds, fs in os.walk(src):
        ds[:] = [d for d in ds if d != "__pycache__"]
        for f in fs:
            if f.endswith(exts):
                cp(os.path.join(r, f), os.path.join(dst, os.path.relpath(os.path.join(r, f), src)))


def assemble_app(dist, app):
    """The portable folder as shipped: the PyInstaller build + guides, README_FIRST, NOTICE, LICENSE, LICENSES."""
    if os.path.exists(app):
        raise SystemExit(f"{app} exists; not replacing it")
    for f in ("XCSaveConverter.exe", "xcconv.exe", "xcsync.exe"):
        if not os.path.isfile(os.path.join(dist, f)):
            raise SystemExit(f"{dist} is not a 3I PyInstaller build ({f} missing)")
    shutil.copytree(dist, app)
    for f in DOCS_APP:
        cp(os.path.join(ROOT, f), os.path.join(app, f))
    with open(os.path.join(app, "README_FIRST.txt"), "w", encoding="utf-8") as fh:
        fh.write(README_FIRST)
    with open(os.path.join(app, "NOTICE.txt"), "w", encoding="utf-8") as fh:
        fh.write(NOTICE)
    cp(os.path.join(ROOT, "LICENSE"), os.path.join(app, "LICENSE.txt"))
    for f in sorted(os.listdir(LIC)):
        cp(os.path.join(LIC, f), os.path.join(app, "LICENSES", f))


def main(dist):
    if os.path.exists(RC):
        raise SystemExit(f"{RC} exists; it is generated - move it away first")
    assemble_app(dist, os.path.join(RC, "XCSaveConverter"))
    src = os.path.join(RC, "source")
    for f in CODE:
        cp(os.path.join(ROOT, "tools", f), os.path.join(src, "tools", f))
    for f in SRC3:
        cp(os.path.join(P3, "src", f), os.path.join(src, "phase3a", "src", f))
    for f in SPECS:
        cp(os.path.join(ROOT, "specs", f), os.path.join(src, "specs", f))
    cp(os.path.join(P3, "specs", "xc3d_layout.json"), os.path.join(src, "phase3a", "specs", "xc3d_layout.json"))
    cptree(os.path.join(P3B, "src"), os.path.join(src, "phase3b", "src"))
    cptree(os.path.join(P3I, "gui"), os.path.join(src, "phase3i", "gui"))
    for d in ("tests", "tests_gui", "tests_gui_3a"):
        cptree(os.path.join(P3I, d), os.path.join(src, "phase3i", d), exts=(".py",))
    cptree(os.path.join(P3H, "tests"), os.path.join(src, "phase3h", "tests"), exts=(".py",))
    for f in sorted(os.listdir(os.path.join(P3H, "scripts"))):
        if f.endswith((".py", ".sh")):
            cp(os.path.join(P3H, "scripts", f), os.path.join(src, "phase3h", "scripts", f))
    cptree(os.path.join(P3G, "tests"), os.path.join(src, "phase3g", "tests"), exts=(".py",))
    for f in sorted(os.listdir(os.path.join(P3G, "scripts"))):
        if f.endswith((".py", ".sh")):
            cp(os.path.join(P3G, "scripts", f), os.path.join(src, "phase3g", "scripts", f))
    cptree(os.path.join(P3F, "tests"), os.path.join(src, "phase3f", "tests"), exts=(".py",))
    for f in sorted(os.listdir(os.path.join(P3F, "scripts"))):
        if f.endswith((".py", ".sh")):
            cp(os.path.join(P3F, "scripts", f), os.path.join(src, "phase3f", "scripts", f))
    cptree(os.path.join(P3E, "tests"), os.path.join(src, "phase3e", "tests"), exts=(".py",))
    cptree(os.path.join(P3D, "tests"), os.path.join(src, "phase3d", "tests"), exts=(".py",))
    for f in SCRIPTS3D:
        if os.path.exists(os.path.join(P3D, "scripts", f)):
            cp(os.path.join(P3D, "scripts", f), os.path.join(src, "phase3d", "scripts", f))
    for f in sorted(os.listdir(HERE)):
        if f.endswith((".py", ".sh")):
            cp(os.path.join(HERE, f), os.path.join(src, "phase3i", "scripts", f))
    for f in sorted(os.listdir(os.path.join(P3E, "scripts"))):
        if f.endswith((".py", ".sh")):
            cp(os.path.join(P3E, "scripts", f), os.path.join(src, "phase3e", "scripts", f))
    cptree(os.path.join(P3C, "tests"), os.path.join(src, "phase3c", "tests"), exts=(".py",))
    for f in SCRIPTS3C:
        if os.path.exists(os.path.join(P3C, "scripts", f)):
            cp(os.path.join(P3C, "scripts", f), os.path.join(src, "phase3c", "scripts", f))
    for d in ("tests", "tests_gui", "tests_gui_3a", "routes_dsl"):
        s = os.path.join(P3B, d) if d != "routes_dsl" else os.path.join(P3B, "runs", "routes_dsl")
        cptree(s, os.path.join(src, "phase3b", d), exts=(".py", ".txt", ".dsl"))
    for f in SCRIPTS:
        cp(os.path.join(P3B, "scripts", f), os.path.join(src, "phase3b", "scripts", f))
    for d, dst in (("tests", "tests"), (os.path.join("phase3a", "tests"), os.path.join("phase3a", "tests")),
                   (os.path.join("phase3a", "tests_gui"), os.path.join("phase3a", "tests_gui"))):
        for f in sorted(os.listdir(os.path.join(ROOT, d))):
            if f.endswith(".py"):
                cp(os.path.join(ROOT, d, f), os.path.join(src, dst, f))
    open(os.path.join(src, "NOTICE.txt"), "w", encoding="utf-8").write(NOTICE)
    cp(os.path.join(ROOT, "LICENSE"), os.path.join(src, "LICENSE"))
    open(os.path.join(src, "README_SOURCE.txt"), "w", encoding="utf-8").write(
        "Same layout as the research folder. GUI: python phase3i/gui/xcconv_gui.py; Sync Hub CLI: python "
        "phase3b/src/xcsync_cli.py --help; converter CLI: python phase3a/src/xcconv3.py --help. Tests need the "
        "owner's own saves and fixtures (not included).\n")
    val = os.path.join(RC, "validation")
    cptree(os.path.join(P3I, "logs"), os.path.join(val, "logs"), exts=("",))     # every log, sub-folders included
    for f in ("package_test_3i.json", "package_test_3b.json", "package_test_3a.json", "parity_3h.json"):
        if os.path.exists(os.path.join(P3I, "work", f)):
            cp(os.path.join(P3I, "work", f), os.path.join(val, f))
    runs = {}
    for kind, fname in (("azahar", "result.json"), ("monado", "run_manifest.json"), ("dolphin", "run_manifest.json")):
        d = os.path.join(P3I, "runs", kind)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name, fname)
            if os.path.exists(p):
                runs[f"{kind}/{name}"] = json.load(open(p))
            shots = os.path.join(d, name, "shots")
            if os.path.isdir(shots):
                for f in sorted(os.listdir(shots)):
                    cp(os.path.join(shots, f), os.path.join(val, "emulator_shots", kind, name, f))
    dsh = os.path.join(P3I, "runs", "dolphin")
    if os.path.isdir(dsh):
        for name in os.listdir(dsh):
            for r, _, fs in os.walk(os.path.join(dsh, name, "user", "ScreenShots")):
                for f in fs:
                    cp(os.path.join(r, f), os.path.join(val, "emulator_shots", "dolphin", name, f))
    json.dump(runs, open(os.path.join(val, "emulator_runs.json"), "w", encoding="utf-8"), indent=1, default=str)
    for f in sorted(os.listdir(os.path.join(P3I, "manifests"))):
        if f == "protected_start.json" or f.startswith(("protected_after_", "protected_final")):
            cp(os.path.join(P3I, "manifests", f), os.path.join(val, "manifests", f))
    for f in DOCS:
        cp(os.path.join(ROOT, f), os.path.join(RC, f))
    cp(os.path.join(P3I, "AUDIT_REPORT.md"), os.path.join(RC, "PHASE3I_AUDIT_REPORT.md"))
    for f in os.listdir(os.path.join(P3I, "docs", "previous_3H")):
        cp(os.path.join(P3I, "docs", "previous_3H", f), os.path.join(RC, "docs_3H", f))
    sums = []
    for r, _, fs in os.walk(RC):
        for f in sorted(fs):
            p = os.path.join(r, f)
            with open(p, "rb") as fh:
                sums.append((hashlib.sha256(fh.read()).hexdigest(), os.path.relpath(p, RC).replace("\\", "/")))
    with open(os.path.join(RC, "SHA256SUMS.txt"), "w", newline="\n") as f:
        f.write("".join(f"{h} *{p}\n" for h, p in sorted(sums, key=lambda x: x[1])))
    print(f"{len(sums)} files in {RC}")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--app-only":     # staging folder for the package tests
        assemble_app(sys.argv[2], sys.argv[3])
        sys.exit(0)
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
