**3G-rc1 fixes the skill-link error reported in [issue 1](https://github.com/thekojac304/xenoblade-save-converter/issues/1).** Wii and 3DS saves with skills linked from Dunban, Sharla, Riki, Melia or Fiora stopped with "Something in this save has no equivalent (`unresolved mappings: ['char:skill_link_row']`)". They now convert to the Definitive Edition. Exports to the Wii and 3DS also put every skill link in the right row now. If you use the Wii or 3DS, please update.

Release candidate 3G-rc1 of the Xenoblade Chronicles save converter and Sync Hub for Windows. It converts one playthrough between three versions of the game: the **Wii** release, the **Definitive Edition** (save format v10) and **Xenoblade Chronicles 3D** on the **New 3DS**. It is tested in emulators only.

## Download and setup

`XCSaveConverter-3G-rc1-win-x64.zip` is a portable folder for Windows 10/11 x64. Unzip it, keep the folder together, and start `XCSaveConverter.exe`. You don't need to install anything or have Python. `SHA256SUMS.txt` lists the zip's SHA-256.

- **Game tables, made in the app.** On first start, click **Set up game data…** and select your extracted Wii game files and your Definitive Edition romfs dump. The app builds the tables itself; no Python is needed. The tables are not included in the download. Tables you set up with 3F still work.
- **Programs in the folder:**
  - `XCSaveConverter.exe` is the desktop app, with a Sync Hub tab and a Convert one save tab.
  - `xcconv.exe` is the converter on the command line.
  - `xcsync.exe` is the Sync Hub on the command line.
- **Guides in the folder:** `GUI_USER_GUIDE.md`, `SYNC_HUB_USER_GUIDE.md`, `KNOWN_LIMITATIONS.md`, `SYNC_KNOWN_LIMITATIONS.md`, `PHASE3G_SUMMARY.md` and `PHASE3F_SUMMARY.md`.

## What 3G changed

- **Skill-link rows are read and written in the games' order.** Each character has six skill-link rows, one per other party member. The Wii and 3DS games store them in the order Shulk, Reyn, Dunban, Sharla, Melia, Riki, Fiora. Earlier versions assumed Shulk, Reyn, Fiora, Dunban, Sharla, Riki, Melia; only the first rows agree.
  - **Wii/3DS → DE:** saves with links from the other characters were refused. They now convert with every link kept.
  - **DE → Wii/3DS:** earlier versions put some links and unlocked link slots in the wrong character's row, without an error. In a story-291 test save, 27 of 62 linked skills were affected. 3G writes every row in the games' order. If you exported a DE save to the Wii or 3DS with an earlier version, export it again with 3G.
  - **Older exports still come back.** A Wii/3DS save written by 3F or older is recognised, from its linked skills or, where those can't tell, from its unlocked link slots, and read in the old order. It returns to the DE with exactly the links and unlocked slots the DE had.
- **Fiora's later form keeps skills learned before she left.** On the Wii, those skill nodes keep their earlier IDs after she rejoins. Earlier versions refused such saves; 3G converts them as learned skills, as the Definitive Edition does at the rejoin.
- **Unchanged round trips stay exact.** Converting a Wii save to the DE and straight back gives the same Wii save, byte for byte.
- **How the order was established:** in the reported saves, 78 of 78 linked skills sit in their own character's row under the games' order, against 49 of 78 under the old one. The 3DS game's own corrections of link rows in an earlier test (9 rows) are all explained by the games' order and none by the old one.
- Everything else converts byte-identically to 3F (31 cases compared: 14 identical, 17 differ only in skill-link rows). The app looks the same.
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

3G was checked on saves written by the games and on the converter's own round trips. No game was played after a 3G conversion.

## Known limitations

- Untested on a real New 3DS or on Android devices. Keep backups.
- One of the reported saves (story 170) is still refused: its party list holds an entry (42) that the converter can't explain, so it doesn't guess.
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
