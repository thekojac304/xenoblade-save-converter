# Phase 3H summary — XC Save Converter 3H-rc1

**What changed for you**

* **The last reported save now converts.** One slot of the Wii save sent with GitHub issue 1 (story 170) was refused
  with `party member(s) [42] cannot be in the party at scenario 170`. 3G called it an unexplained party entry
  (limitation L-R) and did not guess. It converts in 3H, with the same party as on the Wii.
* **Entry 42 is Alvis travelling with the party.** The Wii party list has 12 slots. The first 9 are party members.
  The last 3 are the NPCs the story has travelling with the party, which the games call guests. A story script sets
  them (the command `makeGuestParty`), and 42 is Alvis's NPC number. Converters before 3H read all 12 slots as party
  members, so a save with a guest was refused.
* **The Definitive Edition keeps the same list.** The DE game has the same script command and stores the guest list
  in its own party data (party block +0x20), with the same NPC numbers. 3H carries the list in both directions.
* **DE → Wii/3DS was affected too, without an error.** The DE game's own saves at story 232–241 have Alvis
  travelling with the party. Exports to the Wii/3DS by 2F–3G left him out. Exports that also changed the party
  cleared the Wii guest slots. 3H writes the guest list in every export, and party changes leave it alone.
* **Older exports still come back right.** When a return uses the conversion record (sidecar), as the Sync Hub always
  does, and the guest list didn't change during your session on the other platform, the save it goes back to keeps
  its own list. Two cases:
  - A DE save exported to the Wii by 3G or older, then returned to the DE, keeps Alvis in the DE.
  - A Wii save whose DE copy came from 3G or older keeps its own guest when it returns to the Wii.

  The Sync Hub accepts exactly this difference when it checks a conversion.
* **Unchanged returns stay exact.** Converting the reported slot to the DE and straight back gives the Wii save back
  byte for byte. The same holds for DE → Wii → DE with Alvis.
* **Only guest data changed.** Everything else gives the same bytes as 3G. Of 33 cases both versions convert, 29 are
  identical. The other 4 (DE story 232, 233 and 241 to the Wii, 232 to the 3DS) differ only in the guest slot and its
  checksum. The app looks the same.

**How we know** (`phase3h/scripts/guest_evidence.py`, every check asserted)

| Check | Result |
|---|---|
| Wii code: what reads the party list | The party check and the member lookup use slots 0–8 only; slots 9–11 are written only by the script command `makeGuestParty` |
| DE code: the same script command | It stores up to 4 ids at party block +0x20, with a count at +0x28 |
| NPC tables (FLD_npclist) | The DE's table extends the Wii's. All 384 named Wii rows have the same name under the same number in the DE. 42 = Alvis in both |
| Saves under the research folder (465 unique files) | Wii slots 9–11 are set only in the reported slot 03 (`[42]`). The DE game's own saves hold `[42]` at story 232, 233 and 241 |
| A Wii save without its guest | The Wii game played a 2F export of the DE story-232 save, which lacked Alvis, without a problem. A missing guest does not stop the game |

**What is still refused, never guessed**

- A guest that is not the same NPC in both games' tables. Named rows must have the same name; unnamed rows the same
  model.
- A DE guest list longer than the Wii's three slots.

Neither has been seen in any save (limitation L-U).

**Where things are**

| | |
|---|---|
| Application | `release_candidate_3H\XCSaveConverter\XCSaveConverter.exe` (no Python needed) |
| Fix and evidence | `tools/wii_save.py` (`GUESTS`, `guests`), `tools/de_save.py` (`guests`, `guest_count`), `tools/canon.py` (`guest_problems`), `tools/convert.py` (`write_guests`), `tools/de_to_wii.py`, `tools/reimport.py` (`guests_three_way`), `phase3h/scripts/patch_engine_3h.py`, `phase3h/scripts/guest_evidence.py` |
| Tests | `phase3h/tests/test_phase3h_guests.py` (17), parity `phase3h/scripts/parity_3g.py`, package test `phase3h/scripts/package_test_3h.py`. Five earlier tests whose inputs assumed the 3G layout were updated by `phase3h/scripts/patch_tests_for_3h.py` (3G versions in `phase3h/docs/previous_tests_3G`) |
| Limits | `KNOWN_LIMITATIONS.md` (3H table at the top; L-R fixed, new: L-U) |

**Not done / still open:** no game has loaded a 3H conversion with a guest yet. The guest list is carried slot for
slot with the same NPC numbers, and both games have the same script command for it. Real hardware is still untested.
`release_candidate_3G` and earlier releases are untouched.
