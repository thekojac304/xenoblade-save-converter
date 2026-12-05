# Phase 3G summary — XC Save Converter 3G-rc1

**What changed for you**

* **Wii saves with linked skills now convert.** Converting a Wii or 3DS save to the Definitive Edition stopped with
  "Something in this save has no equivalent" (`unresolved mappings: ['char:skill_link_row']`) whenever a character
  had a skill linked from Dunban, Sharla, Riki, Melia or Fiora. Reported on GitHub (issue 1) with a genuine Wii
  save; thank you for sending it.
* **The cause was the converter, not your save (G1).** Each character has six skill-link rows, one per other party
  member. The games store them in the order Shulk, Reyn, Dunban, Sharla, Melia, Riki, Fiora; the converter assumed
  Shulk, Reyn, Fiora, Dunban, Sharla, Riki, Melia. Only the first one or two rows agree.
* **DE → Wii/3DS was affected too, without an error.** 3F and older exports put links and unlocked link slots into
  other characters' rows: in a story-291 save, 27 of 62 linked skills landed in another character's row, and some
  rows got more unlocked slots than that pair's affinity gives. 3G writes every row in the games' order.
* **Older exports still come back.** A Wii/3DS save written by 3F or older (rows in the old order) is recognised from
  its linked skills and read correctly, so returning it to the DE gives back exactly the links the DE had. Where a
  character has no telling links, the unlocked slots decide (G1b): in the games' order no row ever holds more slots
  than its pair's affinity allows, so a row that does marks the old layout. Exporting onto such a save rewrites the
  rows of every character that changed in the DE; unchanged characters keep their exact bytes, as before.
* **Unchanged returns stay exact (G3).** Converting a Wii save to the DE and straight back gives the Wii save back
  byte for byte, including the reported saves (their two copies of Fiora's skill data differ by one byte, which the
  converter used to "repair").
* **Fiora's later form keeps skills from before she left (G2).** On the Wii, the skill nodes she learned before leaving
  keep their earlier ids after she rejoins. 3F refused such saves (limitation L-H); 3G converts them as learned
  skills, which is how the Definitive Edition itself carries them over at the rejoin.
* Everything else gives the same result as 3F, byte for byte (31 parity cases: 14 identical, 17 differ only in
  skill-link rows). The app looks the same.

**How we know the order** (`phase3g/scripts/link_order_evidence.py`)

| Check | Old order (2C–3F) | Games' order (3G) |
|---|---|---|
| Genuine Wii saves (issue 1, 3 slots): linked skills sitting in their own character's row | 49 of 78 | **78 of 78** |
| Same saves: rows with more unlocked slots than the pair's affinity allows | 9 | **0** |
| The 3DS game's own re-derivation (the 9 rows it raised in a 3F-era test, limitation L-I) | 0 of 9 explained | **9 of 9 explained** |

**Where things are**

| | |
|---|---|
| Application | `release_candidate_3G\XCSaveConverter\XCSaveConverter.exe` (no Python needed) |
| Fix and evidence | `tools/canon.py` (`WII_LINK_ORDER`, `wii_link_sources`, `wii_link_slots`), `phase3g/scripts/patch_engine_3g.py`, `phase3g/scripts/link_order_evidence.py`, `phase3g/scripts/legacy_layout_survey.py` |
| Tests | `phase3g/tests/test_phase3g_links.py`, parity `phase3g/scripts/parity_3f.py`, package test `phase3g/scripts/package_test_3g.py`; four earlier tests that pinned the old row order or the Fiora-8 refusal updated by `phase3g/scripts/patch_tests_for_3g.py` (3F versions in `phase3g/docs/previous_tests_3F`) |
| Limits | `KNOWN_LIMITATIONS.md` (3G table at the top; new: L-R, L-S, L-T) |

**Not done / still open:** one slot of the reported save (story 170) is still refused: its party list holds an
unexplained entry (42) after the real party (L-R). The fix was checked on game-written saves and the converter's own
round trips; no game was played after a 3G conversion. Real hardware remains untested. `release_candidate_3F` and
earlier releases are untouched.
