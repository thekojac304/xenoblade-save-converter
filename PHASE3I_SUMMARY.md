# Phase 3I summary — XC Save Converter 3I-rc1 (audit fixes after 3H)

After the 3H guest bug, the whole save was audited for more bugs of that kind (`phase3i/AUDIT_REPORT.md`). The audit
looked for data the converter takes from the destination save instead of the source, layouts read from data that no
save could check, and refusals that only one direction has. It found no second bug of the 3H kind. 3I fixes the four
findings that change conversions (1, 2, 5, 6) and documents the other four (3, 4, 7, 8).

**What changed for you**

* **DE-only flags no longer contradict the flags that are carried (finding 1).** The DE keeps a copy of a block of
  story flags at 0x3550–0x3617. In every DE save with no conversion in its history, each is set only if its partner
  at 0x346C + i is set. The Wii has no copy, so a Wii/3DS → DE export took it from the DE template. Up to 56 flags
  could then be set whose partner was clear. 3I clears a flag only where the template had both and the Wii save
  clears the partner. It never sets a flag. A flag the DE save already holds without its partner is kept: the DE
  game's own saves at 154 and 156, which come from an earlier conversion, hold one, and a return gives the DE back
  what it saved.
* **The DE's own award counters survive a trip to the Wii (finding 2).** Award counters 70, 120, 130 and 132–134 are
  per game: the two games count them differently. 3H copied the Wii's values into the DE, so a return replaced the
  DE's own count (the DE game save at story 232 holds 508 for award 130; the DE's save at 233 after a Wii trip held 1).
  3I keeps them from the DE save, which on a return is the DE's own. DE → Wii/3DS already kept the Wii's own values
  and is unchanged.
* **A DE save before Fiora's return (275) now exports onto a Wii/3DS save after it that a 3D-era converter wrote
  (finding 5).** 3H refused it ("independent read-back differs: /characters/1/link_unlock/7"). Cause, confirmed in
  the code: 3H checked the base's skill-link rows against the DE save's era instead of the base's own. The base's
  old row order then passed as the current one, and a row kept the base's state for a different partner. 3I reads
  the base in its own era and writes a row from the DE save unless the base holds the same partner in that row. With
  both saves in one era nothing changes.
  * The same mistake gave five DE saves at story 206–258 onto that base some of the base's skill states in Shulk's
    link rows, without an error (the read-back does not compare those state bytes). 3I writes those rows from the DE
    save, with the same bytes as on the other five Wii bases of the census (parity below).
* **DE → Wii/3DS refuses an unfinished return (finding 6).** Wii → DE already refused a party member whose equipment
  was still held after a story separation. 3I adds the same check to DE → Wii/3DS: a party member with no weapon
  and equipment still in the DE's stored-equipment table is refused by name, and nothing is written. No save has this
  state: 0 of 12,965 party records in 2,590 DE saves of the research folder.
* **Nothing else changed.** The app looks the same; only its version is now 3I-rc1.

**Documented, no change in behaviour** (`KNOWN_LIMITATIONS.md`)

| Finding | Where |
|---|---|
| 3. Unknown Wii character fields (Shulk +0x130–+0x177, every record +0x2B4–+0x2BB) come from the Wii base | L-V |
| 4. The default DE template's stored starting gear stays for characters who have joined | L-W |
| 7. DE → Wii/3DS art manuals were never tested with real data | "Not tested at all" |
| 8. About 2.5 KB of DE-only data with no identified meaning comes from the template | L-X |
| First Wii/3DS → DE exports take the DE-only flags and the per-game award counters from the template | L-Y |
| The 3DS tables at 0xEFF0 / 0xF410, inferred in 3A, are confirmed by seven 3DS game saves | 3I table |

**How we know**

