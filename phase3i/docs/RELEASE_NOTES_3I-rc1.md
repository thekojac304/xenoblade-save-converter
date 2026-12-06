**3I-rc1 fixes what an audit of the whole save found after the 3H bug.** The 3H bug (Alvis read as a party member) came from save data that no earlier save could check. After it, every byte the converter takes from the destination save instead of your save was checked, along with every layout read from data and every refusal that only one direction had. No second bug of that kind turned up. Four smaller defects are fixed, and four other findings are documented.

Release candidate 3I-rc1 of the Xenoblade Chronicles save converter and Sync Hub for Windows. It converts one playthrough between three versions of the game: the **Wii** release, the **Definitive Edition** (save format v10) and **Xenoblade Chronicles 3D** on the **New 3DS**. It is tested in emulators only.

## Download and setup

`XCSaveConverter-3I-rc1-win-x64.zip` is a portable folder for Windows 10/11 x64. Unzip it, keep the folder together, and start `XCSaveConverter.exe`. You don't need to install anything or have Python. `SHA256SUMS.txt` lists the zip's SHA-256.

- **Game tables, made in the app.** On first start, click **Set up game data…** and select your extracted Wii game files and your Definitive Edition romfs dump. The app builds the tables itself; no Python is needed. The tables are not included in the download. Tables you set up with 3F or later still work.
- **Programs in the folder:**
  - `XCSaveConverter.exe` is the desktop app, with a Sync Hub tab and a Convert one save tab.
  - `xcconv.exe` is the converter on the command line.
  - `xcsync.exe` is the Sync Hub on the command line.
- **Guides in the folder:** `GUI_USER_GUIDE.md`, `SYNC_HUB_USER_GUIDE.md`, `KNOWN_LIMITATIONS.md`, `SYNC_KNOWN_LIMITATIONS.md`, `PHASE3I_SUMMARY.md` and `PHASE3H_SUMMARY.md`.

## What 3I changed

- **The DE's own award counters survive a trip to the Wii or 3DS.** The two games count awards 70, 120, 130 and 132–134 differently. Earlier versions copied the Wii's values into the DE, so a return to the DE replaced the DE's own count. For example, a DE save at story 232 counts 508 for award 130, and after a trip to the Wii it came back as 1. 3I keeps the DE's values. Exports to the Wii/3DS already kept the Wii's own values.
- **First exports to the DE no longer contradict the converted story flags.** The DE keeps a copy of a block of story flags that the Wii doesn't have, so a first export took it from the DE template. Up to 56 of those copies could be set while the flag they copy was not, a combination the DE never writes itself. 3I clears them. It never sets one, and a return to the DE keeps the DE save's own flags exactly as the DE wrote them.
- **A DE save from before Fiora's return (story 275) now exports onto a later Wii/3DS save written by an older converter.** 3H refused it with `independent read-back differs: /characters/1/link_unlock/7`, because it read that Wii save's skill-link rows for the wrong part of the story. The same mistake gave five other DE saves (story 206–258) some of the Wii save's skill states on that base, without an error. Those rows now come from the DE save.
- **DE → Wii/3DS refuses an unfinished story return instead of losing gear.** Wii/3DS → DE already refused a party member whose return the game had skipped. DE → Wii/3DS now does the same: a party member with no weapon whose gear is still held from a story separation is named, and nothing is written. No save in testing has this state.
- **Everything else is unchanged.** Of 135 test conversions both versions complete, 83 are byte-identical to 3H and 52 differ only in the bytes these fixes change. The app looks the same.
- **Documented, no change in behaviour:** Wii character fields with no known meaning, the DE template's starting gear, DE → Wii/3DS art manuals (never tested with real data), and DE-only data with no identified meaning. See `KNOWN_LIMITATIONS.md` (L-V to L-Y).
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

3I was checked on saves written by the games and on the converter's own round trips. No game was played after a 3I conversion. The flag fix only clears flags into a state the DE writes itself, and the counter fix keeps values the DE wrote.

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
