"""Phase 3I: fixes from the post-3H audit (phase3i/AUDIT_REPORT.md).
  finding 1 - DE-only mirror flags 0x3550+i are a subset of the carried block 0x346C+i in every genuine DE save; the
              converter no longer creates a bit without its partner, and keeps one the DE's own save already holds;
  finding 2 - event-award counter slots 70/120/130/132-134 are not shared state (Wii -> DE keeps the DE's own);
  finding 5 - DE -> Wii recognises the base's link-row layout in the base's own era;
  finding 6 - DE -> Wii refuses a party member whose DE return was not completed (gear still stored).
Inputs: earlier phases' fixtures and the issue reporter's saves (phase3g/inputs/issue1, not distributed); tests whose
inputs are missing are skipped."""
import os
import shutil
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
P3I = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3I)
# XC_ENGINE_ROOT: run these tests against another engine tree (e.g. release_candidate_3H/source, to see them fail)
ENGINE = os.environ.get("XC_ENGINE_ROOT", ROOT)
os.environ.setdefault("XCCONV_DATA", os.path.join(ROOT, "data"))
for p in (os.path.join(ENGINE, "tools"), os.path.join(ENGINE, "phase3a", "src"), os.path.join(ENGINE, "phase3b", "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
import canon  # noqa: E402
import de_save  # noqa: E402
import flagmap as fm  # noqa: E402
import stored_gear  # noqa: E402
import wii_save  # noqa: E402
import xc3d  # noqa: E402
import xcservice as xs  # noqa: E402

T = xs.tables()
F2 = os.path.join(ROOT, "phase2f", "fixtures", "real")
DE = {"d020": os.path.join(F2, "s020_v10_monado.sav"), "d206": os.path.join(F2, "s206_v10_monado.sav"),
      "d232": os.path.join(F2, "s232_v10_monado.sav"), "d241": os.path.join(F2, "s241_v10_monado.sav"),
      "d258": os.path.join(F2, "s258_v10_monado.sav"), "d269": os.path.join(F2, "s269_v10_monado.sav"),
      "d288": os.path.join(ROOT, "phase3d", "fixtures", "de_s288_v10_monado.sav"),
      "d291": os.path.join(ROOT, "phase3d", "fixtures", "de_s291_v10_monado.sav")}
DE156 = os.path.join(ROOT, "phase3c", "fixtures", "de_s156_monado_autosave.sav")    # converted history, game re-save
DE_TPL = os.path.join(ROOT, "work", "template", "bfsgame00.sav")
W006 = os.path.join(ROOT, "phase3a", "fixtures", "wii_d7_s006.bin")
W150 = os.path.join(ROOT, "phase3a", "fixtures", "wii_user_s150.bin")
W291G = os.path.join(ROOT, "phase3d", "fixtures", "wii_s291_dolphin_wd_game_save")  # a 3D-era export, game-saved
SLOT1 = os.path.join(ROOT, "phase3g", "inputs", "issue1", "monado01")               # reporter, story 160
WORK = os.path.join(P3I, "work", "tests")
AWARD_130, AWARD_70, AWARD_132 = 0xC2, 0x86, 0xC4
HELD_AWARD_SLOTS = {0x86, 0xB8, 0xC2, 0xC4, 0xC5, 0xC6}     # awards 70, 120, 130, 132-134 (tools: HOLD16_AWARDS)
MIRROR_A, MIRROR_B, MIRROR_N = 0x346C, 0x3550, 0xC8         # DE-only mirror B of carried block A (tools: fte.MIRROR_*)


def have(*ps):
    return all(os.path.exists(p) for p in ps)


def fresh(name):
    d = os.path.join(WORK, name)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    return d


def rd(p):
    with open(p, "rb") as f:
        return f.read()


def wr(p, b):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(b)
    return p


def mirror(d):
    return [fm.de_get(d, MIRROR_B + i) for i in range(MIRROR_N)]


def mirror_violations(d):
    return [i for i in range(MIRROR_N) if fm.de_get(d, MIRROR_B + i) and not fm.de_get(d, MIRROR_A + i)]


def played(wii_path, d, money_delta=1000):
    """The Wii save after a session: money changed (enough for a return to go through the converter)."""
    w = bytearray(rd(wii_path))
    o = wii_save.ITEM + 0x120E8
    struct.pack_into(">I", w, o, struct.unpack_from(">I", w, o)[0] + money_delta)
    return wr(os.path.join(d, "played", "monado01"), xc3d.fix_wii_checksums(bytes(w)))


def w2d(wii, d, **kw):
    return xs.wii_to_de(xs.WiiToDeRequest(wii=wii, out=os.path.join(d, "de"), **kw))


def d2w(de, d, **kw):
    kw.setdefault("overflow", "sidecar")
    return xs.de_to_wii_convert(xs.DeToWiiRequest(de=de, out=os.path.join(d, "wii"), **kw))


# ------------------------------------------------------------------------------------------------------ finding 1
@unittest.skipUnless(have(*DE.values(), DE_TPL, W006, W150), "DE / Wii fixtures not present")
class MirrorFlags(unittest.TestCase):
    def test_genuine_de_saves_keep_the_mirror_a_subset_of_the_carried_block(self):
        for name, p in list(DE.items()) + [("template", DE_TPL)]:
            self.assertEqual(mirror_violations(rd(p)), [], name)

    def test_export_onto_a_late_story_template_keeps_the_rule_and_never_sets_a_bit(self):
        d = fresh("mirror_late_template")
        tpl = rd(DE["d291"])
        self.assertGreater(len([i for i in range(MIRROR_N) if mirror(tpl)[i]]), 50)
        out = rd(w2d(W006, d, template=DE["d291"]).main_output)
        self.assertEqual(mirror_violations(out), [])
        self.assertTrue(all(t or not o for o, t in zip(mirror(out), mirror(tpl))))      # only cleared, never set
        self.assertGreater(sum(mirror(tpl)) - sum(mirror(out)), 40)

    def test_default_template_export_keeps_the_rule(self):
        d = fresh("mirror_default")
        self.assertEqual(mirror_violations(rd(w2d(W150, d, template=DE_TPL).main_output)), [])

    def test_return_onto_the_des_own_save_keeps_its_mirror(self):
        d = fresh("mirror_return")
        r = d2w(DE["d232"], d, base=W150)
        back = rd(w2d(played(r.main_output, d), d, sidecar=r.sidecar_path, no_current_de=True).main_output)
        self.assertEqual(mirror(back), mirror(rd(DE["d232"])))

    @unittest.skipUnless(have(DE156), "converted-history fixture not present")
    def test_return_keeps_a_bit_the_des_own_save_holds_without_its_partner(self):
        """The DE game's save at 156 descends from a conversion and holds mirror 0x35B8 without 0x34D4 (the DE kept
        it). A return gives the DE back its own state: the converter clears only what it would newly contradict."""
        de = rd(DE156)
        self.assertEqual([hex(MIRROR_B + i) for i in mirror_violations(de)], ["0x35b8"])
        d = fresh("mirror_return_own_violation")
        r = d2w(DE156, d, base=W150)
        back = rd(w2d(played(r.main_output, d), d, sidecar=r.sidecar_path, no_current_de=True).main_output)
        self.assertEqual(mirror(back), mirror(de))

    def test_unchanged_return_is_still_byte_identical(self):
        d = fresh("mirror_unchanged")
        r = d2w(DE["d241"], d, base=W150)
        back = w2d(r.main_output, d, sidecar=r.sidecar_path, no_current_de=True)
        self.assertEqual(rd(back.main_output), rd(DE["d241"]))


# ------------------------------------------------------------------------------------------------------ finding 2
@unittest.skipUnless(have(DE["d232"], W150), "DE s232 / Wii s150 fixtures not present")
class AwardSlots(unittest.TestCase):
    def test_the_games_use_these_slots_differently(self):
        de = rd(DE["d232"])
        self.assertEqual(fm.de_get(de, AWARD_130), 508)                  # a DE counter
        self.assertEqual(fm.wii_get(rd(W150), AWARD_130), 1)            # a Wii 0/1
        for p in DE.values():
            d = rd(p)
            self.assertEqual([fm.de_get(d, g) for g in sorted(HELD_AWARD_SLOTS - {AWARD_130})], [0] * 5, p)

    def test_the_des_counter_survives_a_wii_trip(self):
        d = fresh("award_trip")
        r = d2w(DE["d232"], d, base=W150)
        self.assertEqual(fm.wii_get(rd(r.main_output), AWARD_130), 1)   # DE -> Wii keeps the Wii's own value
        back = rd(w2d(played(r.main_output, d), d, sidecar=r.sidecar_path, no_current_de=True).main_output)
        self.assertEqual(fm.de_get(back, AWARD_130), 508)               # 3H: 1 (the Wii's value)

    @unittest.skipUnless(have(SLOT1), "issue-1 saves not present")
    def test_wii_only_values_are_not_copied_into_the_de(self):
        d = fresh("award_wii_only")
        w = rd(SLOT1)
        self.assertEqual((fm.wii_get(w, AWARD_70), fm.wii_get(w, AWARD_132)), (7, 16))
        out = rd(w2d(SLOT1, d, template=DE["d232"]).main_output)
        self.assertEqual([fm.de_get(out, g) for g in (AWARD_70, AWARD_132, AWARD_130)], [0, 0, 508])

    @unittest.skipUnless(have(SLOT1), "issue-1 saves not present")
    def test_de_to_wii_keeps_the_wii_bases_values(self):
        d = fresh("award_base")
        out = rd(d2w(DE["d232"], d, base=SLOT1).main_output)
        self.assertEqual([fm.wii_get(out, g) for g in (AWARD_70, AWARD_132, AWARD_130)], [7, 16, 1])


# ------------------------------------------------------------------------------------------------------ finding 5
@unittest.skipUnless(have(DE["d269"], DE["d291"], W291G), "DE s269/s291 / Wii s291 fixtures not present")
class EraLinks(unittest.TestCase):
    def test_pre_275_de_save_onto_a_3d_era_291_base_converts_with_the_des_unlocks(self):
        d = fresh("era_269_on_291")
        out = rd(d2w(DE["d269"], d, base=W291G).main_output)            # 3H: read-back refused (Shulk-Melia 3 vs 2)
        cw = canon.from_wii(out, T)["shared"]["characters"]
        cd = canon.from_de(rd(DE["d269"]), T)["shared"]["characters"]
        for k in (1, 2, 4, 5, 6, 7):
            self.assertEqual(cw[k]["link_unlock"], cd[k]["link_unlock"], k)
            self.assertEqual(cw[k]["links"], cd[k]["links"], k)

    def test_same_era_conversion_onto_that_base_still_converts(self):
        d = fresh("era_291_on_291")
        d2w(DE["d291"], d, base=W291G)


# ------------------------------------------------------------------------------------------------------ finding 6
def de_with_party(de, party):
    b = bytearray(de)
    L = de_save.layout(b)
    struct.pack_into("<12H", b, L["party"], *(list(party) + [0] * (12 - len(party))))
    struct.pack_into("<I", b, L["party"] + 0x18, len(party))
    return bytes(b)


@unittest.skipUnless(have(DE["d288"], W291G), "DE s288 / Wii s291 fixtures not present")
class DeUnfinishedReturn(unittest.TestCase):
    def test_party_member_with_gear_still_stored_is_refused(self):
        d = fresh("de_unfinished")
        de = rd(DE["d288"])
        self.assertEqual(de_save.decode_bytes(de)["party"], [4, 6, 7])       # Shulk away, his gear stored
        p = wr(os.path.join(d, "in", "bfsgame00.sav"), de_with_party(de, [4, 6, 7, 1]))
        with self.assertRaises(Exception) as cm:
            d2w(p, d, base=W291G)
        self.assertIn("Shulk", str(cm.exception))
        self.assertIn("stored-equipment", str(cm.exception))
        self.assertFalse(os.path.exists(os.path.join(d, "wii")))

    def test_the_split_itself_still_converts(self):
        d = fresh("de_split")
        d2w(DE["d288"], d, base=W291G)

    @unittest.skipUnless(have(DE156, DE_TPL), "converted-history fixture not present")
    def test_template_entries_of_characters_wearing_their_own_gear_are_not_refused(self):
        de = rd(DE156)                       # Melia in the party; the default template's starting-gear entries remain
        self.assertTrue(any(stored_gear.de_stored(de, 7).values()))
        self.assertEqual(stored_gear.de_unfinished_returns(de, 156, de_save.decode_bytes(de)["party"]), {})
        d = fresh("de_template_entries")
        out = rd(w2d(W150, d, template=DE_TPL).main_output)
        self.assertEqual(stored_gear.de_unfinished_returns(out, 150, de_save.decode_bytes(out)["party"]), {})

    def test_no_de_fixture_trips_the_check(self):
        for p in list(DE.values()) + [DE156, DE_TPL]:
            if os.path.exists(p):
                de = rd(p)
                self.assertEqual(stored_gear.de_unfinished_returns(de, fm.de_get(de, 0x20),
                                                                   de_save.decode_bytes(de)["party"]), {}, p)


if __name__ == "__main__":
    unittest.main()
