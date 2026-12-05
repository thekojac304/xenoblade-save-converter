"""Phase 3H (L-R, GitHub issue 1 slot 03): NPCs travelling with the party ("guests"). Wii party words 9-11 and the DE
party block +0x20/+0x28 hold the list the script command makeGuestParty sets (evidence: scripts/guest_evidence.py).
Inputs: phase3g/inputs/issue1 (the reporter's genuine Wii saves, not distributed) and earlier phases' fixtures; tests
whose inputs are missing are skipped."""
import json
import os
import shutil
import struct
import subprocess
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
P3H = os.path.normpath(os.path.join(HERE, ".."))
ROOT = os.path.dirname(P3H)
for p in (os.path.join(ROOT, "tools"), os.path.join(ROOT, "phase3a", "src"), os.path.join(ROOT, "phase3b", "src")):
    if p not in sys.path:
        sys.path.insert(0, p)
import canon  # noqa: E402
import convert  # noqa: E402
import de_save  # noqa: E402
import sidecar as scmod  # noqa: E402
import wii_save  # noqa: E402
import xc3d  # noqa: E402
import xcservice as xs  # noqa: E402

T = xs.tables()
ISSUE1 = os.path.join(ROOT, "phase3g", "inputs", "issue1")
SLOT3 = os.path.join(ISSUE1, "monado03")
DE233 = os.path.join(ROOT, "phase3c", "fixtures", "de_s233_monado_autosave_l1.sav")     # the DE game's own save
W150 = os.path.join(ROOT, "phase3a", "fixtures", "wii_user_s150.bin")
CHAIN = os.path.join(ROOT, "phase2f", "fixtures", "real", "game_chain_s232")           # 2F export of a DE s232 save
DE_TPL = os.path.join(ROOT, "work", "template", "bfsgame00.sav")
WORK = os.path.join(P3H, "work", "tests")
GUEST_IDS, GUEST_N = 0x1526F8, 0x152700        # DE v10 party block +0x20 / +0x28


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


def words(w):
    return list(struct.unpack_from(">3I", w, wii_save.GUESTS)), list(struct.unpack_from(">3I", w, wii_save.THUM_GUESTS))


def de_with_guests(de, ids):
    b = bytearray(de)
    struct.pack_into("<4HQ", b, GUEST_IDS, *(list(ids) + [0] * (4 - len(ids))), len(ids))
    return bytes(b)


@unittest.skipUnless(have(SLOT3, DE233), "issue-1 slot 03 / DE s233 fixture not present")
class Layout(unittest.TestCase):
    def test_wii_words_9_to_11_are_guests_not_members(self):
        w = rd(SLOT3)
        d = wii_save.decode_bytes(w)
        self.assertEqual(d["party"], [1, 2, 5, 4, 6])
        self.assertEqual(d["guests"], [42])
        self.assertEqual(words(w), ([42, 0, 0], [42, 0, 0]))          # party struct and its THUM copy
        self.assertEqual(canon.from_wii(w, T)["shared"]["guests"], [42])
        self.assertEqual(canon.unsupported_party(canon.from_wii(w, T)["shared"]), [])

    def test_de_guest_list_and_same_npc(self):
        de = rd(DE233)
        self.assertEqual((de_save.guests(de), de_save.guest_count(de)), ([42], 1))
        self.assertEqual(canon.from_de(de, T)["shared"]["guests"], [42])
        self.assertEqual(T["w_npc"][42]["name"], "Alvis")
        self.assertEqual(canon.guest_problems([42], T), [])

    def test_saves_without_guests_keep_their_canonical_state(self):
        for p in (W150, DE_TPL):
            if os.path.exists(p):
                b = rd(p)
                c = canon.from_wii(b, T) if b[:4] == b"USRD" else canon.from_de(b, T)
                self.assertNotIn("guests", c["shared"])

    def test_unknown_or_too_many_guests_are_refused(self):
        self.assertTrue(canon.guest_problems([0x7FFF], T))
        self.assertIn("keep 3", canon.guest_problems([42, 42, 42, 42], T)[0])


