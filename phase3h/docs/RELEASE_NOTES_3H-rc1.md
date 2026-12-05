**3H-rc1 converts the last save from [issue 1](https://github.com/thekojac304/xenoblade-save-converter/issues/1) that 3G still refused.** One slot of the reported Wii save (story 170) stopped with `party member(s) [42] cannot be in the party at scenario 170`. Entry 42 is Alvis travelling with the party as a guest, not a party member. The save now converts to the Definitive Edition with Alvis kept. Exports from the DE to the Wii and 3DS now keep him too.

Release candidate 3H-rc1 of the Xenoblade Chronicles save converter and Sync Hub for Windows. It converts one playthrough between three versions of the game: the **Wii** release, the **Definitive Edition** (save format v10) and **Xenoblade Chronicles 3D** on the **New 3DS**. It is tested in emulators only.

## Download and setup

`XCSaveConverter-3H-rc1-win-x64.zip` is a portable folder for Windows 10/11 x64. Unzip it, keep the folder together, and start `XCSaveConverter.exe`. You don't need to install anything or have Python. `SHA256SUMS.txt` lists the zip's SHA-256.

- **Game tables, made in the app.** On first start, click **Set up game data…** and select your extracted Wii game files and your Definitive Edition romfs dump. The app builds the tables itself; no Python is needed. The tables are not included in the download. Tables you set up with 3F or 3G still work.
- **Programs in the folder:**
  - `XCSaveConverter.exe` is the desktop app, with a Sync Hub tab and a Convert one save tab.
  - `xcconv.exe` is the converter on the command line.
  - `xcsync.exe` is the Sync Hub on the command line.
- **Guides in the folder:** `GUI_USER_GUIDE.md`, `SYNC_HUB_USER_GUIDE.md`, `KNOWN_LIMITATIONS.md`, `SYNC_KNOWN_LIMITATIONS.md`, `PHASE3H_SUMMARY.md` and `PHASE3G_SUMMARY.md`.

## What 3H changed

- **NPCs travelling with the party are carried over.** The Wii party list has 12 slots: 9 for party members and 3 for the NPCs the story has travelling with the party. A story script fills those 3 slots, and the Definitive Edition keeps the same list with the same NPC numbers. Earlier versions read all 12 slots as party members.
  - **Wii/3DS → DE:** a save with a guest (seen with Alvis at story 170) was refused. It now converts with the same party and the same guest.
  - **DE → Wii/3DS:** the DE's own saves have Alvis as a guest at story 232–241. Earlier versions left him out of the Wii/3DS save, without an error, and cleared the guest slots when the party had changed. 3H writes the guest list in every export.
  - **Older exports still come back right.** When you return a save with its conversion record, as the Sync Hub always does, and the guests didn't change during your session on the other platform, the save you return to keeps its own guest list. So a DE save exported by 3G or older keeps Alvis when it comes back. The Sync Hub accepts this one difference when it checks a conversion.
- **Unchanged round trips stay exact.** Converting the reported save to the DE and straight back gives the same Wii save, byte for byte. DE → Wii → DE with Alvis is exact too.
- **How the slots were identified:** in the Wii game's code, the party checks read only the first 9 slots, and only the script command that sets guests writes the last 3. The DE game has the same command and stores the same NPC numbers. Both games' NPC tables give number 42 to Alvis.
- **Still refused, never guessed:** a guest that isn't the same NPC in both games, or more guests than the Wii keeps. Neither has been seen in a save.
- Everything else converts byte-identically to 3G. Of 33 cases both versions convert, 29 are identical and 4 differ only in the guest slot. The app looks the same.
- All earlier test suites and the GUI tests were rerun and pass. The package tests passed in a clean directory without Python.

## Conversion directions (emulator results)

| Direction | Status |
|---|---|
| Wii → DE | Validated |
| DE → Wii | Partially validated (no Wii story event played after an export) |
| Wii → 3DS | Validated |
| 3DS → Wii | Validated |
| DE → 3DS | Partially validated (combat and travel on the 3DS not covered) |
| 3DS → DE | Validated |

3H was checked on saves written by the games and on the converter's own round trips. No game was played after a 3H conversion with a guest.

## Known limitations

- Untested on a real New 3DS or on Android devices. Keep backups.
- A Wii/3DS save exported by 3F or older, where you then linked more skills in the Wii/3DS game, can be refused. Workaround: unlink those skills, convert, and link them again in the DE.
- The Wii game didn't play the 288 → 291 reunion.
- Only a sample of the story was played after conversion. Endgame chapters and Future Connected weren't covered.

## License

MIT for the converter's own code and documentation ([LICENSE](https://github.com/thekojac304/xenoblade-save-converter/blob/main/LICENSE)). The package also contains:
- Python 3.14.5 (PSF, with its bundled libraries);
- OpenSSL 3.0.20 (Apache-2.0);
- PySide6 and Qt 6.12.0 (LGPLv3, dynamically linked and replaceable);
- the Microsoft C/C++ runtime;
- the PyInstaller bootloader (GPL with the bootloader exception).

Their license texts are in the package's `LICENSES\` folder, and [THIRD_PARTY_NOTICES.md](https://github.com/thekojac304/xenoblade-save-converter/blob/main/THIRD_PARTY_NOTICES.md) has the details. *Xenoblade Chronicles* is a trademark of Nintendo and Monolith Soft. This project isn't affiliated with them.
