# Release readiness — XC Save Converter 3G-rc1 (Sync Hub + converter)

3F's readiness record still applies to everything 3G did not change: `phase3g\docs\previous_3F\RELEASE_READINESS.md`
(also `release_candidate_3G\docs_3F\`). This file covers what 3G changed and verified.

## Verdict

**Ready as a fix release for GitHub issue 1.** Wii/3DS saves with skills linked from Dunban, Sharla, Riki, Melia or
Fiora convert to the DE again, and DE → Wii/3DS exports put every link in its own character's row (G1). The order
was established on game-written saves (78/78 links in their own row, 0 rows above affinity) and on the 3DS game's
own corrections (9/9 explained). Outside the skill-link rows 3G gives the same bytes as 3F. Disclosed gaps: no game
was played after a 3G conversion; one reported slot stays refused (L-R). `release_candidate_3F` is untouched and
stays the fallback. **Real devices remain untested** — keep backups.

## Criteria

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | The reported saves convert (slots 01, 02) with every link, unlock and learned count kept | **met** | `Issue1`, package test |
| 2 | Unchanged Wii → DE → Wii return byte-identical, including the reported saves | **met** (G3) | `Issue1`, package test |
| 3 | DE → Wii/3DS: no linked skill outside its source row, no row above the pair's affinity | **met** (291 export) | `DeToWii`, package test |
| 4 | Saves written by 3F or older still return to the DE exactly | **met** (3D export and the Wii game's save of it; the 3B Sync Hub cycle's game saves via the affinity tie-break G1b) | `OlderExports`, 3B `TestAcceptanceReplay`, package test |
| 5 | Unexplained data still refused, never guessed | **met** (slot 03, party entry 42; Fiora-3 ids in a Fiora-8 link row) | `Issue1` |
| — | Same bytes as 3F outside the skill-link rows | **met** (31 cases: 14 identical, 17 link rows + CRC only, 0 elsewhere) | `parity_3f.json` |
| — | All earlier suites, GUI and Sync Hub rerun; tests not weakened | **met** (2H 136, 3A 41, 3B 65, 3C 22, 3D 21, 3E 24, 3F 34, 3G 16, GUI 20 + 39); 4 tests that pinned the old row order or the Fiora-8 refusal updated, every other assertion kept (3F versions in `phase3g/docs/previous_tests_3F`) | `phase3g/logs` |
| — | Packaged GUI/CLI in a clean directory, no game data | **met** (3G 26/26 incl. the issue saves and the license files, 3B 19/19 incl. no game data, 3A 32/32) | `package_test_3g/3b/3a.json` |
| — | Package license files: MIT + third-party texts, same libraries as 3F-rc1.1 | **met** (207/211 program files byte-identical to 3F-rc1.1; only the three programs and `base_library.zip` differ) | build compare |
| — | Originals, live saves, emulators, earlier releases untouched | **met for everything present**; the Monado folder (exe, ini, live `save_0`) is gone since 3F, not by this phase | `phase3g/manifests` |

## Remaining risks (details in KNOWN_LIMITATIONS.md)

1. No game played after a 3G conversion: the order is proven on game-written rows, but a 3G export has not been
   loaded in the Wii/3DS games yet.
2. L-R: slot 03 of the report (party entry 42) stays refused until the entry is understood.
3. L-S: a 3F-era Wii/3DS export with skills linked afterwards in the Wii/3DS game holds mixed rows and is refused
   (workaround: unlink, convert, link again in the DE).
4. Everything in 3F's list still applies: Wii reunion 288 → 291 not played (L-N), story beyond the sample, real
   hardware.
