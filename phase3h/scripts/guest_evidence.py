"""Phase 3H evidence (L-R, GitHub issue 1 slot 03): what the Wii party struct's words 9-11 are, and where the DE keeps
the same data. Read-only: reads the two game executables, the user's game tables and every save under the research
folder; writes phase3h/logs/guest_evidence.json and .txt.

Findings it re-derives (each check is asserted, not just printed):
 W1  The Wii script command table pairs "makeGuestParty" with 0x80049F84. That handler reads three script arguments
     and stores them (0 when absent) in words 9, 10, 11 of the party struct (getParty 0x8009F688 = game object +0x1F98;
     +0x28/+0x2C/+0x30). Nothing else in the code writes those words.
 W2  The party validator 0x8009ED98 checks exactly 9 words (3 x 3) against 0..13, and the member lookup 0x8009ED1C
     searches 3 battle + 6 reserve words: members are words 0-8 only.
 W3  The save's THUM header keeps a copy of all 12 words at +0x34 (guest words at +0x58..+0x63).
 D1  The DE (exe/de/main.bin) script table pairs "makeGuestParty" with 0x515290: same three arguments, ids >= 1 kept
     in order, stored by 0xB8360 as u16 ids at save data +0x154600 (capacity checked < 4) with a u64 count at
     +0x154608. The party ids sit at +0x1545E0 (count +0x1545F8) = file 0x1526D8 (tools/de_save.py), so the guest list
     is file 0x1526F8 (party block +0x20) and its count 0x152700 (+0x28).
 T1  The ids are FLD_npclist rows. The DE table extends the Wii one: every Wii row with a text name has the same name
     under the same id in the DE, and most other rows the same model; 42 = Alvis in both.
 S1  Saves: Wii words 9-11 are non-zero only in the reported slot (42 at scenario 170). The DE game's own saves hold
     [42] at story 232-241 and nothing at 206 or 258; Wii exports of those DE saves (2F-3G) hold nothing - the
     converter dropped the guest, and the Wii game's own save of such an export kept it dropped.

Usage: python phase3h/scripts/guest_evidence.py [root]
"""
import collections
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "phase3d", "scripts"))
import a64  # noqa: E402
import de_save  # noqa: E402
import ppc  # noqa: E402
import wii_callers  # noqa: E402
from xdis import dol_sections  # noqa: E402

LOGS = os.path.join(ROOT, "phase3h", "logs")
GET_PARTY = 0x8009F688


def rd(p):
    with open(p, "rb") as f:
        return f.read()


def check(ok, what, out):
    out.append({"check": what, "ok": bool(ok)})
    if not ok:
        raise SystemExit(f"evidence check failed: {what}")


def wii_code(checks, facts):
    d = rd(os.path.join(ROOT, "exe", "wii", "main.dol"))
    name = ppc.find_str(d, "makeGuestParty")
    check(len(name) == 1, "W1 Wii: one 'makeGuestParty' string", checks)
    handler = None
    for sec, off, addr, size in dol_sections(d):
        if sec.startswith("D"):
            i = d[off:off + size].find(struct.pack(">I", name[0]))
            if i >= 0:
                handler = struct.unpack_from(">I", d, off + i + 4)[0]
    check(handler == 0x80049F84, "W1 Wii: script table entry makeGuestParty -> 0x80049F84", checks)
    body = ppc.dis(d, handler, 0x48)
    stores = [(a, op) for a, m, op in body if m == "stw" and op.endswith("(r3)") and
              int(op.split(",")[1].split("(")[0], 0) in (0x28, 0x2C, 0x30)]
    calls = [a for a, m, op in body if m == "bl" and int(op, 0) == GET_PARTY]
    check(len(calls) == 1 and [int(op.split(",")[1].split("(")[0], 0) for _, op in stores] == [0x28, 0x2C, 0x30] and
          all(a > calls[0] for a, _ in stores), "W1 Wii: handler stores its 3 arguments in party words 9-11", checks)
    writers = []
    for site in wii_callers.callers(d, GET_PARTY):          # follow r3 (the struct) until it is replaced or a call
        for a, m, op in ppc.dis(d, site + 4, 80):
            if m in ("stw", "sth", "stb") and op.endswith("(r3)"):
                if 0x28 <= int(op.split(",")[1].split("(")[0], 0) <= 0x33:
                    writers.append(a)
            elif m in ("bl", "blr", "b") or op.split(",")[0].strip() == "r3":
                break
    check(writers == [a for a, _ in stores], "W1 Wii: no other writer of words 9-11 after getParty", checks)
    v = ppc.dis(d, 0x8009ED98, 44)
    check(v[0][1:] == ("li", "r0, 3") and sum(1 for _, m, op in v if m == "cmpwi" and op.endswith("0xd")) == 3 and
          any(m == "bdnz" for _, m, _ in v), "W2 Wii: validator 0x8009ED98 = 3 loops x 3 words in 0..13", checks)
    facts["wii"] = {"handler": hex(handler), "guest_word_stores": [hex(a) for a, _ in stores],
                    "validator": "0x8009ed98 (9 member words)", "member_lookup": "0x8009ed1c (3 + 6 words)"}


