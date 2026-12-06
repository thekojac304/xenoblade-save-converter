# Audit after 3H: data taken from the template/base, layouts inferred from data, missing guards

Date: 2026-12-05. Converter audited: 3H-rc1 (commit 831b36b). Read-only except `phase3i/work` and `phase3i/logs`.
No converter code was changed by the audit; fixes are proposals for 3I.

**Update 2026-12-06 (3I work):**
* Findings 5 and 6 are fixed as proposed. Finding 1 is fixed more narrowly than proposed (section 1): the converter
  no longer creates a mirror bit without its partner, and keeps one that the DE's own save already holds.
* Finding 2 was corrected while fixing it (section 2): the defect is in Wii → DE, not DE → Wii, and it loses DE data
  on returns.
* Findings 3, 4, 7 and 8 are documented in KNOWN_LIMITATIONS (L-V, L-W, "Not tested at all", L-X).
* Details: `PHASE3I_SUMMARY.md`.

## Why the 3H bug was missed

The Wii party words 9–11 were read as "more party members" because the data fit that reading: they were zero in every
save but the reporter's slot 03. No save could tell the two readings apart until one carried a guest. DE → Wii had
the same blind spot in reverse. It never wrote those words, so they silently came from the Wii base. Wii → DE refused
the same state. Nothing checked for either pattern:

1. **Destination-carried bytes**: output bytes that come from the template/base and never from the source.
2. **Shape-only layouts**: a reading chosen from data in which no save could distinguish the alternatives.
3. **Asymmetric guards**: one direction refuses a state that the other fills from the destination.

This audit checks all three for the whole save.

## Method

