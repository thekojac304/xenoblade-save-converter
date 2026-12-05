# Phase 3H checkpoint log (newest last)

## Trigger
- L-R (3G known limitation): slot 03 of the GitHub issue 1 report (`phase3g/inputs/issue1/monado03`, Wii, scenario
  170) was refused with `party member(s) [42] cannot be in the party at scenario 170`. Task: find out what the Wii game
  does with the party-list entries past the active party, then either carry the entry or keep the refusal with a
  clearer message. Not a release: nothing built, pushed or posted.

## A - evidence (scripts/guest_evidence.py -> logs/guest_evidence.json/.txt; every check asserted)
- Wii (exe/wii/main.dol). The party struct (game object +0x1F98, getter 0x8009F688) has 12 u32 words after a byte.
  - Members are words 0-8 only: the validator 0x8009ED98 checks 3 x 3 words against 0..13; the lookup 0x8009ED1C
    searches 3 battle + 6 reserve words; the 12-word copy at 0x8010D974 searches only the first 3.
  - Words 9-11 are written by the script command `makeGuestParty` and nothing else. The script table at 0x805260A8
    pairs the name with 0x80049F84. It reads three script arguments (0 when absent) and stores them at +0x28/+0x2C/+0x30
    (0x8004A064..74). The values are FLD_npclist ids.
  - The THUM header copies all 12 words at +0x34, so the guests sit at +0x58..+0x63.
- DE (exe/de/main.bin). Its script table (relocated pointers) pairs `makeGuestParty` with 0x515290.
  - The handler reads the same three arguments, keeps the ids >= 1 in order and passes them to 0x51C690 -> 0xB8360.
  - 0xB8360 stores them as u16 at save data +0x154600 (capacity checked < 4) with a u64 count at +0x154608.
  - The party ids sit at +0x1545E0 (79 code references, count at +0x1545F8). That is file 0x1526D8 (tools/de_save.py),
    so the guest ids are file 0x1526F8 (party block +0x20) and the count 0x152700 (+0x28).
- Tables: the DE's FLD_npclist (1,196 rows) extends the Wii's (923).
  - All 384 Wii rows with a text name have the same name under the same DE id; 807/923 rows have the same model stem.
  - 42 = Alvis in both games. This is the field NPC, not character record 11 (Alvis as a battle character).
- Saves (465 unique files under the research folder):
  - Wii words 9-11 are non-zero only in monado03 (`[42, 0, 0]`, THUM copy equal).
  - The DE game's own saves hold `[42]` at story 232, 233 and 241, and nothing at 206 or 258 or elsewhere.
  - Every Wii export of those DE saves (2F-3G) holds nothing. The converter dropped Alvis, and the Wii game's own save
    of the 2F s232 export (`phase2f/fixtures/real/game_chain_s232/w_saved_by_wii_game`) kept him dropped. That run was
    played (load, party, combat, travel, save) without a problem, so a missing guest does not stop the game.

## B - decision: carry the guest list (not a party member, not unexplained)
- Entry 42 is an NPC the story has travelling with the party, set by the same script command in both games and stored
  in an equivalent field. Carrying it is a direct field-for-field transfer with the same ids. The refusal was a decoder
  bug: 2A read all 12 words as party members. It also had a twin in the other direction: DE -> Wii silently dropped
  the DE's guest (story 232-241), and zeroed words 9-11 whenever the party changed.
- Still refused, never guessed:
  - an id that is not the same NPC in both tables (same name, or same model for unnamed rows);
  - a DE list longer than the Wii's 3 words.

## C - implementation (scripts/patch_engine_3h.py, idempotent; 9 files, +133/-6 lines)
- H1 wii_save:
  - members = words 0-8 (`PARTY_MEMBERS`);
  - `guests(d)` = words 9-11 (`GUESTS` 0xD220, `THUM_GUESTS` 0x58).
