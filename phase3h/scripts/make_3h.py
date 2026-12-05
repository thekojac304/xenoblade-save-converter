"""Phase 3H setup (idempotent): phase3h/gui = copy of phase3g/gui with 3H-rc1 stamps; engine version stamps (sidecar,
xc3dservice, xcsync) and the 2G service test that pins CONVERTER_VERSION; phase3h/tests_gui + tests_gui_3a = the 3G
GUI test suites pointed at phase3h/gui. No layout or message change in the GUI.
Usage: python phase3h/scripts/make_3h.py"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
P3H = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3H)
P3G = os.path.join(ROOT, "phase3g")
G = os.path.join(P3H, "gui")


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
copy_tree(os.path.join(P3G, "gui"), G)
sub(os.path.join(G, "xcgui", "__init__.py"), [('APP_VERSION = "3G-rc1"', 'APP_VERSION = "3H-rc1"')])
sub(os.path.join(G, "version_info.txt"), [
    ("filevers=(0, 9, 6, 0), prodvers=(0, 9, 6, 0)", "filevers=(0, 9, 7, 0), prodvers=(0, 9, 7, 0)"),
    ("Sync Hub 3G-rc1", "Sync Hub 3H-rc1"), ("'FileVersion', '3G-rc1'", "'FileVersion', '3H-rc1'"),
    ("'ProductVersion', '3G-rc1'", "'ProductVersion', '3H-rc1'")])
sub(os.path.join(G, "xcsaveconverter.spec"), [
    ("# PyInstaller spec (Phase 3G; layout unchanged from 3B)", "# PyInstaller spec (Phase 3H; layout unchanged from 3B)"),
    ("3F Fiora-8 stored gear, 3G skill-link order", "3F Fiora-8 stored gear, 3G skill-link order, 3H guest party"),
    ("phase3g\\gui\\xcsaveconverter.spec", "phase3h\\gui\\xcsaveconverter.spec"),
    ("# folder of this spec file (phase3g/gui)", "# folder of this spec file (phase3h/gui)"),
    ("# engine (2H + 3C items + 3D character 8 + 3E stored gear + 3F Fiora-8 / F1 + 3G link order)",
     "# engine (2H + 3C items + 3D character 8 + 3E stored gear + 3F Fiora-8 / F1 + 3G link order + 3H guests)")])

# --- engine version stamps --------------------------------------------------------------------------------------------
sub(os.path.join(ROOT, "tools", "sidecar.py"), [(
    'CONVERTER_VERSION = "3G-rc1"   # 3G: skill-link row order (G1),',
    'CONVERTER_VERSION = "3H-rc1"   # 3H: guest party (Wii party words 9-11, L-R); 3G: skill-link row order (G1),')])
sub(os.path.join(ROOT, "phase3a", "src", "xc3dservice.py"), [(
    'CONVERTER_VERSION = "3G-rc1"   # 3F-rc1,', 'CONVERTER_VERSION = "3H-rc1"   # 3G-rc1, 3F-rc1,')])
sub(os.path.join(ROOT, "phase3b", "src", "xcsync", "__init__.py"), [('APP_VERSION = "3G-rc1"', 'APP_VERSION = "3H-rc1"')])
sub(os.path.join(ROOT, "tests", "test_phase2g_service.py"), [(
    'self.assertEqual(scmod.CONVERTER_VERSION, "3G-rc1")', 'self.assertEqual(scmod.CONVERTER_VERSION, "3H-rc1")')])


# --- GUI tests pointed at phase3h/gui ---------------------------------------------------------------------------------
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


gen(os.path.join(P3G, "tests_gui"), os.path.join(P3H, "tests_gui"), [
    ("run against the Phase 3G GUI (phase3g/gui)", "run against the Phase 3H GUI (phase3h/gui)"),
    ("..))   # = phase3g", "..))   # = phase3h"),
])
gen(os.path.join(P3G, "tests_gui_3a"), os.path.join(P3H, "tests_gui_3a"), [
    ("run against the Phase 3G GUI (phase3g/gui)", "run against the Phase 3H GUI (phase3h/gui)"),
    ('os.path.join(ROOT, "phase3g", "gui")', 'os.path.join(ROOT, "phase3h", "gui")'),
    ('WORK = os.path.join(ROOT, "phase3g", "work", "tests_gui_3a")', 'WORK = os.path.join(ROOT, "phase3h", "work", "tests_gui_3a")'),
    ('== "XC Save Converter 3G-rc1"   # 3B..3G: version bump only', '== "XC Save Converter 3H-rc1"   # 3B..3H: version bump only'),
])
print("ok")