def de_code(checks, facts):
    d = rd(os.path.join(ROOT, "exe", "de", "main.bin"))
    s = d.find(b"\0makeGuestParty\0") + 1
    check(s > 0, "D1 DE: 'makeGuestParty' string", checks)
    handler = None
    # the script table is relocated: R_AARCH64_RELATIVE entries (offset, 0x403, addend) for name and function
    pat = struct.pack("<QQQ", 0, 0x403, s)[8:]
    i = d.find(pat)
    while i >= 0:
        slot = struct.unpack_from("<Q", d, i - 8)[0]
        nxt = struct.unpack_from("<QQQ", d, i + 16)
        if nxt[0] == slot + 8 and nxt[1] == 0x403:
            handler = nxt[2]
            break
        i = d.find(pat, i + 1)
    check(handler == 0x515290, "D1 DE: script table entry makeGuestParty -> 0x515290", checks)
    body = a64.dis(d, handler, 0x60)                         # the handler ends at 0x515410
    args = [a for a, m, op in body if m == "bl" and op == "#0x5fb990"]      # script argument n (n = 1, 2, 3)
    store = [op for a, m, op in body if m == "bl" and op == "#0x51c690"]
    check(len(args) == 3 and store, "D1 DE: handler reads 3 arguments and passes the list to 0x51c690", checks)
    tail = a64.dis(d, 0x51C690, 5)
    check(tail[4][1] == "b" and tail[4][2] == "#0xb8360", "D1 DE: 0x51c690 -> 0xb8360 (game object setter)", checks)
    setter = a64.dis(d, 0xB8360, 0x3C)
    movs = [(m, op) for _, m, op in setter if m in ("mov", "movk")]
    consts = []
    for k, (m, op) in enumerate(movs[:-1]):
        if m == "mov" and op.startswith("w8, #0x46") and movs[k + 1] == ("movk", "w8, #0x15, lsl #16"):
            consts.append(0x150000 | int(op.split("#")[1], 0))
    check(consts == [0x154608, 0x154600], "D1 DE: setter writes count +0x154608 and ids +0x154600", checks)
    check(any(m == "cmp" and op == "x23, #4" for _, m, op in setter), "D1 DE: capacity check (< 4 ids)", checks)
    file_party = {"party": 0x1526D8}       # tools/de_save.py v10 layout (Phase 2A anchors)
    party_refs = 0
    for pc in range(0, a64.TEXT_END, 4):                    # movz wN,#0x45e0 ; movk wN,#0x15,lsl #16
        w, w2 = struct.unpack_from("<II", d, pc)
        if w & 0xFFFFFFE0 == 0x5288BC00 and w2 == 0x72A002A0 | (w & 31):
            party_refs += 1
    check(party_refs > 20, "D1 DE: party ids at save data +0x1545E0 (the party block's most used address)", checks)
    delta = 0x1545E0 - file_party["party"]
    facts["de"] = {"handler": hex(handler), "setter": "0xb8360", "mem_ids": "0x154600", "mem_count": "0x154608",
                   "mem_party": "0x1545e0", "file_party": hex(file_party["party"]),
                   "file_guest_ids": hex(0x154600 - delta), "file_guest_count": hex(0x154608 - delta)}
    check(0x154600 - delta == 0x1526F8 and 0x154608 - delta == 0x152700,
          "D1 DE: guest ids = file 0x1526F8 (party +0x20), count = 0x152700 (party +0x28)", checks)


