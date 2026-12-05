"""Phase 3H engine fix (L-R, GitHub issue 1 slot 03): NPCs travelling with the party ("guests").

H1  The Wii party struct (game object +0x1F98) holds 12 words: 0-2 battle party, 3-8 reserve, 9-11 the guest list the
    script command makeGuestParty writes (FLD_npclist ids, 0 = empty). Since Phase 2A the decoder read all 12 words as
    party members, so the reported slot (42 = Alvis in word 9, scenario 170) was refused as "party member(s) [42]".
    wii_save now reads members from words 0-8 and the guests from words 9-11.
H2  The DE keeps the same list, from the same script command: party block +0x20 (u16 ids, kept in order, empty slots
    skipped) with a u64 count at +0x28 (de_save.guests). The ids are the same FLD_npclist rows (every named Wii row has
    the same name under the same DE id). canon carries them as shared["guests"] (present only when the list is not
    empty, so the canonical state of every save without guests is unchanged). Ids that are not the same NPC in both
    tables, and DE lists longer than the Wii's three words, are refused (canon.guest_problems).
H3  Wii -> DE writes the list (convert.write_guests); DE -> Wii/3DS writes words 9-11 and their THUM copy (+0x58).
    Before 3H a DE -> Wii export dropped the DE's list (DE saves at story 232-241 hold [42]) and zeroed words 9-11
    whenever the party changed; members are now written to words 0-8 only.
H4  Returns (sidecar): a game session that did not change the list keeps the destination save's own list - an export
    by 3G or older dropped it (DE -> Wii) or carried the template's (Wii -> DE). The read-backs (xcservice) and the
    Sync Hub audit accept exactly that difference ("guests_kept_from_de" / "guests_kept_from_base" in the log).
Evidence: phase3h/scripts/guest_evidence.py -> phase3h/logs/guest_evidence.json.

Usage: python phase3h/scripts/patch_engine_3h.py [root]   (idempotent; default root = this research folder)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(HERE, "..", ".."))


def patch(name, old, new, done=None):
    """Replace old by new once (name relative to the root). done: text showing this edit is already in place."""
    p = os.path.join(ROOT, name)
    s = open(p, encoding="utf-8").read()
    if new in s or (done is not None and done in s):
        print("already", name)
        return
    n = s.count(old)
    if n != 1:
        sys.exit(f"{name}: expected 1 occurrence, found {n}: {old[:90]!r}")
    open(p, "w", encoding="utf-8", newline="").write(s.replace(old, new))
    print("patched", name)


# --- H1 wii_save: members = words 0-8, guests = words 9-11 ------------------------------------------------------------
patch("tools/wii_save.py", '''PARTY = 0xD1FE                   # u16 per member, stride 4 (game object +0x1F9E)
''', '''PARTY = 0xD1FE                   # u16 per member, stride 4 (game object +0x1F9E)
# Phase 3H (L-R): the party struct (game object +0x1F98) holds 12 u32 words. Words 0-8 are members (3 battle + 6
# reserve: validator 0x8009ED98, lookup 0x8009ED1C); words 9-11 are the GUEST list, written only by the script command
# makeGuestParty (0x80049F84): FLD_npclist ids of NPCs travelling with the party (42 = Alvis), 0 = empty. The THUM
# header keeps a copy of all 12 words at +0x34 (guests at +0x58). Evidence: phase3h/scripts/guest_evidence.py.
PARTY_MEMBERS = 9
GUESTS, THUM_GUESTS, GUEST_WORDS = 0xD220, 0x58, 3
''')
patch("tools/wii_save.py", '''def decode(path):
    return decode_bytes(load(path), path)
''', '''def guests(d):
    """Phase 3H: NPC ids travelling with the party (party words 9-11 in order, empty words skipped)."""
    return [g for g in (be("I", d, GUESTS + 4 * i) for i in range(GUEST_WORDS)) if g]


def decode(path):
    return decode_bytes(load(path), path)
''')
patch("tools/wii_save.py", '''    party = [be("H", d, PARTY + 4 * i) for i in range(12)]
''', '''    party = [be("H", d, PARTY + 4 * i) for i in range(PARTY_MEMBERS)]     # Phase 3H: words 9-11 are guests
''')
patch("tools/wii_save.py", '''        "party": [p for p in party if p],
''', '''        "party": [p for p in party if p], "guests": guests(d),
''')

# --- H2 de_save: the DE guest list ------------------------------------------------------------------------------------
patch("tools/de_save.py", '''def decode(path):
    with open(path, "rb") as f:
        return decode_bytes(f.read(), path)
''', '''def guest_count(d):
    """Phase 3H (L-R): number of NPCs travelling with the party (v10 party block +0x28, u64; set by makeGuestParty
    0x515290 -> 0xB8360, save data +0x154608). The v7 block was not examined: 0."""
    L = layout(d)
    return le("Q", d, L["party"] + 0x28) if L["version"] == 10 else 0


def guests(d):
    """Phase 3H: their FLD_npclist ids (party block +0x20, u16 x 4 slots, in order; slots past the count are ignored)."""
    L = layout(d)
    return [le("H", d, L["party"] + 0x20 + 2 * i) for i in range(4)][:guest_count(d)]


def decode(path):
    with open(path, "rb") as f:
        return decode_bytes(f.read(), path)
''')
patch("tools/de_save.py", '''        "party": [le("H", d, L["party"] + 2 * i) for i in range(12)][:party_n],
''', '''        "party": [le("H", d, L["party"] + 2 * i) for i in range(12)][:party_n],
        "guests": guests(d), "guest_count": guest_count(d),
''')

# --- H2 phase2c tables + canon ----------------------------------------------------------------------------------------
patch("tools/phase2c.py", '''        "d_equip": rows(d, "ITM_equiplist"), "d_wpn": rows(d, "ITM_wpnlist"), "w_link": rows(w, "BTL_PSVlink"),
    }
''', '''        "d_equip": rows(d, "ITM_equiplist"), "d_wpn": rows(d, "ITM_wpnlist"), "w_link": rows(w, "BTL_PSVlink"),
        # Phase 3H: NPCs that travel with the party as guests (canon.guest_problems)
        "w_npc": {r["id"]: r for r in w.get("FLD_npclist", {}).get("rows", [])},
        "d_npc": {r["id"]: r for r in d.get("FLD_npclist", {}).get("rows", [])},
        "d_npc_name": {r["id"]: r["name"] for r in d.get("gb:FLD_npclist_ms", {}).get("rows", [])},
        "d_npc_model": {r["id"]: r.get("model", "") for r in d.get("KP_list", {}).get("rows", [])},
    }
''')
patch("tools/canon.py", '''def unsupported_party(shared):''', '''# Phase 3H (L-R): NPCs travelling with the party ("guests", script command makeGuestParty in both games): Wii party
# words 9-11, DE party block +0x20 / count +0x28. Ids are FLD_npclist rows, which the DE kept from the Wii table.
GUEST_SLOTS = 3


def guest_problems(guests, T):
    """Reasons a guest list cannot be carried between the games (refused, never guessed): more than the Wii's three
    words, or an id that is not the same NPC in both FLD_npclist tables - same name (rows with a text name), else the
    same model. Evidence: phase3h/scripts/guest_evidence.py."""
    out = []
    if len(guests) > GUEST_SLOTS:
        out.append(f"{len(guests)} NPCs travel with the party; the Wii/3DS games keep {GUEST_SLOTS}")
    wn, dn = T.get("w_npc") or {}, T.get("d_npc") or {}
    for g in guests:
        w, d = wn.get(g), dn.get(g)
        named = bool(w) and not str(w["name"]).isdigit()
        same = bool(w and d) and (
            (named and (T.get("d_npc_name") or {}).get(d["name"]) == w["name"]) or
            (not named and bool(w["resource"]) and
             ((T.get("d_npc_model") or {}).get(d["resource"]) or "")[:6] == w["resource"][:6]))
        if not same:
            out.append(f"NPC {g}{' (' + w['name'] + ')' if named else ''} travels with the party but is not the same "
                       "character in both games' NPC tables")
    return out


def unsupported_party(shared):''')
patch("tools/canon.py", '''    _stored_gear(shared, "wii", wii, T, ir)
''', '''    _stored_gear(shared, "wii", wii, T, ir)
    if ir["guests"]:                 # Phase 3H: only when present (saves without guests keep their canonical state)
        shared["guests"] = list(ir["guests"])
''')
patch("tools/canon.py", '''    _stored_gear(shared, "de", de, T)
''', '''    _stored_gear(shared, "de", de, T)
    if d["guests"]:                  # Phase 3H
        shared["guests"] = list(d["guests"])
''')

# --- H3 Wii -> DE (convert) -------------------------------------------------------------------------------------------
patch("tools/convert.py", '''def convert_misc(img, tpl, ir, plan, wii, log):''', '''def write_guests(img, guests):
    """Phase 3H (L-R): the DE guest list (party block +0x20: u16 ids in order; +0x28: u64 count). A template already
    holding this list is left byte for byte (the DE leaves stale ids past the count)."""
    if de_save.guests(bytes(img.b)) != list(guests):
        img.raw(PARTY + 0x20, struct.pack("<4HQ", *(list(guests) + [0] * (4 - len(guests))), len(guests)))


def convert_misc(img, tpl, ir, plan, wii, log):''')
patch("tools/convert.py", '''                           "and character 8 from 275)")
    # Phase 3E (3D defect D2)''', '''                           "and character 8 from 275)")
    # Phase 3H (L-R): NPCs travelling with the party (Wii party words 9-11) - carried, or refused when not the same NPC
    guests = ir["guests"] if "party_check" in features else None
    if guests:
        import canon
        if canon.guest_problems(guests, T):
            raise ConvertError("; ".join(canon.guest_problems(guests, T)))
    # Phase 3E (3D defect D2)''')
patch("tools/convert.py", '''    convert_characters(img, tpl, ir, plan, T, log, "all_characters" in features)
''', '''    convert_characters(img, tpl, ir, plan, T, log, "all_characters" in features)
    if guests is not None:           # Phase 3H
        write_guests(img, guests)
''')
patch("tools/convert.py", '''    fail, touched = verify_bytes(out, tpl, ir, plan, state, img, T, extra)
''', '''    fail, touched = verify_bytes(out, tpl, ir, plan, state, img, T, extra)
    if guests is not None and de_save.guests(out) != guests:      # Phase 3H
        fail.append("guests")
''')

# --- H3 DE -> Wii (de_to_wii) -----------------------------------------------------------------------------------------
patch("tools/de_to_wii.py", '''          overflow="refuse", instances=None):''', '''          overflow="refuse", instances=None, exported_de=None):''')
patch("tools/de_to_wii.py", '''    one bought after the old one was sold - is encoded fresh. None = the 3B rule (same slot and same content)."""''',
      '''    one bought after the old one was sold - is encoded fresh. None = the 3B rule (same slot and same content).
    exported_de (Phase 3H): the DE save the sidecar's Wii -> DE export wrote (a return); NPCs travelling with the party
    that the DE session did not change keep the Wii base's own list."""''')
