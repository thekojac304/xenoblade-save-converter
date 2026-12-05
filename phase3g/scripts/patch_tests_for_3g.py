"""Phase 3G: earlier tests that pinned the old skill-link row order (G1) or the Fiora-8 refusal (G2) now pin the 3G
behaviour. Every other assertion is kept. The 3F versions are kept in phase3g/docs/previous_tests_3F. Idempotent.

  * 3C metadata (2 tests): they compare with the frozen 3B engine, which reads skill-link rows in id order. The 3B
    engine is now given the same Wii save with its link rows in its own layout (id_order_rows), so the comparison
    still covers item metadata only.
  * 3D characters: Fiora-3 skill ids in Fiora-8's skill TREE are what the Wii game itself writes (genuine save,
    GitHub issue 1), so they convert with the learned count kept; in a LINK row they are still refused.
  * 3F Fiora: the 3DS game played the 3F export (link rows in id order); the 3G hub output equals it except in the
    skill-link rows (and the section CRCs over them). The rest of the test (the played save comes back) is unchanged.

  python phase3g/scripts/patch_tests_for_3g.py
"""
import os
import shutil

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
KEEP = os.path.join(ROOT, "phase3g", "docs", "previous_tests_3F")


def sub(rel, pairs):
    p = os.path.join(ROOT, rel)
    keep = os.path.join(KEEP, os.path.basename(rel))
    if not os.path.exists(keep):
        os.makedirs(KEEP, exist_ok=True)
        shutil.copyfile(p, keep)
    s = open(p, encoding="utf-8").read()
    for a, b in pairs:
        if b in s:
            continue
        assert s.count(a) == 1, (rel, a[:80])
        s = s.replace(a, b)
    open(p, "w", encoding="utf-8", newline="").write(s)
    print("ok", rel)


# ---- 3C metadata: the frozen 3B engine gets the rows in its own (id-order) layout
sub(os.path.join("phase3c", "tests", "test_phase3c_metadata.py"), [
    ('''def shared(img):
''', '''def id_order_rows(w):
    """Phase 3G: the frozen 3B engine reads skill-link rows 5..10 in id order (the layout 2C..3F wrote); this engine
    writes the games' order (canon.WII_LINK_ORDER). The same rows, moved to the 3B layout (node bytes only, as the
    engine writes them), so the 3B comparison still covers item metadata only."""
    import flagmap as fm
    import wii_save
    import xc3d
    b = bytearray(w)
    mc = canon.main_chars(fm.wii_get(w, 0x20))
    for k in mc:
        o = wii_save.CHAR_BASE + wii_save.CHAR_SIZE * k + 0x1F4 + 13 * 5 + 2
        nodes = {src: bytes(b[o + 13 * j:o + 13 * j + 10]) for j, src in enumerate(canon.wii_link_sources(k, mc))}
        for j, src in enumerate(x for x in mc if x != k):
            b[o + 13 * j:o + 13 * j + 10] = nodes[src]
    return xc3d.fix_wii_checksums(bytes(b))


def shared(img):
'''),
    ('''        p = H.put(os.path.join(self.d, "replaced_b3", "monado01"), w)
''', '''        p = H.put(os.path.join(self.d, "replaced_b3", "monado01"), id_order_rows(w))     # 3G: 3B row layout
'''),
    ('''        p = H.put(os.path.join(self.d, "net_b3", "monado01"), w)
''', '''        p = H.put(os.path.join(self.d, "net_b3", "monado01"), id_order_rows(w))          # 3G: 3B row layout
'''),
])

# ---- 3D characters: G2
sub(os.path.join("phase3d", "tests", "test_phase3d_characters.py"), [
    ('''    def test_foreign_skill_ids_in_the_active_fiora_are_refused(self):
        """Record 8 after the rejoin holding Fiora-3 skill ids (51-75) is not guessed at: refused."""
        d = fresh("adv_ids")
        b = bytearray(rd(to_wii(de(291), os.path.join(d, "src")).main_output))
        for k in (3, 8):
            o = CHAR_BASE + CHAR_SIZE * k + 0x1F4 + 2
            b[o] = 51
        p = os.path.join(d, "w")
        open(p, "wb").write(xc3d.fix_wii_checksums(bytes(b)))
        out = os.path.join(d, "o")
        self.refused(lambda: xs.wii_to_de(xs.WiiToDeRequest(wii=p, out=out, template=H.DE_TPL)), out)
''', '''    def test_foreign_skill_ids_in_the_active_fiora_are_refused(self):
        """Record 8 after the rejoin holding Fiora-3 skill ids (51-75). Phase 3G (G2): in a skill TREE this is what
        the Wii game writes itself (genuine save, GitHub issue 1: nodes learned before she left keep their Fiora-3
        ids), so it converts with the learned count kept; in a LINK row it is still not guessed at: refused."""
        d = fresh("adv_ids")
        src = rd(to_wii(de(291), os.path.join(d, "src")).main_output)
        b = bytearray(src)
        for k in (3, 8):
            o = CHAR_BASE + CHAR_SIZE * k + 0x1F4 + 2
            b[o] = 51
        p = os.path.join(d, "w")
        open(p, "wb").write(xc3d.fix_wii_checksums(bytes(b)))
        r = xs.wii_to_de(xs.WiiToDeRequest(wii=p, out=os.path.join(d, "o"), template=H.DE_TPL))
        self.assertEqual(shared(r.main_output)["characters"][8]["skill_learned"],
                         shared(de(291))["characters"][8]["skill_learned"])
        b = bytearray(src)
        b[CHAR_BASE + CHAR_SIZE * 1 + 0x1F4 + 13 * 10 + 2] = 53        # Shulk's Fiora row (last): a Fiora-3 id
        p = os.path.join(d, "w_link")
        open(p, "wb").write(xc3d.fix_wii_checksums(bytes(b)))
        out = os.path.join(d, "o_link")
        self.refused(lambda: xs.wii_to_de(xs.WiiToDeRequest(wii=p, out=out, template=H.DE_TPL)), out)
'''),
])

# ---- 3F Fiora: the played 3F export differs from the 3G hub output in the link rows only
sub(os.path.join("phase3f", "tests", "test_phase3f_fiora.py"), [
    ('''        self.assertEqual(fx.out("3ds"), rd(X3_EXPORT))
''', '''        # Phase 3G: the 3DS game played the 3F export (skill-link rows in id order); the 3G output writes the games'
        # order (G1), so the two differ in those rows and the section CRCs over them, nowhere else
        a, b = (xc3d.transcode(xc3d.unpack(x), "wii") for x in (fx.out("3ds"), rd(X3_EXPORT)))
        links = [(wii_save.CHAR_BASE + wii_save.CHAR_SIZE * k + 0x1F4 + 13 * 5,
                  wii_save.CHAR_BASE + wii_save.CHAR_SIZE * k + 0x1F4 + 13 * 11) for k in range(1, 9)]
        crcs = {hdr + 0xE + i for _, hdr, _, _ in wii_save.SECTIONS for i in (0, 1)}
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        self.assertEqual(len(a), len(b))
        self.assertTrue(diff)
        self.assertEqual([i for i in diff if i not in crcs and not any(lo <= i < hi for lo, hi in links)], [])
        self.assertEqual(canon.jsonable(_hub_sh(fx.out("3ds"))["characters"]),
                         canon.jsonable(_hub_sh(rd(X3_EXPORT))["characters"]))
'''),
])