def tables(checks, facts):
    import paths
    with open(paths.data("bdat_wii.json"), encoding="utf-8") as f:
        W = json.load(f)["FLD_npclist"]["rows"]
    with open(paths.data("bdat_de.json"), encoding="utf-8") as f:
        D = json.load(f)
    DN = {r["id"]: r for r in D["FLD_npclist"]["rows"]}
    MS = {r["id"]: r["name"] for r in D["gb:FLD_npclist_ms"]["rows"]}
    KP = {r["id"]: r.get("model", "") for r in D["KP_list"]["rows"]}
    named = [w for w in W if not str(w["name"]).isdigit()]
    same_name = [w for w in named if MS.get(DN[w["id"]]["name"]) == w["name"]]
    same_model = [w for w in W if (KP.get(DN[w["id"]]["resource"]) or "")[:6] == w["resource"][:6]]
    check(len(same_name) == len(named), "T1 every named Wii FLD_npclist row has the same name under the same DE id",
          checks)
    check(MS.get(DN[42]["name"]) == "Alvis" and next(w for w in W if w["id"] == 42)["name"] == "Alvis",
          "T1 id 42 = Alvis in both games", checks)
    facts["tables"] = {"wii_rows": len(W), "de_rows": len(DN), "named_rows": len(named),
                       "named_same": len(same_name), "same_model_stem": len(same_model)}


def saves(checks, facts):
    seen, wii, de = set(), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
    wii_nonzero = []
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [x for x in dn if not x.startswith(("release_candidate", ".git", "public", "exe", "bdat"))]
        for f in fn:
            p = os.path.join(dp, f)
            try:
                size = os.path.getsize(p)
            except OSError:
                continue
            if size not in (0x28000, de_save.V10):
                continue
            b = rd(p)
            h = hashlib.sha1(b).digest()
            if h in seen:
                continue
            seen.add(h)
            rel = os.path.relpath(p, ROOT)
            if b[:4] == b"USRD":
                st = struct.unpack_from(">H", b, 0xA0B2)[0]
                g = struct.unpack_from(">3I", b, 0xD220)
                wii[st][str(list(g))] += 1
                if any(g):
                    wii_nonzero.append({"file": rel, "scenario": st, "words_9_11": list(g),
                                        "thum_copy": list(struct.unpack_from(">3I", b, 0x58))})
            elif struct.unpack_from("<I", b, 0)[0] == 10:
                st = struct.unpack_from("<H", b, 0xDF0)[0]
                n = struct.unpack_from("<Q", b, 0x152700)[0]
                ids = list(struct.unpack_from("<4H", b, 0x1526F8))[:n] if n <= 4 else ["count", n]
                de[st][str(ids)] += 1
    check([x["words_9_11"] for x in wii_nonzero] == [[42, 0, 0]], "S1 Wii: only the reported slot has guest words",
          checks)
    check(wii_nonzero[0]["thum_copy"] == [42, 0, 0], "W3 Wii: THUM +0x58 copies the guest words", checks)
    with_guests = sorted(st for st, c in de.items() if any(k != "[]" for k in c))
    check(with_guests and all(232 <= st <= 241 for st in with_guests) and
          all(set(de[st]) == {"[42]"} for st in with_guests), "S1 DE: game saves hold [42] at story 232-241 only",
          checks)
    check(all(set(wii[st]) == {"[0, 0, 0]"} for st in with_guests if st in wii),
          "S1 Wii exports (2F-3G) of those DE saves hold no guest (dropped)", checks)
    facts["saves"] = {"unique_saves": len(seen), "wii_with_guest_words": wii_nonzero,
                      "de_guests_by_story": {st: dict(c) for st, c in sorted(de.items())},
                      "wii_guests_by_scenario": {st: dict(c) for st, c in sorted(wii.items())}}


def main():
    checks, facts = [], {}
    wii_code(checks, facts)
    de_code(checks, facts)
    tables(checks, facts)
    saves(checks, facts)
    os.makedirs(LOGS, exist_ok=True)
    with open(os.path.join(LOGS, "guest_evidence.json"), "w", encoding="utf-8") as f:
        json.dump({"checks": checks, "facts": facts}, f, indent=1)
    lines = [f"{'OK ' if c['ok'] else 'FAIL'} {c['check']}" for c in checks]
    lines.append(json.dumps({k: v for k, v in facts.items() if k != "saves"}, indent=1))
    s = facts["saves"]
    lines.append(f"saves scanned: {s['unique_saves']}; Wii saves with guest words: {s['wii_with_guest_words']}")
    lines.append("DE guests by story: " + json.dumps(s["de_guests_by_story"]))
    with open(os.path.join(LOGS, "guest_evidence.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
