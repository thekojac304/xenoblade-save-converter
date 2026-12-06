"""Audit A1b: split the template-dependent bytes of template_dependence.py into
  * pure copies: in every conversion the output byte equals the destination save's byte and never depends on the
    source - the converter does not carry this byte at all (the 3H guest words were such a run);
  * mixed: depends on both (derived values, merges, records whose presence depends on the story point).
Pure-copy runs are listed with their variation across game-written saves of the output platform. Reads the outputs
left in phase3i/work/template_dependence; writes phase3i/work/base_copy_detail.json and phase3i/logs/base_copy_detail.txt.
   python phase3i/scripts/base_copy_detail.py
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import template_dependence as TD  # noqa: E402

OUT_FILE = {"de_to_wii": "monado01", "wii_to_de": os.path.join("save_0", "bfsgame00.sav")}


def load(direction):
    dests = TD.DE_TEMPLATES if direction == "wii_to_de" else TD.WII_BASES
    srcs = TD.WII_GAME if direction == "wii_to_de" else TD.DE_GAME
    outs = collections.defaultdict(dict)
    for s in srcs:
        for t in dests:
            p = os.path.join(TD.WORK, direction, f"{s}__{t}", OUT_FILE[direction])
            if os.path.exists(p):
                outs[s][t] = TD.rd(p)
    return outs, {t: TD.rd(p) for t, p in dests.items() if os.path.exists(p)}


def classify(direction):
    outs, dest = load(direction)
    srcs = [s for s in outs if len(outs[s]) >= 2]
    flagged = json.load(open(os.path.join(TD.P3I, "work", "template_dependence.json")))[direction]["runs"]
    candidates = sorted({o for r in flagged for o in range(int(r["start"], 16), int(r["end"], 16))})
    pure, mixed = [], []
    for o in candidates:
        conv = [(s, t, outs[s][t][o]) for s in srcs for t in outs[s]]
        dependent = any(len({outs[s][t][o] for t in outs[s]}) > 1 for s in srcs)
        if not dependent:
            continue
        copies = all(v == dest[t][o] for _, t, v in conv)
        by_t = collections.defaultdict(set)
        for s, t, v in conv:
            by_t[t].add(v)
        src_dep = any(len(v) > 1 for v in by_t.values())
        (pure if copies and not src_dep else mixed).append(o)
    return pure, mixed


def describe(direction, offsets):
    game = TD.WII_GAME if direction == "de_to_wii" else TD.DE_GAME
    imgs = {k: TD.rd(p) for k, p in game.items() if os.path.exists(p)}
    name = TD.wii_name if direction == "de_to_wii" else TD.de_name
    out = []
    for a, b in TD.runs(offsets):
        vals = {k: v[a:b].hex() for k, v in imgs.items()}
        out.append({"start": f"0x{a:X}", "end": f"0x{b:X}", "bytes": b - a, "first": name(a), "last": name(b - 1),
                    "distinct_in_game_saves": len(set(vals.values())),
                    "game_values": vals if len(set(vals.values())) > 1 and b - a <= 48 else None})
    return out


def main():
    rep = {}
    lines = []
    for direction in ("de_to_wii", "wii_to_de"):
        pure, mixed = classify(direction)
        rep[direction] = {"pure_copy_bytes": len(pure), "mixed_bytes": len(mixed),
                          "pure_copy_runs": describe(direction, pure), "mixed_runs": describe(direction, mixed)}
        lines.append(f"== {direction}: pure copies {len(pure)} B, mixed {len(mixed)} B")
        for kind in ("pure_copy_runs", "mixed_runs"):
            lines.append(f"-- {kind}")
            for r in rep[direction][kind]:
                lines.append(f"{r['start']:>9} {r['bytes']:>6}B game-distinct {r['distinct_in_game_saves']}  {r['first']}"
                             + (f"  ->  {r['last']}" if r["last"] != r["first"] else ""))
    json.dump(rep, open(os.path.join(TD.P3I, "work", "base_copy_detail.json"), "w"), indent=1)
    open(os.path.join(TD.P3I, "logs", "base_copy_detail.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    for d in rep:
        print(d, rep[d]["pure_copy_bytes"], "pure-copy bytes in", len(rep[d]["pure_copy_runs"]), "runs;",
              rep[d]["mixed_bytes"], "mixed bytes in", len(rep[d]["mixed_runs"]), "runs")


if __name__ == "__main__":
    main()
