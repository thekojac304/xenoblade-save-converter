# Phase 3I checkpoint

## A. Audit after 3H (2026-12-05) — done, report only

Requested after the 3H-rc1 release: look for more issues like the 3H guest bug (data taken from the template/base,
layouts inferred from data shape, guards that only one direction has). Report: `AUDIT_REPORT.md`.

* Scripts (read-only apart from `phase3i/work`, `phase3i/logs`):
  * `scripts/template_dependence.py`: 60 DE → Wii and 42 Wii → DE conversions onto different destinations.
  * `scripts/base_copy_detail.py`: splits the destination-dependent bytes into pure copies and mixed bytes.
  * `scripts/wii_to_de_regions.py`: names the Wii → DE pure copies.
* Result: no second bug of the 3H kind. Ranked findings:
  1. DE mirror flags 0x3550–0x3617 from the template contradict the carried block 0x346C (the DE keeps the
     contradiction).
  2. Event-award counter slots are carried in one direction only.
  3. Unknown Wii fields (Shulk +0x130 block, +0x2AC) come from the base.
  4. Template stored gear stays live for characters who have joined.
  5. DE 269 onto a 3D-era 291 Wii base is refused by the read-back.
  6. No DE → Wii counterpart of the unfinished-return refusal.
  7. DE → Wii art manuals never tested with real data.
  8. Unidentified DE regions.
* Proposed 3I scope: listed at the end of the report. **Nothing changed in the converter. No commit.**
* `work/` holds conversions of the issue reporter's saves: never distribute or commit. Git ignores `phase3i/`
  completely for now.

## B. 3I fixes (2026-12-06) — the user approved findings 1, 2, 5 and 6 plus documentation of the rest

Engine changes (direct edits in `tools/`; the diff against 3H-rc1 is in git):
* `flag_transplant_eval.py`:
  * Finding 1: `MIRROR_A/B/N`; after the transplant, a mirror bit is cleared where its partner 0x346C+i was set in
    the destination and is clear after the transplant. Logged as flag note `mirror_cleared`. First version cleared
    every bit without its partner: the root/3C suites showed `de_s154`/`de_s156` (DE game saves with converter
    history) hold 0x35B8 without 0x34D4, and a return dropped it. Narrowed so a return keeps the DE's own state.
  * Finding 2 (corrected direction): `HOLD16_AWARDS` = 0x86, 0xB8, 0xC2, 0xC4–0xC6, kept from the DE template like
    HOLD16 in Wii → DE.
* `de_to_wii.py`:
  * Finding 5: the base's link-row layout is recognised with `main_chars(base story)`. A row is 'same' only when the
    base is in the games' order for its own era and holds the same partner in that row. A record outside the base's
    era is never 'same'. With both saves in one era this is identical to 3H.
  * Finding 6: `stored_gear.de_unfinished_returns` is added to the compatibility problems.
* `stored_gear.py`: `de_unfinished_returns` / `de_unfinished_message` (finding 6). A party member of the current era
  with an empty weapon reference and live stored entries is refused. In the scan, 0 of 12,965 party records across
  2,590 DE saves of the research folder had an empty weapon.

