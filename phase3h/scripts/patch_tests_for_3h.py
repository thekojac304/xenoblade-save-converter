"""Phase 3H: earlier tests whose inputs or expectations assumed the L-R behaviour. Every other assertion is kept; the
3G versions are kept in phase3h/docs/previous_tests_3G. Idempotent.

  * 3G links (1 test): slot 03 was refused ("open issue"); it now converts with its guest (Alvis, NPC 42).
  * 3C metadata (3 tests): they compare with the frozen 3B engine, whose decoder reads Wii party words 9-11 as party
    members. A 3H export of DE s232 carries Alvis there, so the 3B engine is now given the same Wii save in its own
    layout (b3_layout: link rows in id order as in 3G, guest words cleared as 2A-3G wrote them); the comparison still
    covers item metadata only. The B3 test pairs a 3H record with the 3DS game's save of a 3A export (run a5, no
    Alvis); 3H now gets that save as the game would have written it from the 3H export (guest words set), the 3B
    engine the original.
  * 3B scan (1 test): run a5 is the 3DS game's re-save of a 3A export, which left Alvis out. Against a 3H generation
    (which carries him) the re-save is given the guest words the game keeps on a re-save of that generation, so the
    test still checks that a load-and-re-save is not progress.

Usage: python phase3h/scripts/patch_tests_for_3h.py [root]
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(HERE, "..", ".."))
KEEP = os.path.join(ROOT, "phase3h", "docs", "previous_tests_3G")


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


# ---- 3G links: slot 03 converts --------------------------------------------------------------------------------------
sub(os.path.join("phase3g", "tests", "test_phase3g_links.py"), [
    ('''    def test_slot_3_party_entry_is_still_refused_open_issue(self):
        """Open (3G): party entry 9 holds 42 after four empty entries; not explained, so not guessed."""
        with self.assertRaises(Exception) as cm:
            self.convert("monado03")
        self.assertIn("[42]", str(cm.exception))
''', '''    def test_slot_3_converts_with_its_guest(self):
        """Phase 3H (was: refused as party entry 42, open issue L-R): Wii party words 9-11 are the guest list
        (makeGuestParty), 42 = Alvis; the DE keeps it at party block +0x20 (phase3h/tests, scripts/guest_evidence.py)."""
        import de_save
        r = self.convert("monado03")
        d = de_save.decode(r.main_output)
        self.assertEqual((d["party"], d["guests"]), ([1, 2, 5, 4, 6], [42]))
'''),
])

# ---- 3C metadata: the frozen 3B engine gets the Wii save in its own layout ------------------------------------------
sub(os.path.join("phase3c", "tests", "test_phase3c_metadata.py"), [
    ('''def shared(img):
''', '''def b3_layout(w):
    """Phase 3H: id_order_rows, plus Wii party words 9-11 (the guest list, e.g. Alvis at s232) and their THUM copy
    cleared - the frozen 3B engine reads those words as party members; 2A-3G exports left them empty."""
    import struct
    import wii_save
    import xc3d
    b = bytearray(id_order_rows(w))
    struct.pack_into(">3I", b, wii_save.GUESTS, 0, 0, 0)
    struct.pack_into(">3I", b, wii_save.THUM_GUESTS, 0, 0, 0)
    return xc3d.fix_wii_checksums(bytes(b))


def with_guests_3ds(x3, guests, template):
    """Phase 3H: a 3DS save with the guest words a 3H export carries (as the 3DS game keeps them on a re-save)."""
    import struct
    import wii_save
    import xc3d
    b = bytearray(xc3d.transcode(xc3d.unpack(x3), "wii"))
    g = list(guests) + [0] * (3 - len(guests))
    struct.pack_into(">3I", b, wii_save.GUESTS, *g)
    struct.pack_into(">3I", b, wii_save.THUM_GUESTS, *g)
    return H.to_3ds(xc3d.fix_wii_checksums(bytes(b)), template=template)


def shared(img):
'''),
    ('''        p = H.put(os.path.join(d, "in", "monado01"), H.x3_a5_played())
''', '''        # Phase 3H: a5 is the 3DS game's save of a 3A export (no Alvis); 3H gets it as the game would have saved the
        # 3H export r1 (guest words [42]), the frozen 3B engine the original (it reads those words as party members)
        p = H.put(os.path.join(d, "in", "monado01"), with_guests_3ds(H.x3_a5_played(), [42], H.X3_A5))
        p3b = H.put(os.path.join(d, "in_b3", "monado01"), H.x3_a5_played())
'''),
    ('''            direction="3ds_to_de", source=p, out=os.path.join(d, "b3b"), record=r1.sidecar_path,''',
     '''            direction="3ds_to_de", source=p3b, out=os.path.join(d, "b3b"), record=r1.sidecar_path,'''),
    ('''        p = H.put(os.path.join(self.d, "replaced_b3", "monado01"), id_order_rows(w))     # 3G: 3B row layout
''', '''        p = H.put(os.path.join(self.d, "replaced_b3", "monado01"), b3_layout(w))     # 3G/3H: 3B layout
'''),
    ('''        p = H.put(os.path.join(self.d, "net_b3", "monado01"), id_order_rows(w))          # 3G: 3B row layout
''', '''        p = H.put(os.path.join(self.d, "net_b3", "monado01"), b3_layout(w))          # 3G/3H: 3B layout
'''),
])

# ---- 3B scan: a5 re-save in the 3H layout ----------------------------------------------------------------------------
sub(os.path.join("phase3b", "tests", "test_synchub.py"), [
    ('''        fx.drop("New 3DS", "monado01", rd(H.X3_A5))
        r = fx.scan()
        self.assertEqual(r.decision.kind, "in-sync", [(o.name, o.status, o.detail) for o in r.saves()])
''', '''        # Phase 3H: a5 re-saved a 3A export, which left Alvis out (DE s232 guest list [42]); this generation carries
        # him, and the game keeps him on a re-save - the same re-save with the guest words of this generation
        a5 = bytearray(s3.load_3ds(H.X3_A5, "a5")[2])
        struct.pack_into(">I", a5, 0xD220, 42)
        struct.pack_into(">I", a5, 0x58, 42)
        fx.drop("New 3DS", "monado01", to_3ds(xc3d.fix_wii_checksums(bytes(a5)), template=H.X3_A5))
        r = fx.scan()
        self.assertEqual(r.decision.kind, "in-sync", [(o.name, o.status, o.detail) for o in r.saves()])
'''),
])