@unittest.skipUnless(have(SLOT3, DE_TPL), "issue-1 slot 03 not present")
class ReportedSlot(unittest.TestCase):
    def convert(self, name, wii=SLOT3):
        d = fresh(name)
        return xs.wii_to_de(xs.WiiToDeRequest(wii=wii, out=os.path.join(d, "o"), template=DE_TPL))

    def test_slot_3_converts_with_alvis_travelling_with_the_party(self):
        r = self.convert("slot3")
        de = rd(r.main_output)
        d = de_save.decode_bytes(de)
        self.assertEqual((d["story"], d["party"], d["guests"], d["guest_count"]), (170, [1, 2, 5, 4, 6], [42], 1))
        self.assertEqual(xs.readback_diffs(canon.from_wii(rd(SLOT3), T)["shared"], canon.from_de(de, T)["shared"]), [])

    def test_unchanged_return_to_the_wii_is_byte_identical(self):
        r = self.convert("slot3_rt")
        back = xs.de_to_wii_convert(xs.DeToWiiRequest(
            de=r.main_output, out=os.path.join(os.path.dirname(os.path.dirname(r.main_output)), "back"),
            sidecar=r.sidecar_path, current_wii=SLOT3))
        self.assertEqual(rd(back.main_output), rd(SLOT3))

    def test_3ds_transcode_carries_the_guest_words(self):
        x = xc3d.transcode(rd(SLOT3), "3ds")
        w = xc3d.transcode(x, "wii")
        self.assertEqual(words(w), ([42, 0, 0], [42, 0, 0]))
        self.assertEqual(canon.from_wii(w, T)["shared"]["guests"], [42])

    def test_party_change_in_the_de_keeps_the_guest_words(self):
        """3G zeroed words 9-11 whenever the party changed; only members are rewritten now."""
        r = self.convert("slot3_party")
        de = bytearray(rd(r.main_output))
        struct.pack_into("<2H", de, convert.PARTY, 2, 1)                      # Reyn leads
        p = wr(os.path.join(WORK, "slot3_party", "de_reordered.sav"), bytes(de))
        back = xs.de_to_wii_convert(xs.DeToWiiRequest(
            de=p, out=os.path.join(WORK, "slot3_party", "back"), sidecar=r.sidecar_path, current_wii=SLOT3))
        w = rd(back.main_output)
        self.assertEqual(wii_save.decode_bytes(w)["party"], [2, 1, 5, 4, 6])
        self.assertEqual(words(w), ([42, 0, 0], [42, 0, 0]))

    def test_guest_leaving_in_the_de_clears_the_wii_words(self):
        r = self.convert("slot3_leave")
        p = wr(os.path.join(WORK, "slot3_leave", "de_no_guest.sav"), de_with_guests(rd(r.main_output), []))
        back = xs.de_to_wii_convert(xs.DeToWiiRequest(
            de=p, out=os.path.join(WORK, "slot3_leave", "back"), sidecar=r.sidecar_path, current_wii=SLOT3))
        self.assertEqual(words(rd(back.main_output)), ([0, 0, 0], [0, 0, 0]))

    def test_unknown_npc_in_the_wii_words_is_refused(self):
        w = bytearray(rd(SLOT3))
        struct.pack_into(">I", w, wii_save.GUESTS, 0x7FFF)
        p = wr(os.path.join(WORK, "slot3_unknown", "monado03"), xc3d.fix_wii_checksums(bytes(w)))
        with self.assertRaises(Exception) as cm:
            self.convert("slot3_unknown_out", wii=p)
        self.assertIn("NPC 32767", str(cm.exception))

    def test_more_guests_than_the_wii_keeps_are_refused(self):
        r = self.convert("slot3_four")
        p = wr(os.path.join(WORK, "slot3_four", "de4.sav"), de_with_guests(rd(r.main_output), [42, 42, 42, 42]))
        with self.assertRaises(Exception) as cm:
            xs.de_to_wii_convert(xs.DeToWiiRequest(de=p, out=os.path.join(WORK, "slot3_four", "back"),
                                                   sidecar=r.sidecar_path, current_wii=SLOT3))
        self.assertIn("4 NPCs travel with the party", str(cm.exception))