patch("tools/de_to_wii.py", '''                        "character 8 from 275)")
    for k, c in s["characters"].items():''', '''                        "character 8 from 275)")
    # Phase 3H (L-R): NPCs travelling with the party -> Wii party words 9-11
    if de_save.guest_count(de) > canon.GUEST_SLOTS:
        problems.append(f"{de_save.guest_count(de)} NPCs travel with the party; the Wii/3DS games keep "
                        f"{canon.GUEST_SLOTS}")
    else:
        problems += canon.guest_problems(s.get("guests", []), T)
    for k, c in s["characters"].items():''')
patch("tools/de_to_wii.py", '''    if s["party"] != sb["party"]:
        for i, p in enumerate(party):
            img.put(PARTY + 4 * i, "H", p)
''', '''    if s["party"] != sb["party"]:
        for i, p in enumerate(party[:wii_save.PARTY_MEMBERS]):   # Phase 3H: words 9-11 are the guests (below)
            img.put(PARTY + 4 * i, "H", p)
    # Phase 3H (L-R): NPCs travelling with the party -> words 9-11 and their THUM copy. A return keeps the Wii's own
    # list when the DE session did not change it (an export by 3G or older carried the DE template's list)
    g, gb = s.get("guests", []), sb.get("guests", [])
    if g != gb:
        if exported_de is not None and de_save.guests(exported_de) == g:
            log["guests_kept_from_base"] = gb
        else:
            for i in range(wii_save.GUEST_WORDS):
                v = g[i] if i < len(g) else 0
                img.put(wii_save.GUESTS + 4 * i, "I", v)
                img.put(wii_save.THUM_GUESTS + 4 * i, "I", v)
''')