Tests: `tests/test_phase3i_audit.py` (16). `XC_ENGINE_ROOT=<tree>` runs them against another engine: on
`release_candidate_3H/source`, 8 of them fail (every fix's core test), as intended.
Earlier tests: `scripts/patch_tests_for_3i.py` (idempotent; 3H copies in `docs/previous_tests_3H`) updates 6 tests in
`tests/test_phase2d.py` (baseline hash), `tests/test_phase2g_service.py` and `phase3h/tests_gui_3a/test_phase2h_gui.py`
(2F-rc1 comparisons allow the 3I-fix bytes; GUI hash prefix a3e6e58b), `phase3b/tests/test_synchub.py` (replay generation 1: exactly 0x5C3 bit 0 = mirror 0x35B8 and 0xF34 = award
130) and `tests/test_phase2f_inventory.py` (`unequip_all` also clears the party's stored gear).
`scripts/old_test_diffs.py`: the 3H engine still gives the old 2D hash; 3I differs in 1 mirror + 1 award byte.
Parity: `scripts/parity_3h.py` (3H parity cases + the audit census) against `release_candidate_3H/source`.
136 cases, 135 converted by both: 83 identical, 52 differ only in 3I-fix bytes (award+mirror 38, mirror 4, award 5,
link rows + section CRC 5: DE 206/232/233/241/258 onto w291g, now the same rows as on the other bases), 0 elsewhere.
Every mirror change is a first export onto a template (default or a DE save used as template).
3I only: DE 269 onto w291g (3H refused). 3H only: none. Census DE → Wii: 60/60 pass the read-back.
Suites: `scripts/run_all_suites.sh` (logs in `phase3i/logs`). Final: all pass, 451 tests (1 skipped as in 3H). The 3B
and GUI-3A suites were rerun in full after their test patches (`*_rerun.log`); no engine change after the full run.
Docs: KNOWN_LIMITATIONS (3I table, L-V..L-Y, untested list), AUDIT_REPORT update and correction of finding 2,
`PHASE3I_SUMMARY.md`. No version bump, no release, no commit yet.

## C. Release 3I-rc1 (2026-12-06; the user said "Yes" to releasing as in 3H)
- `scripts/protect3i.py` = 3H set + release_candidate_3H; start manifest at the start of the release (5,326 files);
  check final_release: unchanged, none added.
- `scripts/make_3i.py`: phase3i/gui = phase3h/gui with 3I-rc1 stamps (APP_VERSION, version_info 0.9.8.0, spec); engine
  stamps (sidecar, xc3dservice, xcsync, the 2G service test); phase3i/tests_gui + tests_gui_3a = the 3H GUI suites
  pointed at phase3i/gui. `patch_tests_for_3i.py` then patches the 3I copy of test_phase2h_gui.py (the 3H copy was
  restored to its committed state) and the 3A package check (exactly bytes 0x5C3/0xF34 vs the 2F save; hash a3e6e58b).
- PyInstaller (Python 3.14.5, OpenSSL 3.0.20, PySide6/Qt 6.12.0, PyInstaller 6.22.3): 207/211 program files
  byte-identical to 3H-rc1 (the 3 exes and base_library.zip differ); license texts reused.
- Suites after the bump (logs/suites_summary.txt; pre-bump logs in logs/pre_bump): 3I 16, 3H 17, 3G 16, root 136
  (1 skip), 3A 41, 3C 22, 3D 21, 3E 24, 3F 34, 3B 65, GUI 20 + 39 - all OK.
- Package tests on the staged folder (build_rc_3i.py --app-only, 227 files): 3I 39/39 (scripts/package_test_3i.py: the
  3H checks + Wii 150 -> DE without mirror orphans and with the template's award counter, the DE game's 156 save
  keeps 0x35B8 through a played Wii trip, DE 232 keeps award 130 = 508 through a played Wii trip, DE 269 onto the
  3D-era 291 base with the DE's links, the unfinished return refused by name, packaged = source twice), 3B 19/19,
  3A 32/32.
- release_candidate_3I (551 files; build_rc_3i.py). XCSaveConverter/ = the package-tested staged folder, byte for
  byte (227 files). The audit report is in the RC as PHASE3I_AUDIT_REPORT.md.
- zip_release_3i.py -> work/release/XCSaveConverter-3I-rc1-win-x64.zip
  (sha256 6d9bb032e5d43e205dea14fd74954e0f141014ce17f3173c4781557278cf6370, 47,424,325 bytes) + SHA256SUMS.txt.
- Docs: PHASE3I_SUMMARY.md, KNOWN_LIMITATIONS.md, README.md, RELEASE_READINESS.md, CHARACTER_STATE_MATRIX.md,
  THIRD_PARTY_NOTICES.md; 3H versions in docs/previous_3H; release notes docs/RELEASE_NOTES_3I-rc1.md.
- Git: .gitignore whitelists phase3i/ (work, logs, manifests, build and dist stay ignored by /phase*/*) and
  phase3i/AUDIT_REPORT.md.

