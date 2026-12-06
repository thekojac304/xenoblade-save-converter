# Release readiness — XC Save Converter 3I-rc1 (Sync Hub + converter)

3H's readiness record still applies to everything 3I did not change: `phase3i\docs\previous_3H\RELEASE_READINESS.md`
(also `release_candidate_3I\docs_3H\`). This file covers what 3I changed and verified.

## Verdict

**Ready as a fix release for the post-3H audit.** The audit (`phase3i/AUDIT_REPORT.md`) checked every byte the
converter takes from the destination save, every layout read from data and every refusal that only one direction has.
It found no second bug of the 3H kind. 3I fixes four smaller defects:
1. DE-only mirror flags that contradicted the converted flags on a first export.
2. The DE's own award counters, which a trip to the Wii/3DS overwrote.
3. A refused DE → Wii/3DS export onto a base written by an older converter in another story era.
4. A missing DE → Wii/3DS refusal of an unfinished story return.

Outside the bytes these fixes change, 3I gives the same bytes as 3H. Disclosed gap: no game has loaded a 3I conversion
yet. `release_candidate_3H` is untouched and stays the fallback. **Real devices remain untested**; keep backups.

## Criteria

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | A first Wii/3DS → DE export leaves no DE-only mirror flag without its carried partner; a return keeps the DE's own mirror flags | **met** (every census output; the DE game's own 154/156 saves keep 0x35B8 on a return; the 3B emulator-cycle replay) | `MirrorFlags`, 3C story test, 3B replay, package test |
| 2 | The DE's award counters 70/120/130/132–134 survive a trip to the Wii/3DS | **met** (DE 232: award 130 stays 508; 3H wrote the Wii's 1) | `AwardSlots`, package test |
| 3 | A DE save before 275 converts onto a Wii/3DS save after 275 written by a 3D-era export, with the DE's links | **met** (census DE → Wii 60/60 pass the read-back; 3H 59/60) | `EraLinks`, census, package test |
| 4 | DE → Wii/3DS refuses an unfinished return by name, nothing written; no false refusals | **met** (0 of 12,965 party records in 2,590 DE saves would be refused) | `DeUnfinishedReturn`, package test |
| — | Same bytes as 3H outside the fixes | **met** (136 cases, 135 converted by both: 83 identical, 52 differ only in 3I-fix bytes, 0 elsewhere; DE 269 onto the 3D-era 291 base converted by 3I only) | `parity_3h.json` |
| — | All earlier suites, GUI and Sync Hub rerun; tests not weakened | **met** (3I 16, 3H 17, 3G 16, 2H 136, 3A 41, 3B 65, 3C 22, 3D 21, 3E 24, 3F 34, GUI 20 + 39, rerun after the 3I-rc1 version bump with the GUI suites on `phase3i/gui`). 6 earlier tests and 1 package check now allow exactly the 3I-fix bytes; every other assertion kept (3H versions in `phase3i/docs/previous_tests_3H`) | `phase3i/logs` |
| — | Packaged GUI/CLI in a clean directory, no game data | **met** (3I 39/39: the 3H checks plus every 3I fix, packaged output = source engine; 3B 19/19 incl. no game data; 3A 32/32) | `package_test_3i/3b/3a.json` |
| — | Package license files: same libraries as 3H-rc1 | **met** (207/211 program files byte-identical to 3H-rc1; only the three programs and `base_library.zip` differ) | build compare |
| — | Originals, live saves, emulators, earlier releases untouched | **met** (5,326 protected files unchanged, none added; `release_candidate_3H` included) | `phase3i/manifests` |

## Remaining risks (details in KNOWN_LIMITATIONS.md)

1. No game loaded a 3I conversion. The flag fix only clears flags into a state the DE writes itself, the counter fix
   keeps values the DE wrote, and the link-row fix writes the rows 3H writes when both saves are in one era.
2. Documented by the audit, no change in behaviour: L-V (unknown Wii character fields from the base), L-W (the
   template's stored starting gear), L-X (DE-only data with no identified meaning), L-Y (per-game values from the
   template on a first export), DE → Wii/3DS art manuals untested with real data.
3. Everything in 3H's list still applies: L-U (guest NPCs), L-S (3F-era exports with skills linked afterwards), the
   Wii reunion 288 → 291 not played (L-N), story beyond the sample, real hardware.