| Check | Result |
|---|---|
| New tests `phase3i/tests/test_phase3i_audit.py` | 16, all pass. Run against the 3H engine (`XC_ENGINE_ROOT=release_candidate_3H/source`), 8 fail: the core test of each fix |
| Audit census, DE → Wii/3DS (10 DE game saves × 6 Wii bases) | 60 of 60 convert and pass the independent read-back (3H: 59, one refused by finding 5) |
| Parity against the 3H-rc1 engine (`phase3i/scripts/parity_3h.py`): the 3H parity cases, the issue-1 saves and the audit census | 136 cases, 135 converted by both. 83 identical. 52 differ only in bytes of a 3I fix: 38 award counters and mirror flags, 4 mirror flags only, 5 award counters only, 5 link rows and their section checksum (the DE 206–258 saves onto the era-crossing 291 base). 0 differ anywhere else. Every mirror-flag change is a first export onto a template. 3I only: DE 269 onto that base. 3H only: none |
| Finding 6 false positives | 0 in 2,590 DE saves |
| The first flag rule (clear every mirror flag without its partner) | Caught by the 3C suite: it compares a return with the DE game's own save after the same play, and the rule dropped 0x35B8, which that save keeps. Narrowed to the rule above; new test `test_return_keeps_a_bit_the_des_own_save_holds_without_its_partner` |
| Earlier tests that assumed 3H behaviour (`phase3i/scripts/patch_tests_for_3i.py`, 3H versions in `phase3i/docs/previous_tests_3H`) | 6 tests in 5 files. The 2D baseline hash, the 2F-rc1 comparisons of the 2G CLI and of the GUI's first Wii → DE conversion (whose hash prefix is now a3e6e58b), and generation 1 of the 3B emulator-cycle replay now allow exactly the 3I-fix bytes (`phase3i/scripts/old_test_diffs.py`: the 3H engine still gives the old hash; 3I differs in one mirror byte and one award byte). In the replay these are mirror flag 0x35B8 and the award-130 counter; the rest of the chain, which replays the games' own saves, is unchanged and passes. The two 2F capacity tests took every weapon off, which with the template's stored gear (L-W) now reads as an unfinished return; their helper also clears the party's stored gear |
| Every suite (`phase3i/scripts/run_all_suites.sh`, logs in `phase3i/logs`) | 451 tests pass, 1 skipped as in 3H: 3I 16, 3H 17, 3G 16, root 136, 3A 41, 3B 65, 3C 22, 3D 21, 3E 24, 3F 34, GUI 20 + 39. The first full run found the over-wide flag rule (root, 3C) and the 6 earlier tests above. Final run after the 3I-rc1 version bump, GUI suites on `phase3i/gui`: all pass |

**Where things are**

| | |
|---|---|
| Fixes | `tools/flag_transplant_eval.py` (`MIRROR_A/B/N`, `HOLD16_AWARDS`), `tools/de_to_wii.py` (link rows, unfinished-return problem), `tools/stored_gear.py` (`de_unfinished_returns`, `de_unfinished_message`) |
| Audit | `phase3i/AUDIT_REPORT.md`, scripts in `phase3i/scripts` (`template_dependence.py`, `base_copy_detail.py`, `wii_to_de_regions.py`) |
| Application | `release_candidate_3I\XCSaveConverter\XCSaveConverter.exe` (no Python needed) |
| Tests | `phase3i/tests/test_phase3i_audit.py`, package test `phase3i/scripts/package_test_3i.py`, `phase3i/scripts/parity_3h.py`, `phase3i/scripts/run_all_suites.sh` (logs in `phase3i/logs`), `phase3i/scripts/patch_tests_for_3i.py`, `phase3i/scripts/old_test_diffs.py` |
| Limits | `KNOWN_LIMITATIONS.md` (3I table at the top; new L-V to L-Y) |

**Not done / still open**

* No game has loaded a 3I conversion yet. The flag change only clears flags into a state every DE save without a
  conversion in its history has. The award change keeps values the DE wrote itself. The link-row change writes the
  same rows 3H writes when both saves are in one era.
* Real hardware is still untested. `release_candidate_3H` and earlier releases are untouched.
* `phase3i/work` holds conversions of the issue reporter's saves: never distribute or commit it.
