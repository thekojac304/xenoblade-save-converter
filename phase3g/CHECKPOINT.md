# Phase 3G checkpoint log (newest last)

## Trigger
- GitHub issue 1 (thekojac304/xenoblade-save-converter): Wii → DE stopped with "Something in this save has no
  equivalent … unresolved mappings: ['char:skill_link_row']". The reporter's genuine Wii saves (`monado01`–`03`,
  stories 160 / 332 / 170) are in phase3g/inputs/issue1. They are not tracked and not distributed.

## A - diagnosis
- The refusal came from phase2c's link-row check: each of rows 5..10 must hold skill ids of its source character
  ((src-1)*25 < id <= src*25). With rows read in id order (others = main chars minus self), 7 to 15 linked skills
  per slot sat in "foreign" rows.
- G1: the Wii/3DS link rows follow the game's party order 1,2,4,5,7,6, then Fiora (3, or 8 from 275), minus self.
  Evidence (link_order_evidence.py → logs/link_order_evidence.json):
  - genuine saves: linked skills in their own character's row 49/78 (id order) vs 78/78 (games' order); rows with
    more unlocked slots than the pair's affinity allows: 9 vs 0 (affinity flags 0x29+pair, slots ≈ min(5, 1+aff//1000));
  - the 3DS game's re-derivation in the 3F-era test (L-I) raised 9 rows; 0 are explained by id order, 9 by the
    games' order.
- DE → Wii/3DS had the same mistake without an error: a 291 export put 27 of 62 linked skills in another
  character's row.
- G2: monado02's Fiora-8 tree row 0 holds [51, 52, 178, 179] (Fiora-3 ids kept from before she left) → 3F refused
  (L-H). The DE carries them as learned counts at the rejoin; accepted for tree rows only (SKILL_ID_ALT {8: 50}).
- G3: the issue saves' two Fiora records differ by one mirror byte; the de_to_wii mirror sync "repaired" it, so the
  unchanged return was not byte-identical. The sync now runs only if the conversion changed the active record.

## B - implementation (patch_engine_3g.py, idempotent)
- canon: WII_LINK_ORDER, _links_fit, wii_link_sources(k, mc, rows=None). With rows that fit only the id order
  (3F-or-older exports), the id order is used, so older exports still read back exactly.
- from_wii, phase2c (row check, salt removed), de_to_wii (links written in the games' order; base order detected for
  the "same" shortcut; mirror sync G3). Unchanged characters on a legacy base keep their exact bytes (forcing a
  rewrite broke unchanged-return identity of wii_s291_dolphin_wd_game_save: 138 bytes).
- make_3g.py: phase3g/gui (APP_VERSION 3G-rc1, filevers 0.9.6.0), version stamps (sidecar, xc3dservice, xcsync,
  2G service test), tests_gui / tests_gui_3a for phase3g.
- Tests: phase3g/tests/test_phase3g_links.py (14).
- Parity with release_candidate_3F/source (parity_3f.py → work/parity_3f.json): 31 converted by both,
  14 identical, 17 differ only in skill-link rows (+ section CRC), 0 elsewhere.

## C - docs
- PHASE3G_SUMMARY.md (new); KNOWN_LIMITATIONS.md (3G table; L-R party entry 42, L-S mixed rows after a 3F-era
  export, L-T Fiora-8 early nodes); CHARACTER_STATE_MATRIX.md; XC_WII_TO_DE_PHASE2C.md (rows 5–10 note);
  THIRD_PARTY_NOTICES.md; README.md; RELEASE_READINESS.md. 3F versions in docs/previous_3F.
- License texts for the package (unchanged from the 3F-rc1.1 package): docs/package_licenses/LICENSES. Build
  toolchain checked equal to the versions they name: Python 3.14.5, OpenSSL 3.0.20, PySide6/Qt 6.12.0
  (PyInstaller 6.22.3).

## D - protected files
- protect3g.py = 3F set + release_candidate_3F; start manifest taken after the engine work (4,268 files).
- compare_3f: of 3F's final manifest (3,648 files) 7 are missing: the whole Monado folder
  (C:\Program Files\Quiver Launcher\Apps\XenobladeChroniclesDefinitiveEdition-Monado: exe, ini, live save_0) no
  longer exists. Not touched by this phase (no Monado run, nothing writes there); it was moved or removed after 3F.

## E - full rerun found five failures (before G1b) → G1b and four test updates
- First full run on the G1-G3 engine (logs/before_g1b): root 136 OK, 3A 41 OK, 3E 24 OK, 3G 14 OK, GUI 20 + 39 OK;
  3B 1 fail, 3C 2, 3D 1, 3F 1 (an earlier attempt was cut off mid-3B by a session restart: unittest_phase3b_interrupted).
- 3B TestAcceptanceReplay: the Sync Hub cycle's Wii/3DS game saves of a 3B export came back with Shulk's link
  unlocks for Dunban/Sharla swapped (DE +0xB0/+0xB4). Shulk has no linked skills, so links fit both orders and G1
  chose the games' order. legacy_layout_survey.py (36 fixtures: native, old exports, game saves of old exports):
  read in the games' order one of his rows is above its pair's affinity, in id order none; every native save has
  0 rows above affinity in the games' order. G1b = that tie-break (canon.wii_link_slots, _rows_over), used by
  from_wii, phase2c and de_to_wii's base_order. The 3B test passes unchanged.
- 3C (2): compare with the frozen 3B engine, which cannot read games'-order rows → it now gets the same save with the
  rows in its id-order layout (id_order_rows). 3D (1): Fiora-3 ids in Fiora-8's tree = G2 → converts, learned count
  kept; a Fiora-3 id in a link row still refused. 3F (1): hub 288 export vs the played 3F export → equal except link
  rows + section CRCs, characters equal canonically. patch_tests_for_3g.py; 3F versions in docs/previous_tests_3F.
- New 3G tests (16 total): genuine saves stay in the games' order under the tie-break; the 3B fixtures are recognised
  by affinity.

## F - final engine (G1-G3 + G1b): results
- Suites: root 136 OK (1 skip), 3A 41, 3B 65, 3C 22, 3D 21, 3E 24, 3F 34, 3G 16, GUI 20 + 39 - all OK.
- Evidence unchanged (78/78, 0 above affinity, 9/9); parity with 3F: 31 cases, 14 identical, 17 link rows only.
- PyInstaller rebuilt after G1b; 207/211 program files byte-identical to 3F-rc1.1 (only the 3 exes and
  base_library.zip differ). Portable folder staged with build_rc_3g.py --app-only (227 files).
- Package tests on the staged folder: 3G 26/26, 3B 19/19, 3A 32/32. (3A needs Windows-style absolute paths: with
  forward slashes its path comparisons fail - 25/32 - and with relative paths the window smoke run hangs.)

## G - release
- protect3g check final: 4,268 files unchanged.
- release_candidate_3G (520 files; build_rc_3g.py - its log copy now includes sub-folders; a first attempt stopped at
  logs/before_g1b and its partial folder was removed before the rebuild). XCSaveConverter/ = the package-tested
  staged folder, byte for byte (227 files).
- zip_release_3g.py -> phase3g/work/release/XCSaveConverter-3G-rc1-win-x64.zip
  (sha256 d3c0bda200e362fcf8c75fd2600da65787656682e4b53afd6b9c97920c0b7020) + SHA256SUMS.txt.
- GitHub: commit to main, annotated tag 3G-rc1, release with phase3g/docs/RELEASE_NOTES_3G-rc1.md. The issue itself
  is left to the owner (reply drafted, not posted).
