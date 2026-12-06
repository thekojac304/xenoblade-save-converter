"""Phase 3I: earlier tests whose inputs or expectations assumed the 3H behaviour. Every other assertion is kept; the
3H versions are kept in phase3i/docs/previous_tests_3H. Idempotent.

  * 2D baseline hash (1 test): the Wii -> DE output of monado01 onto the default template differs from 3H-rc1 in two
    bytes, one DE-only mirror flag (finding 1) and one held award counter (finding 2). 3H gives the old hash
    (phase3i/scripts/old_test_diffs.py).
  * 2G CLI vs frozen 2F-rc1 (1 test): the same two kinds of bytes differ in the Wii -> DE job. The save is now compared
    byte for byte outside the 3I-fix bytes; the manifest and the sidecar are compared without what follows from the
    save's bytes (its hash, the session id, the snapshot) and without the mirror flags 2F-3H kept from the template.
    The DE -> Wii job is still compared in full.
  * 3B acceptance replay (1 test): generation 1 (Wii 150 onto the default template) differs from the frozen 3B
    output in those two bytes (mirror flag 0x35B8, award-130 counter). The rest of the chain is unchanged.
  * GUI first Wii -> DE (1 test, phase3i/tests_gui_3a; run make_3i.py first): the same comparison with 2F-rc1 as 2G,
    and the output hash prefix a3e6e58b (2F-3H: 1028f718).
  * 3A package test (1 check, phase3a/scripts/package_test_3a.py): "GUI Wii -> DE save is the validated 2F save" now
    asks for the 2F save apart from exactly those two bytes (0x5C3 bit 0, 0xF34) and the 3I hash a3e6e58b.
  * 2F capacity (2 tests): unequip_all() takes every weapon off, a state the game never writes for a party member.
    With the default template's starting gear still stored (L-W), that reads as an unfinished return, which 3I
    refuses (finding 6). unequip_all() now also clears the party members' stored-equipment entries, so the input is
    "no equipment on or held for the party", as the tests intend.

Usage: python phase3i/scripts/patch_tests_for_3i.py [root]
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(HERE, "..", ".."))
KEEP = os.path.join(ROOT, "phase3i", "docs", "previous_tests_3H")


def sub(rel, pairs):
    p = os.path.join(ROOT, rel)
    keep = os.path.join(KEEP, os.path.basename(rel))
    if not os.path.exists(keep):
        os.makedirs(KEEP, exist_ok=True)
        shutil.copy2(p, keep)
    s = open(p, encoding="utf-8").read()
    n = 0
    for a, b in pairs:
        if b in s:
            continue
        if s.count(a) != 1:
            sys.exit(f"{rel}: expected 1 occurrence, found {s.count(a)}: {a[:90]!r}")
        s = s.replace(a, b)
        n += 1
    open(p, "w", encoding="utf-8", newline="").write(s)
    print("patched" if n else "already", rel, f"({n} edits)")


# ---- 2D baseline hash -----------------------------------------------------------------------------------------------
sub(os.path.join("tests", "test_phase2d.py"), [
    ('''        self.assertEqual(hashlib.sha256(self.out).hexdigest(),
                         "62c92c200f6cf5276d3fd8275c449101886f5e7763543be710b3ac68af7e5143")
''', '''        # Phase 3I: 2D-3H gave 62c92c200f6cf5276d3fd8275c449101886f5e7763543be710b3ac68af7e5143; 3I differs in one
        # DE-only mirror-flag byte and one held award-counter byte (phase3i/scripts/old_test_diffs.py)
        self.assertEqual(hashlib.sha256(self.out).hexdigest(),
                         "b2e494937923f0ed61efc80d9bd299ba7fe09372afbb2c48f35da8a2688d149c")
'''),
])

# ---- 2G CLI vs frozen 2F-rc1 ----------------------------------------------------------------------------------------
sub(os.path.join("tests", "test_phase2g_service.py"), [
    ('''def strip_version(sc_bytes):
''', '''# Phase 3I: a Wii -> DE output may differ from 2F-3H only in the DE-only mirror flags 0x3550-0x3617 (a template bit
# whose carried partner 0x346C + i the source clears is cleared) and in the award counters 70/120/130/132-134 (kept
# from the DE save). DE byte offsets of those flags:
P3I_MIRROR = range(0x3550, 0x3618)
P3I_BYTES = ({0x50 + 4 * ((g - 0xA20) >> 5) + (((g - 0xA20) & 31) >> 3) for g in P3I_MIRROR} |
             {0xDF0 + 2 * (g - 0x20) + i for g in (0x86, 0xB8, 0xC2, 0xC4, 0xC5, 0xC6) for i in (0, 1)})


def p3i_only_fix_bytes(a, b):
    return len(a) == len(b) and all(i in P3I_BYTES for i in range(len(a)) if a[i] != b[i])


def p3i_sidecar(d):
    """Phase 3I: a Wii -> DE sidecar without what follows from the save's bytes and without the mirror flags."""
    d = {k: v for k, v in d.items() if k not in ("output", "session_id")}
    d["snapshots"] = {k: v for k, v in d["snapshots"].items() if k != "output"}
    d["de_only"] = dict(d["de_only"], flags={f: v for f, v in d["de_only"]["flags"].items()
                                             if int(f) not in P3I_MIRROR})
    return d


