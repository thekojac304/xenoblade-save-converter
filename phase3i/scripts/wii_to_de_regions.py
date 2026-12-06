"""Audit A1c: name the Wii -> DE pure-copy bytes (DE bytes the converter takes from the template and never writes).

Groups the pure-copy runs of phase3i/work/base_copy_detail.json by record-relative offset (inventory boxes, character
records, stored-gear table) and lists the remaining runs with their values in the DE game saves (story order), so each
can be matched with the documented "keep template" list (tools/write_specs.py) or flagged.
Writes phase3i/logs/wii_to_de_regions.txt.   python phase3i/scripts/wii_to_de_regions.py
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import template_dependence as TD  # noqa: E402
import de_save  # noqa: E402

STASH, ENTRY, PER_CHAR, STASH_END = 0x3BB50, 0xB4, 7, 0x46900
MINIMAP = (0x46F40 + 0x28C, 0x46F40 + 0x100C8C + 0x200)


def main():
    rep = json.load(open(os.path.join(TD.P3I, "work", "base_copy_detail.json")))["wii_to_de"]
    offs = sorted({o for r in rep["pure_copy_runs"] for o in range(int(r["start"], 16), int(r["end"], 16))})
    game = {k: TD.rd(p) for k, p in TD.DE_GAME.items() if os.path.exists(p)}
    lines = [f"Wii -> DE pure-copy bytes: {len(offs)}"]
    box, char, stash, other = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set), []
    for o in offs:
        for bn, _, bo, rs, slots in de_save.BOXES:
            if bo <= o < bo + rs * slots:
                s, r = divmod(o - bo, rs)
                box[(bn, r)].add(s)
                break
        else:
            if TD.DE_L["chars"] <= o < TD.DE_L["arts"]:
                k, r = divmod(o - TD.DE_L["chars"], TD.DE_CHAR_SIZE)
                char[r].add(k)
            elif STASH <= o < STASH_END:
                k, rem = divmod(o - STASH, ENTRY * PER_CHAR)
                j, r = divmod(rem, ENTRY)
                stash[k + 1].add((j, r))
            else:
                other.append(o)
    lines.append("-- inventory boxes: (box, offset within record) -> number of slots")
    for (bn, r), s in sorted(box.items()):
        lines.append(f"   {bn:12} +0x{r:02X}  {len(s):4} slots (first {min(s)}, last {max(s)})")
    lines.append("-- character records (0x138 each): offset -> characters")
    for r, ks in sorted(char.items()):
        vals = {k: sorted({g[TD.DE_L['chars'] + k * TD.DE_CHAR_SIZE + r] for g in game.values()}) for k in sorted(ks)}
        lines.append(f"   +0x{r:02X}  chars {sorted(ks)}  values in DE game saves {vals}")
    lines.append("-- stored-gear table 0x3BB50 (7 x 0xB4 per character k): k -> entries/bytes")
    for k, jr in sorted(stash.items()):
        js = sorted({j for j, _ in jr})
        base = STASH + (k - 1) * ENTRY * PER_CHAR
        nz = {n: any(g[base:base + ENTRY * PER_CHAR]) for n, g in game.items()}
        lines.append(f"   k={k:2}  {len(jr):4} B in entries {js}; DE game saves with a non-empty table for k: "
                     f"{[n for n, v in nz.items() if v]}")
    lines.append("-- other regions (values in DE game saves, story order)")
    for a, b in TD.runs(other, gap=8):
        tag = "minimap buffer" if MINIMAP[0] <= a < MINIMAP[1] else TD.de_name(a)
        vals = collections.OrderedDict((n, g[a:min(b, a + 24)].hex()) for n, g in game.items())
        distinct = len(set(vals.values()))
        lines.append(f"   0x{a:06X}..0x{b:06X} {b - a:5} B  {tag}  distinct {distinct}")
        if distinct > 1 and b - a <= 64:
            for n, v in vals.items():
                lines.append(f"        {n}: {v}")
    out = os.path.join(TD.P3I, "logs", "wii_to_de_regions.txt")
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
