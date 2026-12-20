# Civ2-Amiga

Civilization II on the Amiga, from the Mac 68k version of the game.

The Mac version was built for the Motorola 68000 family, the same processors the Amiga has. This project does not rewrite the game: the original program's own 68k code runs on the Amiga unchanged, and every call it makes to the Mac's system (memory, files, drawing, windows, menus, sound) is answered by our own code. The rules, the map, the cities, combat and the computer's play are therefore exactly the original's.

This package holds only our work. The game itself is not in it: you need your own copy of the Mac CD, and a script makes the files the port reads from it on your PC.

## What you need

### The Amiga

| | Minimum | Advised |
| --- | --- | --- |
| Processor | 68020 (a stock A1200's 68EC020 runs it, slowly) | 68030 at 50 MHz or better |
| Fast RAM | 8 MB (in the game's low-memory mode: see below) | 16 MB |
| Chip RAM | 2 MB | |
| Graphics | AGA (640x480 or 640x512 in 256 colours) | a graphics card with a 640x480 or 800x600 screen mode in 256 colours (up to 1280x720) |
| System | Kickstart and Workbench 3.0 | 3.1 |
| Hard disk | 60 MB free for the base game | 500 MB free with movies and music |

On AGA, the game is quickest on **PAL High Res Laced** (640x512, interlaced), the mode the requester offers first: on an A1200 with a 68030 at 50 MHz it answers each action in about half the time it takes on Productivity (opening a city 1.6 s against 2.8 s, a zoom 1.2 s against 2.4 s), because a 31 kHz screen takes much more of the chip memory's time. Productivity or DblPAL give a steady picture without the interlace flicker, on a monitor that shows them, at that cost in speed. A graphics card is quicker than either.

### Memory

How much fast RAM the game finds at its start decides how it runs:

* **16 MB or more**: everything, with the pictures already drawn kept in memory, so that windows open quicker.
* **From about 10 MB**: everything, with fewer pictures kept.
* **8 MB**: the game's own low-memory mode, the one the Mac version takes when its memory is short: the large pictures are left out (the city window and the opening screens are drawn on a plain background), and the city window's View button does nothing. The videos are not played either, even when they are installed: the game goes on as it does without them, and the High Council says it cannot be shown. Everything else plays the same.

### How it plays on AGA

On a 68030 with PAL interlace, the game is **barely playable**: the Mac program redraws large parts of its 256-colour screen at every step. Because the port runs the Mac's own code, those drawings come out in the Mac's format, one byte per pixel (chunky). Every change therefore has to be converted (chunky-to-planar, c2p) and written to chip RAM before it appears on screen.

Not being satisfied with that, I am working on a **new version rethought around Intuition**, the Amiga's own windows, screens and gadgets, much as the Amiga version of Colonization was, and drawn for AGA from the start. It takes as its references the Windows 32-bit *Multiplayer Gold Edition* in its last commercial release (5.4.0f, Patch 3, March 1999), [OpenCiv2](https://github.com/openciv2/openciv2) (the reconstruction of the game's source) and [Civ2 UI Additions](https://github.com/FoxAhead/Civ2-UI-Additions) (the interface improvements for MGE). Stay tuned.

### The game

The **Macintosh CD of Civilization II, MacSoft/WizardWorks, 1997**. It is the hybrid disc for 68k and Power Macintosh, and the port uses the 68k program on it: the application `Civilization II` in the folder `Civilization II for 68K`, version 1.0, the only 68k version published (there was no updater for it).

These do not work: the Windows and PlayStation versions, and the Mac *Civilization II Gold* and *Multiplayer Gold Edition*, which are for Power Macintosh only.

You need the CD as an image file: a raw `.bin` with its `.cue`, or an `.iso`, `.toast` or `.img`.

### A PC for the preparation

Use Python 3.9 or later on Windows, macOS or Linux. Run `python -m pip install machfs capstone` once. Allow 500 MB of free space in addition to the CD image.

## Installing

**Upgrading to 0.6?** Keep your saved games and `Preferences`. If you already prepared the Mac CD for 0.4 or 0.5, reuse those files and replace the program files from the new archive. For versions before 0.4, run the new `prepare.py` on your Mac CD image in a fresh folder and set aside the old `Movies` drawer. The earlier converted files also end in `.MOV` and cannot play in 0.6.

1. **Prepare the game's files on the PC.** In this folder, run `python prepare.py "path/to/your CD image.bin"`. It reads the CD's Mac volume and writes a folder `Civ2` here, about 475 MB: the CD's files in `Civ2/CD`, the game's code made ready for the Amiga (the `civ2-68k` files), the CD's videos in `Civ2/Movies` (379 MB, below), and the CD's music in `Civ2/Music` (44 MB, only from a `.bin` image with its `.cue`: an `.iso` has no music on it, and the game then plays without). If you also own a **Conflicts in Civilization** or **Fantastic Worlds** CD, give its image as a second argument (`python prepare.py "path/to/Mac CD.bin" "path/to/Conflicts.img"` or `"path/to/Fantastic Worlds.bin"`): the script then writes that CD's 17 or 23 music tracks and its Pick Music titles instead. If the script says the application is not the one it knows, the CD is a different edition and the port will probably not run it.
2. **Unpack `Civ2-Amiga-<version>.lha` on the Amiga**, wherever you like on the hard disk. It makes a drawer `Civ2` with the program `civ2` in it, and the Mac's Times, Helvetica and New York that the game lays out its windows with (`civ2-fonts`), and XHelvetica 13 for the menus and the title bar (`Fonts`, with the Workbench's Times 15 where it is missing), used when your own `FONTS:` has none.
3. **Copy the contents of the PC's `Civ2` folder into that drawer**. Put the `civ2-68k` files and the `CD` drawer beside `civ2`. Put `Movies` and `Music` there too if you want them. Avoid creating a second `Civ2` drawer inside the first.
4. **Start it**: double-click the `civ2` icon in the drawer, or from a Shell `CD` into the drawer and type `civ2`. A requester asks for the screen mode the first time. The map and side panels fill that screen even with 8 MB of Fast RAM.

Saved games go through a file requester and may be kept anywhere. The game's preferences and the files it writes by itself stay in the drawer (`Preferences`, `written`).

## The videos (optional)

Look for **59 original Mac MOV files** in the preparation report. The game plays these QuickTime movies directly on AGA and graphics cards. The 379 MB drawer contains 28 Wonders, three High Council reels, three Anarchy reels, 21 heralds, the opening, the spaceship launch and both endings. The Mac CD supplies everything in one step. No separate video converter is needed.

We recommend 16 MB of fast RAM for video. The game skips movies in its 8 MB low-memory mode. You can leave out the entire `Movies` drawer to save disk space. Movie sound is part of each MOV and works without the optional `Music` drawer.

## The music (optional)

The music plays from the `Music` drawer, made by `prepare.py` from the Mac CD (nine tracks, 44 MB) or, when you give a Conflicts in Civilization or Fantastic Worlds CD image as its second argument, from that CD instead (17 tracks, 94 MB, or 23 tracks, 131 MB). `prepare.py` also copies the add-on CD's own Pick Music titles into the game's text files. File > Pick Music lists the nine, 17 or 23 tracks of the folder, in two columns for Fantastic Worlds. If a track file is missing or cannot be read, the music goes on with another track when it can, and waits quietly when none of the tracks it plays at random is there. Put `Music` beside `CD` in the game's drawer, as with `Movies`.

## Music from a CD drive (optional)

The game can play from a disc in a drive, without a `Music` drawer: it recognises the Civilization II CD (Mac or PC, nine tracks), the Conflicts in Civilization CD (17) and the Fantastic Worlds CD (23) by the disc's table of contents, and plays the tracks with the drive's own CD audio; any other disc is ignored. The Conflicts and Fantastic Worlds titles come from the add-on CD image given to `prepare.py` as its second argument, so run it with that image first: a 17- or 23-track disc without its titles in `GAME.TXT` is skipped rather than shown with the nine Mac titles. A recognised CD takes precedence over `Music`; if it is taken out between two tracks the `Music` drawer, if present, takes over at the next one. The drive's audio must reach your speakers: on an A1200 or A4000 connect the CD-ROM drive's audio cable to the Amiga (or to an external mixer); the CD32 and CDTV mix it internally.

### Requirements

No CD filesystem such as CacheCDFS or AmiCDFS is needed: the game does not mount the disc, it talks to the drive directly (a CDFS is only needed to read data files from a CD in Workbench).

* **A3000 or A4000T SCSI CD-ROM**: works with Kickstart/Workbench 3.1's own SCSI driver. The A3000's is `scsi.device`; the A4000T's SCSI is `2ndscsi.device`, which the game checks (or set it with `CDDEVICE=2ndscsi.device`).
* **A1200 or A4000 IDE CD-ROM with Kickstart/Workbench 3.1**: Kickstart 3.1's `scsi.device` has no ATAPI support (no CD access at all, not only for music). Copy IDEfix97's `atapi.device` (Aminet `driver/media/IDEfix97.lha`) to `DEVS:`: that is enough, you do not need to run the resident `C:IDEfix` command (the shareware package's unregistered demo shows a nag requester if you do). The game probes `atapi.device` first. Alternatively use the newer `scsi.device` of AmigaOS 3.1.4, 3.2, 3.5 or 3.9 (the `AmigaOS ROM Update` loaded by SetPatch).
* **Other controllers** (accelerator SCSI kits, Zorro II/III SCSI cards, buffered IDE interfaces): set the driver's device name and unit with the icon's tool types or on the Shell's line: `CDDEVICE=2ndscsi.device CDUNIT=3`, or `civ2 CDDEVICE=scsi.device CDUNIT=1`. `CDDEVICE`'s unit defaults to 0 and units 0 to 7 are tried when `CDDEVICE` is not given.

### Tested on WinUAE 6.1.0

* A Blizzard 1230-IV A1200 (68030 at 50 MHz, Kickstart 3.1, AGA) with an IDE CD and IDEfix97's `atapi.device` in `DEVS:`: the Fantastic Worlds CD is recognised (`sound-cd-source 2`, `sound-cd-last 24`, `final 1`).
* An A4000/040 with Kickstart 3.1 IDE CD and `atapi.device`: Fantastic Worlds (24), Conflicts in Civilization (18) and the Mac Civilization II CD (10) are recognised; a foreign audio CD falls back to the `Music` drawer (source 1) or to no music (source 0).
* An A4000T SCSI CD with Kickstart 3.1 (40.70): the SCSI commands and CD recognition work.
* An A1200 IDE CD with Kickstart 3.2.1's `scsi.device`: the standalone SCSI command test passed.
* An A4000 with a 68060, CyberVision 64/3D and AmigaOS 3.9 (Kickstart 3.x rev 45.066) and an IDE CD: recognised with no IDEfix97 (`sound-cd-source 2`, `sound-cd-last 24`, `final 1`).

## What works

You can start new games, load saved games, play scenarios and maps, and use the Civilopedia. Sound effects play in the game. With the music installed, use Pick Music in the File menu and the Music check box in Game Options.

The game is in English, French or German: the Mac CD has the French and German texts too, and `prepare.py` copies all three. The icon's tool types `(LANGUAGE=FRENCH)` and `(LANGUAGE=GERMAN)` choose one: remove the brackets from the one you want (Icons > Information), or start it from a Shell with `civ2 LANGUAGE=FRENCH`. A few messages of the Amiga version itself, and the credits, stay in English.

The colours are the game's own, as Windows showed them. The icon's tool type `(MACGAMMA)`, off in brackets, shows them as a Mac of the time did, a little lighter: the classic Mac OS brightened every colour for its monitors (or `civ2 MACGAMMA` in a Shell).

## Speed against the Mac

On the 14 steps below, the port took **24% less time on AGA** and **54% less time on RTG** than the Mac game running under ShapeShifter. Some individual actions were slower, especially opening and closing the Civilopedia on RTG and closing the Tax Rate there. In the World War II tests the port was ahead on every step on RTG. On AGA the Mac was ahead on the two moves, the battle and the computer's turn, and the port on recentring the map, the cease-fire prompt, the notification to the map and diplomacy.

We used WinUAE 6.1.0 with cycle-exact emulation at the configured machine speed. The AGA machine was an A1200 with a Blizzard 1230-IV, 68030 at 50 MHz, 68882, 16 MB Fast RAM and PAL High Res Laced at 640×512. The RTG machine was an A4000 with a 68040 at 25 MHz, 64 MB Fast RAM and an 800×600 graphics card screen. Both used 256 colours. These are the middle of five runs each in emulation. Real hardware may give different times.

### Rome

Each number is the time in seconds from input until the game next waited for input. Lower is faster. The Mac driver dragged menus and the diagnostic port received menu selections directly. The total excludes startup, movies and pauses between actions.

| Action | AGA port | AGA ShapeShifter + MuEVD | RTG port | RTG ShapeShifter |
|---|---:|---:|---:|---:|
| Load Rome to notice | 0.94 | 1.01 | 0.52 | 0.77 |
| Notice to map | 3.04 | 4.01 | 2.23 | 6.17 |
| Open city | 1.50 | 1.94 | 1.11 | 2.06 |
| Close city | 0.46 | 0.59 | 0.25 | 0.27 |
| Open City Status | 0.90 | 1.07 | 0.49 | 1.06 |
| Close City Status | 0.40 | 0.54 | 0.22 | 0.23 |
| Zoom in | 0.72 | 1.49 | 0.71 | 2.50 |
| Zoom out | 0.66 | 1.49 | 0.63 | 2.69 |
| Open Tax Rate | 0.94 | 1.31 | 0.63 | 1.12 |
| Close Tax Rate | 0.46 | 0.50 | 0.30 | 0.29 |
| Open Wonders | 0.86 | 1.11 | 0.44 | 0.91 |
| Close Wonders | 0.42 | 0.52 | 0.25 | 0.25 |
| Open Civilopedia | 1.22 | 1.53 | 0.74 | 0.50 |
| Close Civilopedia | 0.44 | 0.55 | 0.25 | 0.18 |
| **Total before rounding** | **13.38** | **17.65** | **8.77** | **19.01** |

### World War II

These tests use separate saves. Map recentring measures ten clicks on the World map. The two moves start with the Russian Armor at Kharkov. For combat we placed an Axis defender on the road east of the city and made the attack the Armor's last move, with the Armor already a veteran, so that both games go on to the same next unit and neither stops at a promotion. The battle time starts at confirmation and ends when the next unit is ready for orders.

| Seconds | AGA port | AGA ShapeShifter + MuEVD | RTG port | RTG ShapeShifter |
|---|---:|---:|---:|---:|
| Recentre the map ten times | 10.40 | 11.84 | 12.46 | 24.74 |
| First move | 0.68 | 0.59 | 0.54 | 0.57 |
| Second move | 0.56 | 0.53 | 0.46 | 0.50 |
| Open the cease-fire prompt | 0.44 | 0.86 | 0.32 | 0.52 |
| Resolve battle and select next unit | 6.28 | 5.33 | 5.01 | 6.44 |
| Foreign Minister through end of talks | 6.64 | 8.96 | 5.48 | 6.24 |
| End turn through four responses | 29.04 | 28.32 | 23.71 | 28.68 |

Left alone, the Mac game under ShapeShifter in WinUAE never finished a move, a battle or the computer's turn: the game's own millisecond clock, which it computes with floating point, always answered zero there, so its animation waits never ended. For the moves, the battle and the turn we replaced that one clock routine in the running Mac's memory with one that divides the Mac's microsecond count by a thousand, which keeps every wait at its length. The Mac ran without its sound files and the port played its sounds. Each number is the middle of five runs on that machine; the Mac's battle varied with the rounds' random draws (5.32 to 6.14 s on AGA, 6.42 to 6.46 s on RTG).

### Quitting on RTG in WinUAE

If you use WinUAE 6.1.0 with cycle-exact emulation, set Workbench to an RTG screen mode, let Workbench finish loading before starting Civ2 and leave the `CLOSEWB` tool type disabled. In our tests this let the game return to Workbench almost immediately while keeping cycle-exact timing.

If Workbench uses a native Amiga screen mode or is closed, quitting an RTG game can take about 45 seconds after a long session. Allow it to finish. If you need that setup, try disabling CPU and memory cycle-exact emulation in a copy of your configuration. Keep the original settings for speed comparisons.

## Reporting a bug

Please open an issue at [github.com/ghera/civ2mac68k-amiga/issues](https://github.com/ghera/civ2mac68k-amiga/issues) with:

* **the machine**: the Amiga model, processor and its speed, fast and chip RAM, graphics card if any, Kickstart and Workbench versions; on an emulator, which one and its settings (its configuration file is best);
* **the version** (`Version civ2` in a Shell, or the archive's name) and the screen mode chosen;
* **what happened and what you expected**, with **screenshots**;
* **the steps that make it happen again**, from the start or from a saved game (attach the save if you can).

## Versions

The version is in the archive's name, and `Version civ2` in a Shell prints the program's. `CHANGELOG.md` says what each version changes.

## Status

This is a preview, not a release.

This repository holds the distribution only: when the project is complete, all of its source code will be released too.

## Licence

Our own code and documentation are under the [PolyForm Noncommercial License 1.0.0](LICENSE.md): free for any noncommercial use, no commercial use. It is a source-available licence, not an OSI "open source" one, since no such licence can forbid commercial use. The licence does not cover what is not ours: the game and its files, which every player brings from their own CD, and the third-party files credited below, which keep their own terms.

Required Notice: Copyright (c) 2026 ghera

## Credits

* Mikael Kalms' `c2p1x1_8_c5_bm`, the chunky-to-planar conversion used on AGA.
* ReqTools, by Nico François and Magnus Holmgren, for the file requester (`Libs/reqtools.library` in the archive, freely distributable).
* XHelvetica 13, the font of the menus and the title bar (`Fonts/XHelvetica` in the archive): Martin Huttenloher's font from MagicWB, in the version with the Euro sign from Aminet's `text/bfont/EuroXHelv.lha`.
* The Mac's Times, Helvetica and New York bitmaps in `civ2-fonts` are Apple's, from Mac System 7.

"Civilization" is a trademark of Take-Two Interactive. This project is not affiliated with or endorsed by Take-Two, Firaxis or MacSoft. It contains no part of the game.