def strip_version(sc_bytes):
'''),
    ('''        """The CLI (now a front end of xcservice) writes what 2F-rc1 wrote, in both directions."""''',
     '''        """The CLI (now a front end of xcservice) writes what 2F-rc1 wrote, in both directions (Phase 3I: apart from
        the 3I-fix bytes of the Wii -> DE save and what follows from them)."""'''),
    ('''                if rel.endswith(".sidecar.json"):
                    self.assertEqual(strip_version(a[rel]), strip_version(b[rel]), rel)
                elif rel == "manifest.json":
                    ma, mb = json.loads(a[rel]), json.loads(b[rel])
                    for m in (ma, mb):
                        m.pop("converter")
                        m["outputs"] = {k: v for k, v in m["outputs"].items() if not k.endswith(".sidecar.json")}
                    self.assertEqual(ma, mb)
                else:
                    self.assertEqual(a[rel], b[rel], rel)
''', '''                if rel.endswith(".sidecar.json"):
                    sa, sb = strip_version(a[rel]), strip_version(b[rel])
                    if i == 0:                                              # Phase 3I
                        sa, sb = p3i_sidecar(sa), p3i_sidecar(sb)
                    self.assertEqual(sa, sb, rel)
                elif rel == "manifest.json":
                    ma, mb = json.loads(a[rel]), json.loads(b[rel])
                    for m in (ma, mb):
                        m.pop("converter")
                        m["outputs"] = {k: v for k, v in m["outputs"].items() if not k.endswith(".sidecar.json")}
                        if i == 0:                  # Phase 3I: the save's hash and the session id derived from it
                            m["outputs"]["save_0/bfsgame01.sav"].pop("sha256")
                            m.pop("sidecar_session")
                    self.assertEqual(ma, mb)
                elif i == 0 and rel == "save_0/bfsgame01.sav":              # Phase 3I: only the 3I-fix bytes
                    self.assertTrue(p3i_only_fix_bytes(a[rel], b[rel]), rel)
                else:
                    self.assertEqual(a[rel], b[rel], rel)