- H2 de_save:
  - `guests(d)` / `guest_count(d)` (v10; v7 not examined -> none);
  - phase2c.tables adds the NPC tables;
  - canon: `shared["guests"]` (only when non-empty, so every save without guests keeps its canonical state and
    fingerprint) and `guest_problems(guests, T)`.
- H3 directions:
  - Wii -> DE: convert.build refuses unidentifiable ids; `write_guests` writes ids and count (left byte for byte when
    the template already holds the same list); the read-back checks the list.
  - DE -> Wii/3DS: compatibility refuses > 3 or unidentifiable ids; members are written to words 0-8 only; guests go to
    words 9-11 and the THUM copy when they differ from the base.
- H4 returns (sidecar): a session that did not change the guests keeps the destination save's own list.
  - reimport.guests_three_way: the Wii session did not change them -> the DE keeps its list. A 3G-or-older export at
    story 232-241 dropped Alvis on the Wii side.
  - de_to_wii `exported_de`: the DE session did not change them -> the Wii keeps its list. A 3G-or-older Wii -> DE
    export carried the template's list.
  - The two read-backs in xcservice and the Sync Hub audit (phase3b/src/xcsync/sync.py) accept exactly that difference.
    The log flags it as `guests_kept_from_de` / `guests_kept_from_base`.
- Tests: phase3h/tests/test_phase3h_guests.py (17).
  - Layout: decoder, DE list, Alvis in both tables, saves without guests unchanged, refusals.
  - Reported slot: converts with `[42]`; the unchanged return is byte-identical; 3DS transcode; a party change keeps
    the guest words (3G zeroed them); a guest leaving in the DE clears them; unknown id refused; 4 guests refused.
  - DE -> Wii: the DE s233 game save reaches the Wii with `[42]` and returns exactly; the Wii game dropping the guest
    reaches the DE.
  - Older exports: the 2F s232 chain's unchanged return is byte-identical and keeps Alvis; so does the return of the
    Wii game's save of it; a Wii base keeps its guest when an older DE export lacked it.
  - Sync Hub on an older history: the 3G release engine (release_candidate_3G/source, run in a subprocess)
    syncs the DE s232 save (its Wii output lacks Alvis); 3H then syncs a Wii session on that generation.
    The DE keeps [42], and the hub audit accepts exactly the `/guests` difference (checked: the only
    non-inventory difference).
