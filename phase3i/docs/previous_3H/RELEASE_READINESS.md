# Release readiness — XC Save Converter 3H-rc1 (Sync Hub + converter)

3G's readiness record still applies to everything 3H did not change: `phase3h\docs\previous_3G\RELEASE_READINESS.md`
(also `release_candidate_3H\docs_3G\`). This file covers what 3H changed and verified.

## Verdict

**Ready as a fix release for the last refused slot of GitHub issue 1 (L-R).** Wii party slots 9–11 are the list of
NPCs travelling with the party, set by the script command `makeGuestParty`, not party members. The DE keeps the same
list with the same NPC numbers (42 = Alvis in both). 3H carries it both ways, so the reported slot converts and DE →
Wii/3DS exports keep the DE's guest. This was established from both games' code, both NPC tables and every save in the
research folder (`phase3h/scripts/guest_evidence.py`). Outside the guest slots, 3H gives the same bytes as 3G.
Disclosed gap: no game has loaded a 3H conversion with a guest yet. `release_candidate_3G` is untouched and stays the
fallback. **Real devices remain untested**; keep backups.

## Criteria

| # | Criterion | Status | Evidence |
|---|---|---|---|
| 1 | The reported slot 03 converts with the same party and guest list | **met** (story 170, party `[1, 2, 5, 4, 6]`, guests `[42]`) | `ReportedSlot`, package test |
| 2 | Unchanged Wii → DE → Wii return byte-identical for slot 03; DE → Wii → DE with a guest byte-identical | **met** | `ReportedSlot`, `DeToWii`, package test |
| 3 | DE → Wii/3DS carries the DE's guest; a party change no longer clears the Wii guest slots | **met** (DE 232/233 → Wii; party-change test) | `DeToWii`, `ReportedSlot`, package test |
| 4 | Exports made by 3G or older still return correctly (the guest they left out is kept from the destination) | **met** (2F s232 chain, unchanged and played by the Wii game; a 3G-written Sync Hub history synced on by 3H) | `OlderExports`, `HubOlderHistory`, package test |
| 5 | Anything unidentified still refused, never guessed | **met** (unknown NPC number; more than 3 guests in the DE) | `ReportedSlot` |
| — | Same bytes as 3G outside the guest slots | **met** (33 cases converted by both: 29 identical, 4 differ only in the guest slot and its CRC, 0 elsewhere; slot 03 converted by 3H only) | `parity_3g.json` |
| — | All earlier suites, GUI and Sync Hub rerun; tests not weakened | **met** (2H 136, 3A 41, 3B 65, 3C 22, 3D 21, 3E 24, 3F 34, 3G 16, 3H 17, GUI 20 + 39, rerun after the 3H-rc1 version bump with the GUI suites on `phase3h/gui`); 5 tests whose inputs assumed the 3G layout updated, every other assertion kept (3G versions in `phase3h/docs/previous_tests_3G`) | `phase3h/logs` |
| — | Packaged GUI/CLI in a clean directory, no game data | **met** (3H 31/31 incl. the three issue-1 slots, DE 232 -> Wii -> DE with Alvis, the 2F chain and the license files; 3B 19/19 incl. no game data; 3A 32/32) | `package_test_3h/3b/3a.json` |
| — | Package license files: same libraries as 3G-rc1 | **met** (207/211 program files byte-identical to 3G-rc1; only the three programs and `base_library.zip` differ) | build compare |
| — | Originals, live saves, emulators, earlier releases untouched | **met** (4,789 protected files unchanged, none added; `release_candidate_3G` included) | `phase3h/manifests` |

## Remaining risks (details in KNOWN_LIMITATIONS.md)

1. No game loaded a 3H conversion with a guest. The list is carried slot for slot with the same NPC numbers, both
   games set it with the same script command, and the Wii game played a save that lacked its guest without a problem.
2. L-U: a guest NPC that is not the same character in both games' tables is refused (not seen in any save).
3. Everything in 3G's list still applies: L-S (3F-era exports with skills linked afterwards), the Wii reunion
   288 → 291 not played (L-N), story beyond the sample, real hardware.