'''),
])

# ---- 3B acceptance replay: generation 1 -----------------------------------------------------------------------------
sub(os.path.join("phase3b", "tests", "test_synchub.py"), [
    ('''        fx.sync()
        self.assertEqual(fx.out("de", 1), f("de_gen1_wii150.sav"))
        steps = [("Windows desktop", "bfsgame00.sav", f("de_monado_walked.sav")),''',
     '''        fx.sync()
        # Phase 3I: 3B-3H wrote de_gen1_wii150.sav. 3I differs in two bytes: 0x5C3 bit 0, the template's mirror flag
        # 0x35B8 whose carried partner 0x34D4 the Wii save does not have (finding 1), and 0xF34, the award-130 counter,
        # now the template's 0 instead of the Wii's 1 (finding 2). The rest of the chain replays the games' own saves.
        g1, o1 = fx.out("de", 1), f("de_gen1_wii150.sav")
        self.assertEqual(len(g1), len(o1))
        self.assertEqual([(hex(i), o1[i], g1[i]) for i in range(len(o1)) if g1[i] != o1[i]],
                         [("0x5c3", o1[0x5C3], o1[0x5C3] & ~1), ("0xf34", 1, 0)])
        steps = [("Windows desktop", "bfsgame00.sav", f("de_monado_walked.sav")),'''),
])

# ---- GUI (3I copy made by make_3i.py): the first Wii -> DE conversion compared with 2F-rc1 -------------------------
sub(os.path.join("phase3i", "tests_gui_3a", "test_phase2h_gui.py"), [
    ('''def same_as_2f(gui_dir, base_dir):
    """Saves and companion files byte-identical; sidecar identical apart from the converter version."""
    a, b = files_of(gui_dir), files_of(base_dir)
    assert set(a) == set(b)
    for rel in a:
        if rel.endswith(".sidecar.json"):
            x, y = json.loads(a[rel]), json.loads(b[rel])
            for d in (x, y):
                d.pop("integrity")
                d.pop("converter_version")
            assert x == y, rel
        elif rel != "manifest.json":
            assert a[rel] == b[rel], rel
''', '''# Phase 3I: a Wii -> DE save may differ from 2F-3H only in the DE-only mirror flags 0x3550-0x3617 (finding 1) and in
# the award counters 70/120/130/132-134 (finding 2). DE -> Wii outputs are still compared in full.
P3I_MIRROR = range(0x3550, 0x3618)
P3I_BYTES = ({0x50 + 4 * ((g - 0xA20) >> 5) + (((g - 0xA20) & 31) >> 3) for g in P3I_MIRROR} |
             {0xDF0 + 2 * (g - 0x20) + i for g in (0x86, 0xB8, 0xC2, 0xC4, 0xC5, 0xC6) for i in (0, 1)})


def p3i_only_fix_bytes(a, b):
    return len(a) == len(b) and all(i in P3I_BYTES for i in range(len(a)) if a[i] != b[i])


def p3i_sidecar(d):
    """Phase 3I: a Wii -> DE sidecar without what follows from the save's bytes and without the mirror flags."""
    d = {k: v for k, v in d.items() if k not in ("output", "session_id")}
    d["snapshots"] = {k: v for k, v in d["snapshots"].items() if k != "output"}
    d["de_only"] = dict(d["de_only"], flags={f: v for f, v in d["de_only"]["flags"].items()
                                             if int(f) not in P3I_MIRROR})
    return d


def same_as_2f(gui_dir, base_dir):
    """Saves and companion files byte-identical; sidecar identical apart from the converter version (Phase 3I: apart
    from the 3I-fix bytes of a Wii -> DE save and what follows from them)."""
    a, b = files_of(gui_dir), files_of(base_dir)
    assert set(a) == set(b)
    w2d = "wii_to_de.sidecar.json" in a
    for rel in a:
        if rel.endswith(".sidecar.json"):
            x, y = json.loads(a[rel]), json.loads(b[rel])
            for d in (x, y):
                d.pop("integrity")
                d.pop("converter_version")
            if w2d:
                x, y = p3i_sidecar(x), p3i_sidecar(y)
            assert x == y, rel
        elif w2d and rel.startswith("save_0/bfsgame") and rel.endswith(".sav"):
            assert p3i_only_fix_bytes(a[rel], b[rel]), rel
        elif rel != "manifest.json":
            assert a[rel] == b[rel], rel
'''),
    ('''    assert svc.sha(U.rd(r.main_output)).startswith("1028f718")
''', '''    assert svc.sha(U.rd(r.main_output)).startswith("a3e6e58b")          # Phase 3I (2F-3H: 1028f718)
'''),
])

# ---- 3A package test: the GUI's first Wii -> DE save ----------------------------------------------------------------
sub(os.path.join("phase3a", "scripts", "package_test_3a.py"), [
    ('''USER_SHA = "1028f718c0c567e75e03184492287b20b5f78b8280b7e0d70ba1eecc943673b2"
''', '''USER_SHA = "1028f718c0c567e75e03184492287b20b5f78b8280b7e0d70ba1eecc943673b2"
USER_SHA_3I = "a3e6e58b577ceba75cf830374cfa2f00639478e8d39a4ff19e84888bfcb2c5c9"    # Phase 3I: the same save, 2 bytes
'''),
    ('''    check("GUI Wii -> DE save is the validated 2F save", a.get("ok") and sha(a["main_output"]) == USER_SHA ==
          sha(RELEASE_2F_SAVE))
''', '''    # Phase 3I: the validated 2F save apart from two bytes: 0x5C3 bit 0, the template's mirror flag 0x35B8 whose carried
    # partner the Wii save does not have (finding 1), and 0xF34, the award-130 counter, now the template's (finding 2)
    g3 = open(a["main_output"], "rb").read() if a.get("ok") else b""
    v2 = open(RELEASE_2F_SAVE, "rb").read()
    check("GUI Wii -> DE save is the validated 2F save apart from the two 3I-fix bytes (mirror 0x35B8, award 130)",
          a.get("ok") and sha(RELEASE_2F_SAVE) == USER_SHA and sha(a["main_output"]) == USER_SHA_3I and
          len(g3) == len(v2) and [i for i in range(len(v2)) if g3[i] != v2[i]] == [0x5C3, 0xF34])
'''),
])

# ---- 2F capacity: no equipment anywhere -----------------------------------------------------------------------------
sub(os.path.join("tests", "test_phase2f_inventory.py"), [
    ('''def unequip_all(de):
    b = bytearray(de)
    for k in range(1, 8):
        o = U.DE_CHAR + 0x138 * (k - 1)
        b[o + 0x14:o + 0x2C] = bytes(0x18)
    return bytes(b)
''', '''def unequip_all(de):
    """SYNTHETIC: no equipment worn. Phase 3I: party members' stored-equipment entries are cleared too - the default
    template's starting gear stays stored for characters who have joined (L-W), and a party member without a weapon
    but with stored gear is an unfinished return, which 3I refuses (a state the game never writes otherwise)."""
    import stored_gear
    b = bytearray(de)
    party = canon.from_de(de, T)["shared"]["party"]
    for k in range(1, 8):
        o = U.DE_CHAR + 0x138 * (k - 1)
        b[o + 0x14:o + 0x2C] = bytes(0x18)
        for j in range(stored_gear.PER_CHAR if k in party else 0):
            b[stored_gear.STASH + stored_gear.ENTRY * (stored_gear.PER_CHAR * (k - 1) + j) + 0x10] = 0
    return bytes(b)
'''),
])