# --- H4 returns: reimport three-way, read-backs, Sync Hub audit -------------------------------------------------------
patch("tools/reimport.py", '''import sidecar as scmod
''', '''import sidecar as scmod
import wii_save
''')
patch("tools/reimport.py", '''        log["result"] = "Wii unchanged since export: the DE save is restored byte for byte"
        return template, log
''', '''        log["result"] = "Wii unchanged since export: the DE save is restored byte for byte"
        _guests_note(template, cur_wii, log)
        return template, log
''')
patch("tools/reimport.py", '''    stored_gear_three_way(b, template, exp_wii, cur_wii, T, log)
''', '''    stored_gear_three_way(b, template, exp_wii, cur_wii, T, log)
    guests_three_way(b, template, exp_wii, cur_wii, log)
''')
patch("tools/reimport.py", '''def stored_gear_three_way(''', '''def guests_three_way(b, template, exp_wii, cur_wii, log):
    """Phase 3H (L-R): NPCs travelling with the party. When the Wii session did not change them, the DE save keeps its
    own list (an export by 3G or older dropped it on the Wii side); otherwise the Wii's list (convert.build) stands."""
    if wii_save.guests(exp_wii) != wii_save.guests(cur_wii):
        return
    o = convert.PARTY + 0x20
    b[o:o + 0x10] = template[o:o + 0x10]
    _guests_note(template, cur_wii, log)


def _guests_note(template, cur_wii, log):
    if de_save.guests(template) != wii_save.guests(cur_wii):
        log["guests_kept_from_de"] = de_save.guests(template)


def stored_gear_three_way(''')
patch("tools/xcservice.py", '''    if hard:
        raise Refused(f"independent read-back differs from the Wii state: {hard[:5]}")''', '''    if "guests_kept_from_de" in log:     # Phase 3H: guests the Wii session did not change stay the DE save's own
        hard = [d for d in hard if d[0] != "/guests"]
    if hard:
        raise Refused(f"independent read-back differs from the Wii state: {hard[:5]}")''')