@unittest.skipUnless(have(DE233, W150), "DE s233 / Wii s150 fixtures not present")
class DeToWii(unittest.TestCase):
    def test_de_guest_reaches_the_wii_and_returns_exactly(self):
        d = fresh("de233")
        r = xs.de_to_wii_convert(xs.DeToWiiRequest(de=DE233, out=os.path.join(d, "w"), base=W150, overflow="sidecar"))
        w = rd(r.main_output)
        self.assertEqual(words(w), ([42, 0, 0], [42, 0, 0]))
        self.assertEqual(canon.from_wii(w, T)["shared"]["guests"], [42])
        back = xs.wii_to_de(xs.WiiToDeRequest(wii=r.main_output, out=os.path.join(d, "back"),
                                              sidecar=r.sidecar_path, no_current_de=True))
        self.assertEqual(rd(back.main_output), rd(DE233))

    def test_wii_game_changing_the_guests_reaches_the_de(self):
        d = fresh("de233_wii_leave")
        r = xs.de_to_wii_convert(xs.DeToWiiRequest(de=DE233, out=os.path.join(d, "w"), base=W150, overflow="sidecar"))
        w = bytearray(rd(r.main_output))
        struct.pack_into(">3I", w, wii_save.GUESTS, 0, 0, 0)                   # Alvis leaves on the Wii
        struct.pack_into(">3I", w, wii_save.THUM_GUESTS, 0, 0, 0)
        p = wr(os.path.join(d, "played", "monado01"), xc3d.fix_wii_checksums(bytes(w)))
        back = xs.wii_to_de(xs.WiiToDeRequest(wii=p, out=os.path.join(d, "back"), sidecar=r.sidecar_path,
                                              no_current_de=True))
        de = rd(back.main_output)
        self.assertEqual((de_save.guests(de), de_save.guest_count(de)), ([], 0))
        self.assertNotIn("guests_kept_from_de", back.report["log"])


@unittest.skipUnless(have(os.path.join(CHAIN, "de_to_wii.sidecar.json"), os.path.join(CHAIN, "w_saved_by_wii_game")),
                     "2F s232 export chain not present")
class OlderExports(unittest.TestCase):
    """A DE -> Wii export by 2F-3G dropped the DE's guest list ([42] at story 232); a return keeps the DE's own list
    when the Wii session did not change it."""

    def ret(self, name, wii):
        d = fresh(name)
        return xs.wii_to_de(xs.WiiToDeRequest(wii=wii, out=os.path.join(d, "o"),
                                              sidecar=os.path.join(CHAIN, "de_to_wii.sidecar.json"),
                                              no_current_de=True))

    def test_unchanged_return_is_byte_identical_and_keeps_alvis(self):
        sc = scmod.load(rd(os.path.join(CHAIN, "de_to_wii.sidecar.json")).decode())
        r = self.ret("chain_unchanged", os.path.join(CHAIN, "w_export_2f"))
        self.assertEqual(rd(r.main_output), scmod.source_image(sc))
        self.assertEqual(r.report["log"]["guests_kept_from_de"], [42])

    def test_return_of_the_wii_games_save_keeps_alvis(self):
        r = self.ret("chain_played", os.path.join(CHAIN, "w_saved_by_wii_game"))
        de = rd(r.main_output)
        self.assertEqual((de_save.guests(de), de_save.guest_count(de)), ([42], 1))
        self.assertEqual(r.report["log"]["guests_kept_from_de"], [42])

    @unittest.skipUnless(have(SLOT3, DE_TPL), "issue-1 slot 03 not present")
    def test_wii_base_keeps_its_guests_when_an_older_de_export_lacked_them(self):
        """DE -> Wii return whose Wii -> DE export (made by 3G or older) did not carry the guests."""
        d = fresh("older_de_export")
        w = rd(SLOT3)
        de = de_with_guests(rd(xs.wii_to_de(xs.WiiToDeRequest(wii=SLOT3, out=os.path.join(d, "o"),
                                                              template=DE_TPL)).main_output), [])
        sc = scmod.make("wii_to_de", w, de, canon.from_wii(w, T), canon.from_de(de, T), names=("monado03", "de"))
        scp = wr(os.path.join(d, "older.sidecar.json"), scmod.dumps(sc).encode())
        dep = wr(os.path.join(d, "de.sav"), de)
        back = xs.de_to_wii_convert(xs.DeToWiiRequest(de=dep, out=os.path.join(d, "back"), sidecar=scp,
                                                      current_wii=SLOT3))
        self.assertEqual(rd(back.main_output), w)
        self.assertEqual(back.report["log"]["guests_kept_from_base"], [42])