- scripts/patch_tests_for_3h.py updates five earlier tests and keeps their 3G versions in docs/previous_tests_3G.
  Every other assertion is kept.
  - 3G links (1): `test_slot_3_party_entry_is_still_refused_open_issue` -> `test_slot_3_converts_with_its_guest`.
  - 3C metadata (3), found by the full rerun (F). They compare with the frozen 3B engine, which reads Wii party words
    9-11 as members and so refused the 3H export of DE s232 (Alvis in word 9). The 3B engine now gets the save in its
    own layout (`b3_layout`: 3G's id-order rows + guest words cleared).
    The B3 test pairs a 3H record with run a5 (the 3DS game's save of a 3A export, no Alvis). It read as "Alvis left
    in the 3DS session", so 3H returned `[]` where the 3B engine kept the DE's `[42]`. 3H now gets a5 with the guest
    words the game keeps on a re-save of the 3H export; the 3B engine gets the original.
  - 3B scan (1): `test_game_resave_from_3a_run_a5_is_not_progress` saw "new-progress": a5 (3A export, no Alvis)
    against a 3H generation (with Alvis) differs only in `/guests`. The re-save now carries this generation's guest
    words, so the test still checks that a load-and-re-save is not progress. Real hub histories are unaffected:
    a generation's outputs are compared with re-saves of those same outputs.

## D - parity with the 3G release engine (scripts/parity_3g.py -> work/parity_3g.json, logs/parity_3g.txt)
- 34 cases: the 31 3G parity cases + the three issue-1 slots.
  - 33 converted by both: 29 byte-identical; 4 (DE s232/s233/s241 -> Wii, s232 -> 3DS) differ only in guest data
    (2 bytes: word 9 low byte and its THUM copy, + 4 section-CRC bytes); 0 differ elsewhere.
  - monado03: refused by 3G, converted by 3H.

## E - protected files
- scripts/protect3h.py = 3G set + release_candidate_3G. Start manifest taken before the engine patch (4,789 files);
  final check in G.

## F - full rerun (scripts/run_all_suites.sh -> logs/*.log, logs/suites_summary.txt)
- First run (logs/first_run): 3H 16, 3G 16, root 136 (1 skip), 3A 41, 3D 21, 3E 24, 3F 34, GUI 20 + 39 all OK;
  3C 3 failures and 3B 1 failure, all from a frozen-engine or older-export input meeting the 3H layout (test updates in C).
- After patch_tests_for_3h.py: 3H 17, 3C 22, 3B 65 all OK.
- Final: root 136 (1 skip), 3A 41, 3B 65, 3C 22, 3D 21, 3E 24, 3F 34, 3G 16, 3H 17, GUI 20 + 39 - all OK.
- Slot 03: converts (story 170, party [1, 2, 5, 4, 6], guests [42]), and the unchanged Wii -> DE -> Wii return is
  byte-identical (3H test `test_unchanged_return_to_the_wii_is_byte_identical`).

## G - protected files, end
- protect3h.py check final: 4,789 files unchanged, none added (manifests/protected_final.json).
- Not done (no release asked for): no version bump (stamps still 3G-rc1), no build, no package test, no commit or push,
  nothing posted on the issue. A release would add make_3h / build / package tests as in 3G, and should rerun this
  rerun on the packaged app.

## H - release 3H-rc1 (asked for after G)
- scripts/make_3h.py: phase3h/gui = phase3g/gui with 3H-rc1 stamps (APP_VERSION, version_info 0.9.7.0, spec); engine
  stamps (sidecar, xc3dservice, xcsync, the 2G service test); phase3h/tests_gui + tests_gui_3a = the 3G GUI suites
  pointed at phase3h/gui. No layout or message change in the GUI.
- PyInstaller build (same toolchain as 3G: Python 3.14.5, OpenSSL 3.0.20, PySide6/Qt 6.12.0, PyInstaller 6.22.3):
  207/211 program files byte-identical to 3G-rc1 (only the 3 exes and base_library.zip differ), so the license texts
  are reused from phase3g/docs/package_licenses.
- Full rerun after the version bump (run_all_suites.sh, GUI suites now on phase3h): root 136 (1 skip), 3A 41, 3B 65,
  3C 22, 3D 21, 3E 24, 3F 34, 3G 16, 3H 17, GUI 20 + 39 - all OK. The research-run logs are in logs/research_run.
- Package tests on the staged folder (build_rc_3h.py --app-only, 227 files): 3H 31/31 (scripts/package_test_3h.py:
  the 3G checks + slot 03 converts with [42], returns byte-identical, packaged = source; DE 232 -> Wii carries Alvis
  and returns byte-identical; the Wii game's save of the 2F s232 export returns with Alvis kept), 3B 19/19, 3A 32/32.
- protect3h check final_release: 4,789 files unchanged, none added.
- release_candidate_3H (536 files; build_rc_3h.py). XCSaveConverter/ = the package-tested staged folder, byte for
  byte (227 files).
- zip_release_3h.py -> work/release/XCSaveConverter-3H-rc1-win-x64.zip
  (sha256 9458d9e8b730df6762cb5ba2bf11afae7a22daebf68764ad1e63fc472e4e2b8c, 47,416,888 bytes) + SHA256SUMS.txt.
- Docs: PHASE3H_SUMMARY.md (new), KNOWN_LIMITATIONS.md (3H table; L-R fixed; new L-U), README.md,
  RELEASE_READINESS.md, CHARACTER_STATE_MATRIX.md, THIRD_PARTY_NOTICES.md; 3G versions in docs/previous_3G; release
  notes docs/RELEASE_NOTES_3H-rc1.md.
