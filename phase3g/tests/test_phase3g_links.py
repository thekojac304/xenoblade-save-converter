"""Phase 3G (GitHub issue 1): Wii/3DS skill-link row order (G1) and Fiora-8 skill trees holding mirrored Fiora-3 ids
(G2). Inputs: phase3g/inputs/issue1 (the reporter's genuine Wii saves, not distributed) and the 3D/3F fixtures; tests
whose inputs are missing are skipped. Evidence script: phase3g/scripts/link_order_evidence.py."""
import os
import shutil
import struct
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
P3G = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3G)
for p in (os.path.join(ROOT, "tools"), os.path.join(ROOT, "phase3a", "src"), os.path.join(ROOT, "phase3b", "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
sys.path.insert(0, os.path.join(P3G, "scripts"))
import canon  # noqa: E402
import flagmap as fm  # noqa: E402
import link_order_evidence as ev  # noqa: E402
import phase2c  # noqa: E402
import wii_save  # noqa: E402
import xcservice as xs  # noqa: E402

T = xs.tables()
ISSUE1 = os.path.join(P3G, "inputs", "issue1")
F3D = os.path.join(ROOT, "phase3d", "fixtures")
DE291 = os.path.join(F3D, "de_s291_v10_monado.sav")
W291_3D = os.path.join(F3D, "wii_s291_export_3d")                     # 3D engine export: rows in id order
W291_GAME = os.path.join(F3D, "wii_s291_dolphin_wd_game_save")         # the Wii game's save of that export
W150 = os.path.join(ROOT, "phase3a", "fixtures", "wii_user_s150.bin")
W3B_WII = os.path.join(ROOT, "phase3b", "fixtures", "wii_dolphin_walked_monado01")   # game saves of a 3B export
W3B_3DS = os.path.join(ROOT, "phase3b", "fixtures", "x3_azahar_battle_monado01")
DE_TPL = os.path.join(ROOT, "work", "template", "bfsgame00.sav")
WORK = os.path.join(P3G, "work", "tests")
GAMES = (1, 2, 4, 5, 7, 6)
DE_CHARS, DE_REC = 0x152728, 0x138             # DE v10 character records (index = id - 1)


def issue(n):
    return os.path.join(ISSUE1, n)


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


def link_fields(chars):
    return {k: {f: c[f] for f in ("links", "link_unlock", "skill_learned")} for k, c in chars.items()}


def misplaced(w):
    """Linked skills that are not in their source character's row under the games' order (raw bytes)."""
    recs, mc = ev.records(w)
    fiora = 8 if 8 in mc else 3
    return [(k, j, v) for k, c in recs.items() for j, src in enumerate([x for x in GAMES + (fiora,) if x != k])
            for v, _ in c["skill_rows"][5 + j]["nodes"] if v and (v - 1) // 25 + 1 != src]


class Order(unittest.TestCase):
    def test_games_order_per_character_and_era(self):
        before, after = canon.main_chars(150), canon.main_chars(291)
        self.assertEqual(canon.wii_link_sources(1, before), [2, 4, 5, 7, 6, 3])
        self.assertEqual(canon.wii_link_sources(6, before), [1, 2, 4, 5, 7, 3])
        self.assertEqual(canon.wii_link_sources(7, before), [1, 2, 4, 5, 6, 3])
        self.assertEqual(canon.wii_link_sources(3, before), [1, 2, 4, 5, 7, 6])
        self.assertEqual(canon.wii_link_sources(1, after), [2, 4, 5, 7, 6, 8])
        self.assertEqual(canon.wii_link_sources(8, after), [1, 2, 4, 5, 7, 6])
        for mc in (before, after):
            for k in mc:
                self.assertEqual(sorted(canon.wii_link_sources(k, mc)), sorted(x for x in mc if x != k))

    @unittest.skipUnless(have(ISSUE1), "issue 1 saves not present")
    def test_genuine_wii_saves_fit_the_games_order_only(self):
        for f, r in ev.part_a().items():
            with self.subTest(f):
                self.assertEqual(r["games_order"]["linked_skills_elsewhere"], 0)
                self.assertEqual(r["games_order"]["rows_above_affinity"], 0)
                self.assertGreater(r["id_order"]["linked_skills_elsewhere"], 0)

    @unittest.skipUnless(have(os.path.join(F3D, "x3_s291_azahar_x5_game_save")), "3D fixtures not present")
    def test_3ds_game_raises_only_rows_its_order_says_are_low(self):
        b = ev.part_b()
        self.assertEqual(len(b["raised_rows"]), 9)
        self.assertEqual(b["raise_needed_under_games_order"], 9)
        self.assertEqual(b["raise_needed_under_id_order"], 0)

    def test_genuine_saves_stay_in_the_games_order_where_links_cannot_tell(self):
        """G1b: the affinity tie-break never reads a game-written save in the old layout."""
        for p in [issue(n) for n in ("monado01", "monado02", "monado03")] + [W150]:
            if not os.path.exists(p):
                continue
            with self.subTest(os.path.basename(p)):
                w = rd(p)
                recs, mc = ev.records(w)
                for k, c in recs.items():
                    self.assertEqual(canon.wii_link_sources(k, mc, c["skill_rows"], canon.wii_link_slots(w)),
                                     canon.wii_link_sources(k, mc), k)


@unittest.skipUnless(have(ISSUE1, DE_TPL), "issue 1 saves / DE template not present")
class Issue1(unittest.TestCase):
    def convert(self, slot):
        d = fresh(f"issue1_{slot}")
        return xs.wii_to_de(xs.WiiToDeRequest(wii=issue(slot), out=os.path.join(d, "o"), template=DE_TPL))

    def test_reported_slots_convert_with_every_link_kept(self):
        for slot in ("monado01", "monado02"):
            with self.subTest(slot):
                r = self.convert(slot)
                cw = canon.from_wii(rd(issue(slot)), T)["shared"]["characters"]
                cd = canon.from_de(rd(r.main_output), T)["shared"]["characters"]
                self.assertEqual(link_fields(cd), link_fields(cw))
                self.assertTrue(any(any(v) for c in cd.values() for v in c["links"].values()))

    def test_unchanged_return_to_the_wii_is_byte_identical(self):
        for slot in ("monado01", "monado02"):
            with self.subTest(slot):
                r = self.convert(slot)
                back = xs.de_to_wii_convert(xs.DeToWiiRequest(
                    de=r.main_output, out=os.path.join(os.path.dirname(os.path.dirname(r.main_output)), "back"),
                    sidecar=r.sidecar_path, current_wii=issue(slot)))
                self.assertEqual(rd(back.main_output), rd(issue(slot)))

    def test_de_rows_hold_their_source_characters_skills(self):
        import de_save
        r = self.convert("monado02")
        d = de_save.decode(r.main_output)
        for k in canon.main_chars(332):
            for s, row in enumerate(d["characters"][k]["links"]):
                for v in row:
                    if v:
                        self.assertEqual((v - 1) // 25 + 1, s + 1, (k, s, v))

    def test_fiora8_mirrored_fiora3_ids_map_to_learned_counts(self):
        w = rd(issue("monado02"))
        rec8 = wii_save.decode_bytes(w)["characters"][8]
        self.assertEqual([n[0] for n in rec8["skill_rows"][0]["nodes"]], [51, 52, 178, 179, 0])
        pc, tal = phase2c.main(issue("monado02"), write=False, wii_bytes=w, T=T)
        self.assertEqual(pc["planned_de"]["characters"][8]["skill_learned"][0], 4)
        self.assertFalse(tal.c["char:skill_tree"]["unresolved"])

    def test_fiora8_link_rows_still_refuse_fiora3_ids(self):
        w = bytearray(rd(issue("monado02")))
        o = wii_save.CHAR_BASE + wii_save.CHAR_SIZE * 1 + 0x1F4 + 13 * 10    # Shulk's Fiora row (last)
        w[o + 2] = 53                                                         # a Fiora-3 skill id
        _, tal = phase2c.main(issue("monado02"), write=False, wii_bytes=bytes(w), T=T)
        self.assertTrue(tal.c["char:skill_link_row"]["unresolved"])

    def test_slot_3_converts_with_its_guest(self):
        """Phase 3H (was: refused as party entry 42, open issue L-R): Wii party words 9-11 are the guest list
        (makeGuestParty), 42 = Alvis; the DE keeps it at party block +0x20 (phase3h/tests, scripts/guest_evidence.py)."""
        import de_save
        r = self.convert("monado03")
        d = de_save.decode(r.main_output)
        self.assertEqual((d["party"], d["guests"]), ([1, 2, 5, 4, 6], [42]))


@unittest.skipUnless(have(DE291, W150, DE_TPL), "3D fixtures not present")
class DeToWii(unittest.TestCase):
    def test_export_puts_every_link_in_its_source_row_and_round_trips(self):
        d = fresh("d2w291")
        w = xs.de_to_wii_convert(xs.DeToWiiRequest(de=DE291, out=os.path.join(d, "w"), base=W150, overflow="sidecar"))
        wb = rd(w.main_output)
        self.assertEqual(misplaced(wb), [])
        recs, mc = ev.records(wb)
        over = [(k, src) for k, c in recs.items() for j, src in enumerate(canon.wii_link_sources(k, mc))
                if sum(1 for _, s in c["skill_rows"][5 + j]["nodes"] if s) > ev.slots_allowed(wb, k, src)]
        self.assertEqual(over, [])
        cd = canon.from_de(rd(DE291), T)["shared"]["characters"]
        self.assertEqual(link_fields(canon.from_wii(wb, T)["shared"]["characters"]), link_fields(cd))
        e = xs.wii_to_de(xs.WiiToDeRequest(wii=w.main_output, out=os.path.join(d, "e"), template=DE_TPL))
        self.assertEqual(link_fields(canon.from_de(rd(e.main_output), T)["shared"]["characters"]), link_fields(cd))


@unittest.skipUnless(have(DE291, W291_3D, W291_GAME, DE_TPL), "3D fixtures not present")
class OlderExports(unittest.TestCase):
    def test_older_exports_are_recognised_and_read_in_id_order(self):
        cd = link_fields(canon.from_de(rd(DE291), T)["shared"]["characters"])
        for p in (W291_3D, W291_GAME):
            with self.subTest(os.path.basename(p)):
                w = rd(p)
                self.assertNotEqual(misplaced(w), [])           # written in id order by the 3D engine
                self.assertEqual(link_fields(canon.from_wii(w, T)["shared"]["characters"]), cd)

    @unittest.skipUnless(have(W3B_WII, W3B_3DS), "3B fixtures not present")
    def test_older_export_without_telling_links_is_recognised_by_affinity(self):
        """G1b: the 3B Sync Hub cycle's Wii and 3DS game saves of a 3B export. Shulk has no linked skills, so the links
        fit both orders; read in the games' order one of his rows holds more unlocked slots than the pair's affinity
        allows, read in id order none does. (End to end: phase3b TestAcceptanceReplay.)"""
        for p in (W3B_WII, W3B_3DS):
            with self.subTest(os.path.basename(p)):
                w = ev.wii_bytes(p)
                recs, mc = ev.records(w)
                rows = recs[1]["skill_rows"]
                self.assertEqual(canon.wii_link_sources(1, mc, rows), canon.wii_link_sources(1, mc))
                self.assertEqual(canon.wii_link_sources(1, mc, rows, canon.wii_link_slots(w)),
                                 [x for x in mc if x != 1])

    def test_game_saved_older_export_returns_to_de(self):
        d = fresh("legacy_return")
        r = xs.wii_to_de(xs.WiiToDeRequest(wii=W291_GAME, out=os.path.join(d, "o"), template=DE_TPL))
        self.assertEqual(link_fields(canon.from_de(rd(r.main_output), T)["shared"]["characters"]),
                         link_fields(canon.from_de(rd(DE291), T)["shared"]["characters"]))

    def test_unchanged_return_of_a_game_saved_older_export_is_byte_identical(self):
        d = fresh("legacy_unchanged")
        r = xs.wii_to_de(xs.WiiToDeRequest(wii=W291_GAME, out=os.path.join(d, "de"), template=DE_TPL))
        back = xs.de_to_wii_convert(xs.DeToWiiRequest(de=r.main_output, out=os.path.join(d, "back"),
                                                      sidecar=r.sidecar_path, current_wii=W291_GAME))
        self.assertEqual(rd(back.main_output), rd(W291_GAME))

    def test_export_onto_an_older_export_rewrites_changed_records_in_the_games_order(self):
        d = fresh("legacy_base")
        de = bytearray(rd(DE291))
        o = DE_CHARS + DE_REC * (2 - 1) + 0xC                                  # Reyn's affinity coins
        struct.pack_into("<I", de, o, struct.unpack_from("<I", de, o)[0] + 1)
        p = os.path.join(d, "de291_reyn_changed.sav")
        with open(p, "wb") as f:
            f.write(de)
        w = xs.de_to_wii_convert(xs.DeToWiiRequest(de=p, out=os.path.join(d, "w"), base=W291_3D, overflow="sidecar"))
        wb, base = rd(w.main_output), rd(W291_3D)
        old_layout = {k for k, _, _ in misplaced(wb)}
        self.assertNotIn(2, old_layout)                    # Reyn changed: rewritten in the games' order
        self.assertIn(2, {k for k, _, _ in misplaced(base)})
        self.assertTrue(old_layout)                        # unchanged characters keep the base's exact record (3F)
        for k in old_layout:
            o = wii_save.CHAR_BASE + wii_save.CHAR_SIZE * k
            self.assertEqual(wb[o:o + wii_save.CHAR_SIZE], base[o:o + wii_save.CHAR_SIZE], k)
        cd = canon.from_de(bytes(de), T)["shared"]["characters"]
        self.assertEqual(link_fields(canon.from_wii(wb, T)["shared"]["characters"]), link_fields(cd))
        recs, mc = ev.records(wb)                          # Reyn's unlocked slots follow each row's own partner
        for j, src in enumerate(canon.wii_link_sources(2, mc)):
            n_unl = sum(1 for _, s in recs[2]["skill_rows"][5 + j]["nodes"] if s)
            self.assertEqual(max(n_unl - 1, 0), cd[2]["link_unlock"][src], src)


if __name__ == "__main__":
    unittest.main()
