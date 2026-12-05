"""Phase 3G setup (idempotent): phase3g/gui = copy of phase3f/gui with 3G-rc1 stamps; engine version stamps (sidecar,
xc3dservice, xcsync) and the 2G service test that pins CONVERTER_VERSION; phase3g/tests_gui + tests_gui_3a = the 3F
GUI test suites pointed at phase3g/gui. No layout or message change in the GUI.
Usage: python phase3g/scripts/make_3g.py"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
P3G = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3G)
P3F = os.path.join(ROOT, "phase3f")
G = os.path.join(P3G, "gui")


def sub(p, pairs):
    s = open(p, encoding="utf-8").read()
    for a, b in pairs:
        if b in s:
            continue
        assert a in s, (p, a)
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)


def copy_tree(src, dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "build", "dist", "*.pyc"))


# --- GUI copy ---------------------------------------------------------------------------------------------------------
copy_tree(os.path.join(P3F, "gui"), G)
sub(os.path.join(G, "xcgui", "__init__.py"), [('APP_VERSION = "3F-rc1"', 'APP_VERSION = "3G-rc1"')])
sub(os.path.join(G, "version_info.txt"), [
    ("filevers=(0, 9, 5, 0), prodvers=(0, 9, 5, 0)", "filevers=(0, 9, 6, 0), prodvers=(0, 9, 6, 0)"),
    ("Sync Hub 3F-rc1", "Sync Hub 3G-rc1"), ("'FileVersion', '3F-rc1'", "'FileVersion', '3G-rc1'"),
    ("'ProductVersion', '3F-rc1'", "'ProductVersion', '3G-rc1'")])
sub(os.path.join(G, "xcsaveconverter.spec"), [
    ("# PyInstaller spec (Phase 3F; layout unchanged from 3B)", "# PyInstaller spec (Phase 3G; layout unchanged from 3B)"),
    ("3E stored equipment, 3F Fiora-8 stored gear", "3E stored equipment, 3F Fiora-8 stored gear, 3G skill-link order"),
    ("phase3f\\gui\\xcsaveconverter.spec", "phase3g\\gui\\xcsaveconverter.spec"),
    ("# folder of this spec file (phase3f/gui)", "# folder of this spec file (phase3g/gui)"),
    ("# engine (2H + 3C items + 3D character 8 + 3E stored gear + 3F Fiora-8 / F1)",
     "# engine (2H + 3C items + 3D character 8 + 3E stored gear + 3F Fiora-8 / F1 + 3G link order)")])

# --- engine version stamps --------------------------------------------------------------------------------------------
sub(os.path.join(ROOT, "tools", "sidecar.py"), [(
    'CONVERTER_VERSION = "3F-rc1"   # 3F: Fiora-8 stored gear, F1 reunion room;',
    'CONVERTER_VERSION = "3G-rc1"   # 3G: skill-link row order (G1), Fiora-8 mirrored ids (G2); 3F: Fiora-8 stored gear, F1 reunion room;')])
sub(os.path.join(ROOT, "phase3a", "src", "xc3dservice.py"), [(
    'CONVERTER_VERSION = "3F-rc1"   # 3E-rc1,', 'CONVERTER_VERSION = "3G-rc1"   # 3F-rc1, 3E-rc1,')])
sub(os.path.join(ROOT, "phase3b", "src", "xcsync", "__init__.py"), [('APP_VERSION = "3F-rc1"', 'APP_VERSION = "3G-rc1"')])
sub(os.path.join(ROOT, "tests", "test_phase2g_service.py"), [(
    'self.assertEqual(scmod.CONVERTER_VERSION, "3F-rc1")', 'self.assertEqual(scmod.CONVERTER_VERSION, "3G-rc1")')])


# --- GUI tests pointed at phase3g/gui ---------------------------------------------------------------------------------
def gen(src, dst, pairs):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(dst)
    for f in sorted(os.listdir(src)):
        if not f.endswith(".py"):
            continue
        s = open(os.path.join(src, f), encoding="utf-8").read()
        for a, b in pairs:
            s = s.replace(a, b)
        open(os.path.join(dst, f), "w", encoding="utf-8").write(s)


gen(os.path.join(P3F, "tests_gui"), os.path.join(P3G, "tests_gui"), [
    ("run against the Phase 3F GUI (phase3f/gui)", "run against the Phase 3G GUI (phase3g/gui)"),
    ("..))   # = phase3e", "..))   # = phase3g"),
])
gen(os.path.join(P3F, "tests_gui_3a"), os.path.join(P3G, "tests_gui_3a"), [
    ("run against the Phase 3F GUI (phase3f/gui)", "run against the Phase 3G GUI (phase3g/gui)"),
    ('os.path.join(ROOT, "phase3f", "gui")', 'os.path.join(ROOT, "phase3g", "gui")'),
    ('WORK = os.path.join(ROOT, "phase3f", "work", "tests_gui_3a")', 'WORK = os.path.join(ROOT, "phase3g", "work", "tests_gui_3a")'),
    ('== "XC Save Converter 3F-rc1"   # 3B..3F: version bump only', '== "XC Save Converter 3G-rc1"   # 3B..3G: version bump only'),
])
print("ok")