* **Census** (`scripts/template_dependence.py`, `scripts/base_copy_detail.py`). Every game-written save with no
  converter in its history was converted onto several destinations:
  * DE → Wii: 10 DE saves (story 20–291) × 6 Wii bases = 60 conversions; 1 refused (finding 5).
  * Wii → DE: 7 Wii saves (story 6–332, including the issue reporter's three slots) × 6 DE templates = 42 conversions.

  An output byte that differs between destinations does not come from the source. A **pure copy** is a byte that
  equals the destination's byte in every conversion (the 3H signature). Each run was named from the decoders and
  checked for variation across the game-written saves of the output platform.
* **Naming** (`scripts/wii_to_de_regions.py`). Wii → DE pure copies grouped by record field (boxes, characters,
  stored-gear table) or listed with their values in the DE saves.
* **Cross-check**: every pure-copy region compared with the documented "keep template" rules (`tools/write_specs.py`,
  `KNOWN_LIMITATIONS.md`, the 2B/2C design notes). Data-inferred layouts compared with saves that could disprove them.
  The refusal lists of `tools/convert.py` and `tools/de_to_wii.py` compared side by side.

Logs: `logs/template_dependence.txt`, `logs/base_copy_detail.txt`, `logs/wii_to_de_regions.txt`. Outputs are in
`work/`; they include conversions of the reporter's saves, so **never distribute or commit `work/`**. Git currently
ignores all of `phase3i/` because it is not on the `.gitignore` whitelist. If 3I adds it, the `/phase*/*` rule still
keeps `work/` and `logs/` out.

## Result in one paragraph

**No second bug of the 3H kind was found.** That kind is game state that both games keep, that one direction carries
and the other silently replaces with the destination's value. Most destination-carried bytes are documented or
harmless:
* the save thumbnail (38 KB) and memory leftovers between Wii sections (10 KB);
* derived caches and empty-record leftovers;
* the documented costume snapshot (limitation 15), staging gear (7), Wii-only defaults (14), award tiers (8) and
  HOLD16 flags.

The inventory is clean: for every source the decoded item set is identical across all six templates, so no template
item leaks in. The audit did find **one undocumented inconsistency that the DE keeps**, **one small asymmetry of
the 3H shape**, **one safe defect**, and some gaps in documentation and test coverage. Ranked below.

## Findings (most severe first)

### 1. DE-only flag mirror 0x3550–0x3617 comes from the template and can contradict the carried flags — medium-low, undocumented

* **What**: DE 1-bit flags 0x3550–0x3617 (200 flags) are DE-only. The 2B design keeps them from the template. The
  converter carries the DE flag block 0x346C + i (Wii 0x3278 + i).
* **Evidence [data]**: in all 9 genuine DE saves (story 20–291) and in the default template, mirror bit i is set only
  where 0x346C + i is set. The subset rule holds, with 0 exceptions.
* **Converted saves break the rule**: 0–2 bits with the default template; 10–56 bits with a later-story DE save as
  template (for example the user's own DE save on a first export).
* **The DE game does not repair it**: `de_s156_monado_autosave` comes from a converted history and was re-saved by the
  game. It still has 1 such bit, and its mirror equals the template's (17 bits) while the carried block has 90.
* **Meaning**: unknown. It sits next to the Heart-to-Heart "registered" block (DE 0x3634 + i). Probably menu or
  notification state, so most likely cosmetic, but this has not been shown.
* **Proposed 3I fix (minimal, never invents)**: after the flag transplant, clear mirror bits whose 0x346C partner is
  clear (mirror := template mirror AND carried block). This only removes a combination no genuine save has. Then
  document the remaining loss: the source's own mirror bits are not known on the Wii side. Optionally confirm in
  Monado by opening the affinity chart on a converted save before and after.
* **3I (2026-12-06), narrower than proposed**: "mirror := template mirror AND carried block" also cleared bits on
  returns. `de_s154`/`de_s156` hold 0x35B8 without 0x34D4, so a return onto them dropped a flag the DE game had
  saved (the 3C test comparing a return with the DE game's own state failed). 3I clears a bit only where the
  destination had both bits and the carried partner is now clear. On the default template and on genuine DE saves
  this is the same rule; a bit the destination already holds without its partner is kept.

### 2. Event-award counter slots: Wii → DE carries them, DE → Wii takes the base's — low, undocumented (3H shape)

* **What**: Wii 16-bit flags 0x86, 0xB8, 0xC2, 0xC4–0xC6 are the counter slots of awards 70, 120, 130 and 132–134
  (comp_type ≠ 4, "event" kind).
  * Wii → DE copies them by identity (16-bit identity rule).
  * DE → Wii skips the event kind (`achievements.de_to_wii`), so the Wii output keeps the base's values. They vary
    across Wii game saves (up to 4 values).
* **Effect**: the award completion bits transfer exactly both ways, so which awards are earned is right. Only these
  counter slots can be stale after DE → Wii without a conversion record.
* **Proposed 3I fix**: carry them DE → Wii by the same identity the other direction already uses (if the read-back
  and closure check accept it). Otherwise list them in KNOWN_LIMITATIONS next to limitation 8.
* **Correction (3I)**: the values show that the slots are not shared state, so the proposed identity copy would
  have been wrong.
  * The Wii writes 70, 120 and 132–134: the reporter's saves hold 7, 2, 16, 1, 1 and 3. The DE never writes them:
    0 in all 9 genuine DE saves.
  * Slot 130 is a Wii 0/1 but a DE counter: 329, 508 and 621 at stories 206, 232 and 241+.
  * DE → Wii was already right: it keeps the Wii's own values.
  * The defect was Wii → DE. Its identity copy put Wii-only values into the DE and replaced the DE's 130 counter on
    every return. The DE game's own save at 232 holds 508; its save at 233, after a Wii trip, holds 1.
  * 3I fix: Wii → DE keeps the DE save's values for these slots (`flag_transplant_eval.HOLD16_AWARDS`), like the
    existing HOLD16 list.

### 3. Wii character fields with unknown meaning that vary in game saves: base values on DE → Wii — low, partly documented

* **Shulk's `unk_130` (record +0x130–+0x177)**: u16 values at +0x132–+0x13F and an 8-byte art-id list at +0x162.
  * The values are Monado-art ids 0x0B–0x12: `10 0b 0c 0d 12 …` or `0e 10 0b 0c 0d 12 0f 11`.
  * The values do not follow story order: w150 differs from the reporter's later saves.
  * Other records only have constant markers: Dunban and records 12–13 hold 0x97/0x96, record 11 holds 0x94/0x95.
* **`unk_2ac` (+0x2B4–+0x2BB)**: varying bytes and a float in 0..1 that changes on travel (w150 against w150t).
* **No DE counterpart found**:
  * Shulk's list does not occur in any DE save.
  * The DE character float at +0xF8 (0–100, also template-carried) does not match the Wii float.
  * The code search found only unrelated structures (BDAT readers, graphics tables).
* **Effect**:
  * DE → Wii without a conversion record: base values.
  * Wii → DE: dropped.
  * With a record: restored exactly.
  * No played conversion showed a problem, but none checked Shulk's Monado-art menu after a DE → Wii export onto a
    base from a different playthrough.
* **Proposed 3I work**: find the Wii code that reads record +0x160–+0x169 (Monado-art menu?). If it is the Monado-art
  order, check whether the DE stores the same thing elsewhere. Meanwhile list both fields in KNOWN_LIMITATIONS as
  "unknown Wii-only character fields, taken from the base".

### 4. Template stored-gear entries stay live for characters who have already joined — low, undocumented

* **What**: the default template (story 6) holds live stored-gear entries (present byte, gear id) for characters
  4–8. This is their scripted starting gear, which the DE hands out at their first join. Wii → DE writes the
  stored-gear table only for characters who are away in the Wii save. So a story-150 conversion has Dunban, Sharla,
  Riki and Melia in the party, wearing their own gear, while the table still holds their starting gear.
* **Evidence**: genuine DE saves never have a present character with live entries (9 saves). Live entries only ever
  belong to absent characters, with all six equipment references empty. `de_s156_monado_autosave` (converted
  history) still has Melia's template entries after the game re-saved.
* **Game evidence that it is harmless on the path tested**: the 3C Monado run 156 → 158 → 160 on that history.
  Melia's leave at 158 overwrote her entries and the four friends' return gave the right gear.
* **Residual risk**: a DE "join" for a character who never left would hand out the starting gear again. No such
  script is known.
* **Proposed 3I fix**: clear the entries of joined, present characters whose equipment references are their own.
  This matches every genuine save. Alternatively document it.

### 5. DE save before 275 onto a Wii base after 275 written by a 3D-era export: refused by the read-back — low, defect (safe)

* `s269 → wii_s291_dolphin_wd_game_save` stops with "independent read-back differs: /characters/1/link_unlock/7
  (3, 2)". The output's Shulk–Melia unlock does not match the DE's.
* The same DE save onto the reporter's story-332 base converts.
* The base comes from a 3D-era export, written before the 3G link-row order fix. Likely cause, not yet confirmed in
  the code: its link rows are re-read under the output's era (Fiora record 3 before 275, record 8 after), and a row
  the converter leaves unchanged then reads as another partner. Shulk's unlocks in that base are
  `{2: 4, 8: 3, 4: 3, 5: 3, 6: 2, 7: 2}`; in the DE save they are `{2: 4, 3: 1, 4: 3, 5: 3, 6: 2, 7: 2}`.
* Nothing is written. The converter already warns that a base from a later chapter is not advised.
* **Proposed 3I fix**: find where the row is skipped and write all six partner rows whenever the era differs from the
  base. Or refuse up front with a clear message: "the Wii base is past Fiora's return (275) and the DE save is not;
  use a base from the same chapter".
* **3I (2026-12-06), cause confirmed**: `de_to_wii.py` checked the base's row layout in the DE save's era. The base's
  id-order rows then passed as the games' order, and a row kept the base's bytes for another partner. 3I checks the
  base in its own era and keeps a base row only when it is in the games' order and holds the same partner. This also
  corrects Shulk's skill states in five census conversions (DE 206–258 onto the same base) that 3H took from the base
  without an error.

### 6. Guard asymmetry: an unfinished return is refused only Wii → DE — informational

* Wii → DE refuses a party member whose equipment still names staged gear, meaning the game skipped the return
  because a pocket was full (3F, `unfinished_returns`).
* DE → Wii reads stored gear only for absent characters. A DE save with a present character, empty equipment
  references and live stored entries would lose that gear on the Wii.
* No genuine DE save has that state. DE pockets hold 500 items, and the DE's behaviour at a full pocket was never
  studied.
* **Proposed 3I fix**: add the mirror refusal. Present main character + live entries + equipment references empty in
  those slots → refused with the same message. Entries from a template (finding 4) keep their own references, so they
  are not refused.

All other refusals match across the two directions:
* party era and guests (3H);
* stored gear that cannot be read;
* Fiora-8 first join;
* flag bank overflow;
* unresolved mappings against the closure check;
* read-back in both directions.

### 7. Layouts inferred from data: status

| Layout fact | Source | Could a save disprove it? | Status |
|---|---|---|---|
| Wii party words 9–11 = guests | 3H | yes (reporter slot 03) | fixed in 3H |
| Wii link rows in game order, not id order | 3G | yes (pair affinity) | fixed in 3G |
| 3DS u32 table at Wii 0xEFF0, u16 table at 0xF410 (`xc3d.py` [data]) | 3A | **yes**: values up to 0x2C700400 / 0x1734 | **confirmed now**: 7 3DS game-written saves hold the same values little-endian that Wii saves hold big-endian |
| 3DS byte tables (unk_130 block, 0xEAF0, quest counters) | 3A | no need (bytes are order-free) | safe by type |
| Five 3DS regions with inferred types (KNOWN_LIMITATIONS) | 3A | no (zero or identical in all samples) | documented, unchanged |
| Palette layout ("~90 %, to confirm" in 2C) | 2C | yes | confirmed by game: 3C W1/X1 returned the DE's own 156 state except the platform's own palette[0] change |
| Art-manual box and ids (identity, [D] in 2C) | 2C | only the reporter's 3 Wii saves hold manuals (ids 2923/2970/2926: same type 13 / rows 60, 107, 63 in both item tables) | Wii → DE exercised; **DE → Wii never saw a real art manual** — add a test (buy one in Monado) |
| Shared Wii art slots | 2C | no | guarded: a DE state that needs two values in one shared slot is refused by the read-back (art 2 set to level 3: refused) |
| DE mirror flags as "DE-only, keep template" | 2B | yes (finding 1) | consistent rule exists in data; fix proposed |

### 8. DE regions with no identified meaning, kept from the template — informational

About 2.5 KB of the DE save is zero in the default template and in converted saves, and filled in genuine saves from
story 206 on:
* 0x469A0 (floats);
* 0x46F40–0x46FD7 and 0x4708C–0x47113 (the header area of the DE minimap buffer);
* 0x1485EC–0x149104;
* 0x1494C0–0x14970F (15-byte records);
* 0x149BEA–0x149BF8.

The DE did not fill them while playing 150 → 156 (d156). The Wii save was not searched for counterparts. **Proposed
3I work**: find their DE serializers to learn what they hold. If one has a Wii counterpart, it becomes a finding of
the 3H kind.

## Checked and already covered (no action)

| Region | Direction | Covered by |
|---|---|---|
| THUM image (38 KB), memory leftovers between Wii sections (10 KB) | DE → Wii | limitation 16; unused |
| Costume snapshot GAME +0x3890 / DE 0x149CB4 (0x150-byte records at 0x149E04…) | both | limitation 15 |
| Staging slots 150 + id for Fiora-3 (153) and guests 9–11 (159–161) | DE → Wii | limitation 7 (and a warning) |
| Item `+0x0A`, equipment `+0x12`, crystal/gem leftover bytes in empty records | Wii → DE | DE_METADATA_FIDELITY (game leaves them uninitialised); item sets identical across templates |
| DE char 8–14 coins, reserve EXP, cosmetic slots | Wii → DE | write_specs "keep template"; BIDIRECTIONAL_DESIGN first export |
| HOLD16 flags, Wii 1-bit 0x352C–0x36CF | both | flag rules; limitation 4 |
| Derived caches, header timestamps, section CRCs, PCPM/CAMD/WTHR/OPTD tails | DE → Wii | limitations 12–14; recomputed by the game |

## Proposed 3I scope

1. Mirror-flag consistency (finding 1) plus a test with genuine DE saves as templates.
2. Event-award counter slots DE → Wii (finding 2), or document them.
3. Era-mismatch read-back refusal (finding 5): either a fix or a clear up-front message.
4. Mirror guard for an unfinished DE return (finding 6).
5. Clear stale template stored gear for joined characters (finding 4), with the 3C 156 → 160 history as a regression.
6. KNOWN_LIMITATIONS: add findings 3 and 8 and the untested DE → Wii art-manual path; mark the 3DS 0xEFF0/0xF410
   types confirmed.
7. Research (no release needed): Wii code for Shulk's record +0x160–+0x169; DE serializers for the regions in
   finding 8.