RC3G = os.path.join(ROOT, "release_candidate_3G", "source")
DE_S232 = os.path.join(ROOT, "phase2f", "fixtures", "real", "s232_v10_monado.sav")
X3_USER = os.path.join(ROOT, "phase3a", "originals", "azahar_live", "00000001", "monado01")
HUB_3G = r'''
import json, os, sys, time
src, base, de, tpl_de, tpl_3ds, data = sys.argv[1:7]
sys.path[:0] = [os.path.join(src, "tools"), os.path.join(src, "phase3a", "src"), os.path.join(src, "phase3b", "src")]
os.environ["XCCONV_DATA"] = data
from xcsync import store, scan, sync
hub = store.Hub.create(os.path.join(base, "Xenoblade Sync"))
for n, plat in (("Windows desktop", "de"), ("Odin 2 Mini", "wii"), ("New 3DS", "3ds")):
    inc = os.path.join(base, "syncthing", n.replace(" ", "_"))
    os.makedirs(os.path.join(inc, ".stfolder"))
    hub.add_device(n, plat, incoming=inc)
hub.add_template("de", tpl_de)
hub.add_template("3ds", tpl_3ds)
p = os.path.join(base, "syncthing", "Windows_desktop", "bfsgame00.sav")
with open(p, "wb") as f:
    f.write(open(de, "rb").read())
t = time.time() - 60
os.utime(p, (t, t))
r = sync.sync(hub, scan.scan(hub, delay=0, settle=0.5), delay=0)
print(json.dumps({"complete": r.complete, "message": r.message, "version": sys.modules["xcservice"].scmod.CONVERTER_VERSION}))
'''


@unittest.skipUnless(have(RC3G, DE_S232, DE_TPL, X3_USER), "3G release source / hub fixtures not present")
class HubOlderHistory(unittest.TestCase):
    """A Sync Hub history written by the 3G release (its Wii output lacks Alvis), synced on by 3H: the Wii session did
    not change the guests, so the DE keeps Alvis and the hub's audit accepts that one difference."""

    def test_wii_session_on_a_3g_generation_keeps_alvis_in_the_de(self):
        sys.path.insert(0, os.path.join(ROOT, "phase3b", "tests"))
        import hubfix as H
        from xcsync import scan, store, sync
        base = fresh("hub_3g_history")
        r = subprocess.run([sys.executable, "-c", HUB_3G, RC3G, base, DE_S232, DE_TPL, X3_USER,
                            os.path.join(ROOT, "data")], capture_output=True, text=True)
        first = json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {"stderr": r.stderr[-3000:]}
        self.assertTrue(first.get("complete"), first)
        self.assertEqual(first["version"], "3G-rc1")
        hub = store.Hub.open(os.path.join(base, "Xenoblade Sync"))
        g = hub.current_generation()[1]
        w = rd(os.path.join(g["_dir"], *g["outputs"]["wii"]["main"].split("/")))
        self.assertEqual(wii_save.guests(w), [])                       # the 3G export left Alvis out
        H.put(os.path.join(base, "syncthing", "Odin_2_Mini", "monado01"), H.play_wii(w, flags=3, skip=30))
        res = sync.sync(hub, scan.scan(hub, delay=0, settle=0.5), delay=0)
        self.assertTrue(res.complete, res.message)
        g = hub.current_generation()[1]
        de = rd(os.path.join(g["_dir"], *g["outputs"]["de"]["main"].split("/")))
        self.assertEqual((de_save.guests(de), de_save.guest_count(de)), ([42], 1))
        self.assertEqual(de_save.decode_bytes(de)["story"], 232)


if __name__ == "__main__":
    unittest.main()
