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
| Graphics | AGA (640x480 or 640x512 in 256 colours) | a graphics card with a 640x480 or 800x600 screen mode in 256 colours |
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

**Upgrading to 0.4?** Use a fresh folder on the PC and run the new `prepare.py` on your Mac CD image. On the Amiga, keep your saved games and `Preferences`. Set aside the old `Movies` drawer before copying the new one. Earlier converted files also end in `.MOV` and cannot play in 0.4.

1. **Prepare the game's files on the PC.** In this folder, run `python prepare.py "path/to/your CD image.bin"`. It reads the CD's Mac volume and writes a folder `Civ2` here, about 475 MB: the CD's files in `Civ2/CD`, the game's code made ready for the Amiga (the `civ2-68k` files), the CD's videos in `Civ2/Movies` (379 MB, below), and the CD's music in `Civ2/Music` (44 MB, only from a `.bin` image with its `.cue`: an `.iso` has no music on it, and the game then plays without). If the script says the application is not the one it knows, the CD is a different edition and the port will probably not run it.
2. **Unpack `Civ2-Amiga-<version>.lha` on the Amiga**, wherever you like on the hard disk. It makes a drawer `Civ2` with the program `civ2` in it, and the Mac's Times, Helvetica and New York that the game lays out its windows with (`civ2-fonts`), and XHelvetica 13 for the menus and the title bar (`Fonts`, with the Workbench's Times 15 where it is missing), used when your own `FONTS:` has none.
3. **Copy the contents of the PC's `Civ2` folder into that drawer**. Put the `civ2-68k` files and the `CD` drawer beside `civ2`. Put `Movies` and `Music` there too if you want them. Avoid creating a second `Civ2` drawer inside the first.
4. **Start it**: double-click the `civ2` icon in the drawer, or from a Shell `CD` into the drawer and type `civ2`. A requester asks for the screen mode the first time.

Saved games go through a file requester and may be kept anywhere. The game's preferences and the files it writes by itself stay in the drawer (`Preferences`, `written`).

## The videos (optional)

Look for **59 original Mac MOV files** in the preparation report. The game plays these QuickTime movies directly on AGA and graphics cards. The 379 MB drawer contains 28 Wonders, three High Council reels, three Anarchy reels, 21 heralds, the opening, the spaceship launch and both endings. The Mac CD supplies everything in one step. No separate video converter is needed.

We recommend 16 MB of fast RAM for video. The game skips movies in its 8 MB low-memory mode. You can leave out the entire `Movies` drawer to save disk space. Movie sound is part of each MOV and works without the optional `Music` drawer.

## What works

You can start new games, load saved games, play scenarios and maps, and use the Civilopedia. Sound effects play in the game. With the music installed, use Pick Music in the File menu and the Music check box in Game Options.

The game is in English, French or German: the Mac CD has the French and German texts too, and `prepare.py` copies all three. The icon's tool types `(LANGUAGE=FRENCH)` and `(LANGUAGE=GERMAN)` choose one: remove the brackets from the one you want (Icons > Information), or start it from a Shell with `civ2 LANGUAGE=FRENCH`. A few messages of the Amiga version itself, and the credits, stay in English.

The colours are the game's own, as Windows showed them. The icon's tool type `(MACGAMMA)`, off in brackets, shows them as a Mac of the time did, a little lighter: the classic Mac OS brightened every colour for its monitors (or `civ2 MACGAMMA` in a Shell).

## Speed against the Mac

The same game on the same Amiga, two ways: the Mac version itself under ShapeShifter (the Mac emulator for the Amiga), and this port. Both play the same saved game (Rome) through the same steps, at the same resolution, and each step is timed from the input to the game waiting for the next one, in seconds. Measured on emulated machines in WinUAE at their real speed, cycle-exact, on 2026-12-11.

**A1200 with a Blizzard 1230-IV** (68030 with a 68882, 16 MB, AGA, PAL High Res Laced 640x512; the Mac with MuEVD):

| Step | Mac | This port | Port/Mac |
| --- | --- | --- | --- |
| Loading the save | 1.70 | 1.42 | 0.83 |
| The notice to the map | 6.66 | 4.74 | 0.71 |
| City window, open / close | 3.15 / 0.85 | 2.52 / 0.82 | 0.80 / 0.96 |
| City Status, open / close | 1.63 / 0.71 | 1.44 / 0.58 | 0.89 / 0.82 |
| Zoom in / out | 2.33 / 2.46 | 1.24 / 1.12 | 0.53 / 0.46 |
| Tax Rate, open / close | 1.77 / 0.76 | 1.56 / 0.64 | 0.88 / 0.85 |
| Wonders, open / close | 1.53 / 0.84 | 1.32 / 0.62 | 0.86 / 0.74 |
| Civilopedia, open / close | 2.40 / 0.76 | 1.96 / 0.62 | 0.82 / 0.81 |
| **The whole walk** | **27.55** | **20.60** | **0.75** |

**A4000 with a 68040 and a graphics card** (Zorro III, 800x600 in 256 colours):

| Step | Mac | This port | Port/Mac |
| --- | --- | --- | --- |
| Loading the save | 0.79 | 0.59 | 0.75 |
| The notice to the map | 6.20 | 2.46 | 0.40 |
| City window, open / close | 2.14 / 0.27 | 1.12 / 0.27 | 0.52 / 1.00 |
| City Status, open / close | 1.02 / 0.21 | 0.66 / 0.22 | 0.65 / 1.07 |
| Zoom in / out | 2.50 / 2.67 | 0.71 / 0.64 | 0.28 / 0.24 |
| Tax Rate, open / close | 1.12 / 0.25 | 0.62 / 0.30 | 0.55 / 1.20 |
| Wonders, open / close | 0.91 / 0.25 | 0.44 / 0.24 | 0.48 / 0.96 |
| Civilopedia, open / close | 0.50 / 0.29 | 0.78 / 0.25 | 1.57 / 0.86 |
| **The whole walk** | **19.10** | **9.30** | **0.49** |

On AGA the port does every step quicker than the Mac on the same machine, a quarter quicker over the walk. On the graphics card it takes half the Mac's time, quicker at opening, loading and zooming, about even at closing, and slower only at opening the Civilopedia.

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
