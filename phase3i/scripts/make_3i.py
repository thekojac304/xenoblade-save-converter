"""Phase 3I setup (idempotent): phase3i/gui = copy of phase3h/gui with 3I-rc1 stamps; engine version stamps (sidecar,
xc3dservice, xcsync) and the 2G service test that pins CONVERTER_VERSION; phase3i/tests_gui + tests_gui_3a = the 3H
GUI test suites pointed at phase3i/gui. No layout or message change in the GUI. Run patch_tests_for_3i.py afterwards
(it updates the 3I copy of test_phase2h_gui.py).
Usage: python phase3i/scripts/make_3i.py"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
P3I = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3I)
P3H = os.path.join(ROOT, "phase3h")
G = os.path.join(P3I, "gui")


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
copy_tree(os.path.join(P3H, "gui"), G)
sub(os.path.join(G, "xcgui", "__init__.py"), [('APP_VERSION = "3H-rc1"', 'APP_VERSION = "3I-rc1"')])
sub(os.path.join(G, "version_info.txt"), [
    ("filevers=(0, 9, 7, 0), prodvers=(0, 9, 7, 0)", "filevers=(0, 9, 8, 0), prodvers=(0, 9, 8, 0)"),
    ("Sync Hub 3H-rc1", "Sync Hub 3I-rc1"), ("'FileVersion', '3H-rc1'", "'FileVersion', '3I-rc1'"),
    ("'ProductVersion', '3H-rc1'", "'ProductVersion', '3I-rc1'")])
sub(os.path.join(G, "xcsaveconverter.spec"), [
    ("# PyInstaller spec (Phase 3H; layout unchanged from 3B)", "# PyInstaller spec (Phase 3I; layout unchanged from 3B)"),
    ("3G skill-link order, 3H guest party", "3G skill-link order, 3H guest party, 3I audit fixes"),
    ("phase3h\\gui\\xcsaveconverter.spec", "phase3i\\gui\\xcsaveconverter.spec"),
    ("# folder of this spec file (phase3h/gui)", "# folder of this spec file (phase3i/gui)"),
    ("+ 3G link order + 3H guests)", "+ 3G link order + 3H guests + 3I audit fixes)")])

# --- engine version stamps --------------------------------------------------------------------------------------------
sub(os.path.join(ROOT, "tools", "sidecar.py"), [(
    'CONVERTER_VERSION = "3H-rc1"   # 3H: guest party (Wii party words 9-11, L-R);',
    'CONVERTER_VERSION = "3I-rc1"   # 3I: post-3H audit fixes (mirror flags, award counters, base link-row era, DE '
    'unfinished return); 3H: guest party (Wii party words 9-11, L-R);')])
sub(os.path.join(ROOT, "phase3a", "src", "xc3dservice.py"), [(
    'CONVERTER_VERSION = "3H-rc1"   # 3G-rc1, 3F-rc1,', 'CONVERTER_VERSION = "3I-rc1"   # 3H-rc1, 3G-rc1, 3F-rc1,')])
sub(os.path.join(ROOT, "phase3b", "src", "xcsync", "__init__.py"), [('APP_VERSION = "3H-rc1"', 'APP_VERSION = "3I-rc1"')])
sub(os.path.join(ROOT, "tests", "test_phase2g_service.py"), [(
    'self.assertEqual(scmod.CONVERTER_VERSION, "3H-rc1")', 'self.assertEqual(scmod.CONVERTER_VERSION, "3I-rc1")')])


# --- GUI tests pointed at phase3i/gui ---------------------------------------------------------------------------------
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


gen(os.path.join(P3H, "tests_gui"), os.path.join(P3I, "tests_gui"), [
    ("run against the Phase 3H GUI (phase3h/gui)", "run against the Phase 3I GUI (phase3i/gui)"),
])
gen(os.path.join(P3H, "tests_gui_3a"), os.path.join(P3I, "tests_gui_3a"), [
    ("run against the Phase 3H GUI (phase3h/gui)", "run against the Phase 3I GUI (phase3i/gui)"),
    ('os.path.join(ROOT, "phase3h", "gui")', 'os.path.join(ROOT, "phase3i", "gui")'),
    ('WORK = os.path.join(ROOT, "phase3h", "work", "tests_gui_3a")', 'WORK = os.path.join(ROOT, "phase3i", "work", "tests_gui_3a")'),
    ('== "XC Save Converter 3H-rc1"   # 3B..3H: version bump only', '== "XC Save Converter 3I-rc1"   # 3B..3I: version bump only'),
])
print("ok")