patch("tools/xcservice.py", '''        instances = same_instances(scmod.output_image(sc), de)
''', '''        instances = same_instances(scmod.output_image(sc), de)
        exported = scmod.output_image(sc)                       # Phase 3H: guests three-way
''')
patch("tools/xcservice.py", '''        lineage, base_name, parent, instances = r.same_playthrough, r.base, None, None
''', '''        lineage, base_name, parent, instances = r.same_playthrough, r.base, None, None
        exported = None
''')
patch("tools/xcservice.py", '''                                         overflow=r.overflow, instances=instances)
    progress("verify")
    diffs = de_to_wii.verify(out, de, T, deferred, log["remap"])
''', '''                                         overflow=r.overflow, instances=instances, exported_de=exported)
    progress("verify")
    diffs = de_to_wii.verify(out, de, T, deferred, log["remap"])
    if "guests_kept_from_base" in log:   # Phase 3H: guests the DE session did not change stay the Wii save's own
        diffs = [d for d in diffs if d[0] != "/guests"]
''')
SYNC = "phase3b/src/xcsync/sync.py"
patch(SYNC, '''        self.T = xs.tables()
        self.deferred_n = 0
''', '''        self.T = xs.tables()
        self.deferred_n = 0
        self.guests_kept = False   # Phase 3H: a return kept the destination's own guest list (unchanged in the session)
''')
patch(SYNC, '''        self.deferred_n = len(restored)
''', '''        self.deferred_n = len(restored)
        if "guests_kept_from_de" in ((res.report.get("log") or {}) if isinstance(res.report, dict) else {}):
            self.guests_kept = True
''')
patch(SYNC, '''        self.deferred_n = sum(v for v in dn.values() if isinstance(v, int))
''', '''        self.deferred_n = sum(v for v in dn.values() if isinstance(v, int))
        if "guests_kept_from_base" in ((res.report.get("log") or {}) if isinstance(res.report, dict) else {}):
            self.guests_kept = True
''')
patch(SYNC, '''                diffs, lost, extra = _audit(src_c["shared"], c["shared"], plat)
''', '''                diffs, lost, extra = _audit(src_c["shared"], c["shared"], plat)
                if self.guests_kept:     # Phase 3H: guests unchanged in the session stay each game's own
                    diffs = [d for d in diffs if d[0] != "/guests"]
''')
print("done")
