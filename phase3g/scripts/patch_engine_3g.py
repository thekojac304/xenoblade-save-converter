"""Phase 3G engine fix (GitHub issue 1): Wii/3DS skill-link row order, and Fiora-8 skill trees with mirrored Fiora-3 ids.

G1  The six skill-link rows of a Wii/3DS character record (+0x1F4 + 13 * (5 + j)) hold the other main characters in
    the games' own order Shulk, Reyn, Dunban, Sharla, Melia, Riki, Fiora (Fiora's single row last, character 3 or 8
    by era). Since Phase 2C the engine read and wrote them in id order. Wii -> DE refused any save with skills linked
    from a character after Reyn ("unresolved mappings: ['char:skill_link_row']"); DE -> Wii/3DS put links and unlocked
    slots in other characters' rows without an error. Evidence: phase3g/scripts/link_order_evidence.py.
    Saves written by 3F-rc1 or older keep id-order rows; they are recognised by their linked skill ids and read that
    way (canon.wii_link_sources), so a return of an older export is not refused.
G2  A genuine Wii save at scenario 332 shows Fiora-8's tree 0 as [51, 52, 178, 179]: nodes learned before she left
    keep their Fiora-3 ids (record 3 -> 8 mirror), later nodes get her own ids. The DE keeps learned COUNTS (and seeds
    them from record 3 itself at the rejoin), so phase2c.SKILL_ID_ALT = {8: 50} lets the skill-tree check accept
    them. Link rows never accept them (no evidence for Fiora-3 ids in a post-rejoin link row).
G3  de_to_wii re-synced Fiora's mirrored skill object (records 3/8) whenever the two copies differed. Genuine Wii
    saves can differ by one link-state or pad byte between them; the sync now runs only when this conversion changed
    the active record's skill object, so an unchanged Wii -> DE -> Wii return keeps the Wii's bytes.
G1b When a character's linked skills fit both orders (no links, or only links from Shulk/Reyn), the unlocked slots
    decide: a row holding more unlocked slots than its pair's affinity allows (Wii flag 0x29 + pair) cannot be the
    games' layout, so if only the games' order shows such a row the record is read in id order. In genuine saves the
    games' order never shows one (phase3g/logs/legacy_layout_survey.json); the 3B Sync Hub cycle's Wii and 3DS game
    saves of a 3B export (Shulk, no links) are recognised this way, and their return keeps the DE's link unlocks.

Usage: python phase3g/scripts/patch_engine_3g.py [root]   (idempotent; default root = this research folder)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(HERE, "..", ".."))
TOOLS = os.path.join(ROOT, "tools")


def patch(name, old, new, done=None):
    """Replace old by new once. done: text that shows this edit (possibly refined by a later one) is in place."""
    p = os.path.join(TOOLS, name)
    s = open(p, encoding="utf-8").read()
    if new in s or (done is not None and done in s):
        print("already", name)
        return
    n = s.count(old)
    if n != 1:
        sys.exit(f"{name}: expected 1 occurrence, found {n}: {old[:90]!r}")
    open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("patched", name)


# --- canon: the one definition of the Wii/3DS link-row order ---------------------------------------------------------
patch("canon.py", '''FIORA_ERA = 275
''', '''FIORA_ERA = 275
# Phase 3G (G1): Wii/3DS skill-link rows 5..10 (record +0x1F4 + 13 * (5 + j)) hold the other six main characters in the
# games' own order Shulk, Reyn, Dunban, Sharla, Melia, Riki, Fiora - NOT id order (2C..3F assumed id order). Evidence
# (phase3g/scripts/link_order_evidence.py): in genuine Wii saves every linked skill sits in its source character's row
# and every row's unlocked slots stay within that pair's affinity; the 3DS game's own re-derivation in
# x3_s291_azahar_x5_game_save raised exactly the rows whose partner in this order has a higher affinity. Fiora's
# single row is character 3's or 8's by era (main_chars).
WII_LINK_ORDER = (1, 2, 4, 5, 7, 6)


def _links_fit(rows, order):
    return all(v == 0 or (src - 1) * 25 < v <= src * 25
               for j, src in enumerate(order) for v, _ in rows[5 + j]["nodes"])


def wii_link_sources(k, mc, rows=None):
    """Source character of each of character k's Wii/3DS skill-link rows 5..10 (mc = main_chars of the scenario).
    rows (the record's decoded skill_rows): a record written by converter 3F-rc1 or older (rows in id order) is
    recognised by its linked skill ids and read in that order; records the games wrote, and every record this
    version writes, use WII_LINK_ORDER."""
    fiora = 8 if 8 in mc else 3
    order = [x for x in WII_LINK_ORDER + (fiora,) if x != k]
    if rows is not None and not _links_fit(rows, order):
        legacy = [x for x in mc if x != k]
        if _links_fit(rows, legacy):
            return legacy
    return order
''', done="WII_LINK_ORDER = (1, 2, 4, 5, 7, 6)")
patch("canon.py",
      '''        others = [x for x in mc if x != k]   # link rows 5..10: the other six in id order (Fiora's row shared by 3/8)
''',
      '''        others = wii_link_sources(k, mc, c["skill_rows"])   # link rows 5..10 (Phase 3G: see WII_LINK_ORDER)
''', done='others = wii_link_sources(k, mc, c["skill_rows"]')

# --- phase2c (Wii -> DE plan and checks) ------------------------------------------------------------------------------
patch("phase2c.py", '''SKILL_ID_ALT = {}
''', '''# Phase 3G (G2): a genuine Wii save at scenario 332 has Fiora-8's tree 0 = [51, 52, 178, 179] - nodes she learned
# before she left keep their Fiora-3 ids (51+), later nodes get her own (176+). The DE stores learned counts and seeds
# them from record 3 at the rejoin, so the count is exact. Skill trees only; link rows never use this.
SKILL_ID_ALT = {8: 50}
''')
patch("phase2c.py", '''        # skill links: rows 5-10 = other main characters 1..7 (excl. self) in ID order (verified vs pair affinity)
        others = [x for x in mc if x != k]
''', '''        # skill links: rows 5-10 = the other six main characters in the games' order (Phase 3G: canon.WII_LINK_ORDER;
        # 2C..3F read them in id order)
        others = canon.wii_link_sources(k, mc, c["skill_rows"])
''', done='others = canon.wii_link_sources(k, mc, c["skill_rows"]')
patch("phase2c.py", '''            salt = SKILL_ID_ALT.get(src)
            ok = all(v == 0 or sbase < v <= sbase + 25 or (salt is not None and salt < v <= salt + 25) for v in ids)
''', '''            ok = all(v == 0 or sbase < v <= sbase + 25 for v in ids)
''')
patch("phase2c.py", '''"C:0x80268AB0(6 rows) D:affinity 13/14"''', '''"C:0x80268AB0(6 rows) D:3G link order + affinity"''')

# --- de_to_wii (DE -> Wii/3DS writer): always the games' order --------------------------------------------------------
patch("de_to_wii.py", '''        # skill links: rows 5..10 = the other six main characters in id order (Fiora's row shared by 3 and 8)
        others = [x for x in mc if x != k]
''', '''        # skill links: rows 5..10 = the other six main characters in the games' order (Phase 3G: canon.WII_LINK_ORDER).
        # A changed character on a base written by 3F-rc1 or older (rows in id order) is rewritten in the games'
        # order; its base state bytes belong to other rows, so none counts as 'same'. An unchanged character keeps
        # the base's exact bytes (above), as before.
        others = canon.wii_link_sources(k, mc)
        base_order = canon.wii_link_sources(k, mc, wii_save.decode_char(base, k)["skill_rows"])
''', done='base_order = canon.wii_link_sources(k, mc, wii_save.decode_char(base, k)["skill_rows"]')
patch("de_to_wii.py", '''    if img.b[o3 + 0x1F4:o3 + 0x2A0] != img.b[o8 + 0x1F4:o8 + 0x2A0]:
        img.raw(dst_o + 0x1F4, bytes(img.b[src_o + 0x1F4:src_o + 0x2A0]))
''', '''    # Phase 3G (G3): only when this conversion changed the active record's skill object. Genuine Wii saves can differ
    # by a link-state or pad byte between the two copies (issue-1 saves: record 8 +0x23A, record 3 +0x283); that is
    # the game's own state, and an unchanged return must keep the Wii's bytes.
    if img.b[src_o + 0x1F4:src_o + 0x2A0] != base[src_o + 0x1F4:src_o + 0x2A0] and \\
            img.b[o3 + 0x1F4:o3 + 0x2A0] != img.b[o8 + 0x1F4:o8 + 0x2A0]:
        img.raw(dst_o + 0x1F4, bytes(img.b[src_o + 0x1F4:src_o + 0x2A0]))
''')
patch("de_to_wii.py", '''            same = unl == bc["link_unlock"].get(src, bc["link_unlock"].get(str(src))) and \\
''', '''            same = base_order == others and unl == bc["link_unlock"].get(src, bc["link_unlock"].get(str(src))) and \\
''')

# --- G1b: unlocked slots vs pair affinity decide when the linked skills fit both orders -------------------------------
patch("canon.py", '''def wii_link_sources(k, mc, rows=None):
    """Source character of each of character k's Wii/3DS skill-link rows 5..10 (mc = main_chars of the scenario).
    rows (the record's decoded skill_rows): a record written by converter 3F-rc1 or older (rows in id order) is
    recognised by its linked skill ids and read in that order; records the games wrote, and every record this
    version writes, use WII_LINK_ORDER."""
    fiora = 8 if 8 in mc else 3
    order = [x for x in WII_LINK_ORDER + (fiora,) if x != k]
    if rows is not None and not _links_fit(rows, order):
        legacy = [x for x in mc if x != k]
        if _links_fit(rows, legacy):
            return legacy
    return order
''', '''WII_PAIR = {p: i for i, p in enumerate((a, b) for a in range(1, 8) for b in range(a + 1, 8))}


def wii_link_slots(wii):
    """slots(a, b): unlocked link slots the pair's affinity allows on the Wii/3DS, min(5, 1 + affinity // 1000).
    Affinity = 16-bit flag 0x29 + pair index, pairs (1,2)=0 .. (6,7)=20; Fiora's two forms share character 3's."""
    def slots(a, b):
        a, b = (3 if a == 8 else a), (3 if b == 8 else b)
        return min(5, 1 + fm.wii_get(wii, 0x29 + WII_PAIR[(min(a, b), max(a, b))]) // 1000)
    return slots


def _rows_over(rows, order, k, slots):
    return sum(1 for j, src in enumerate(order) if sum(1 for n in rows[5 + j]["nodes"] if n[1]) > slots(k, src))


def wii_link_sources(k, mc, rows=None, slots=None):
    """Source character of each of character k's Wii/3DS skill-link rows 5..10 (mc = main_chars of the scenario).
    rows (the record's decoded skill_rows): a record written by converter 3F-rc1 or older (rows in id order) is
    recognised by its linked skill ids and read in that order; when the links fit both orders, slots (wii_link_slots
    of the same save) decides: a row with more unlocked slots than its pair's affinity allows cannot be the games'
    layout (G1b). Records the games wrote, and every record this version writes, use WII_LINK_ORDER."""
    fiora = 8 if 8 in mc else 3
    order = [x for x in WII_LINK_ORDER + (fiora,) if x != k]
    if rows is None:
        return order
    legacy = [x for x in mc if x != k]
    if not _links_fit(rows, legacy):
        return order
    if not _links_fit(rows, order):
        return legacy
    if slots is not None and _rows_over(rows, order, k, slots) and not _rows_over(rows, legacy, k, slots):
        return legacy
    return order
''')
patch("canon.py",
      '''        others = wii_link_sources(k, mc, c["skill_rows"])   # link rows 5..10 (Phase 3G: see WII_LINK_ORDER)
''',
      '''        others = wii_link_sources(k, mc, c["skill_rows"], wii_link_slots(wii))   # rows 5..10 (3G: WII_LINK_ORDER)
''')
patch("phase2c.py", '''        others = canon.wii_link_sources(k, mc, c["skill_rows"])
''', '''        others = canon.wii_link_sources(k, mc, c["skill_rows"], canon.wii_link_slots(d_wii))
''')
patch("de_to_wii.py",
      '''        base_order = canon.wii_link_sources(k, mc, wii_save.decode_char(base, k)["skill_rows"])
''',
      '''        base_order = canon.wii_link_sources(k, mc, wii_save.decode_char(base, k)["skill_rows"],
                                            canon.wii_link_slots(base))
''')
print("done")
