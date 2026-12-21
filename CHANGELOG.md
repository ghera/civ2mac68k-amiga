# Changelog

Every version handed to players, newest first, and what it changes for them.

## 1.0.547 (2026-12-21)

* Graphics cards without a hardware mouse pointer (such as the Minimig's): the game is as fast again as on other cards. It now draws its own pointer on these cards, the game's own arrow and cursors, while menus and requesters keep the system's pointer.
* The game's rules are unchanged from 1.0.541. You can keep your saved games and preferences.

## 1.0.541 (2026-12-21)

* The icon's shadow is now one pixel down and right; 1.0.536 had a doubled shadow by mistake.
* The game's rules are unchanged from 1.0.536. You can keep your saved games and preferences.

## 1.0.536 (2026-12-21)

* Cancel in the first start's screen mode requester now quits instead of starting the game in the selected mode. The next start asks again.
* Graphics cards without a hardware mouse pointer (seen on a Minimig with a card): moving the pointer no longer brings back a small square of the previous screen. On these cards the game now draws through the system, which is a little slower; cards with a hardware pointer are unchanged.
* A new icon: CIVILIZATION in white and II in blue, with a black shadow.
* The game's rules are unchanged from 1.0.528. You can keep your saved games and preferences.

## 1.0.528 (2026-12-20)

* Graphics cards: the game accepts screen modes up to 1280x720 (720p) in 256 colours. On screens wider than 1200 pixels it now keeps the normal window titles, dialogs and side panel, so the map fills the screen without oversized interface text.
* The game's rules are unchanged from 1.0.524. You can keep your saved games and preferences.

## 1.0.524 (2026-12-20)

* Music from the Conflicts in Civilization and Fantastic Worlds CDs: `prepare.py` accepts an add-on CD image beside the Mac CD image, writes its 17 or 23 tracks to `Music`, and adds its own titles to File > Pick Music. Pick Music shows the nine, 17 or 23 titles to match the `Music` folder, in two columns for Fantastic Worlds.
* The game can also play the music straight from a Civilization II, Conflicts in Civilization or Fantastic Worlds CD in a drive, which is recognised by its contents; the drive's audio output is used, and a `Music` drawer still takes over if the CD is taken out. On Kickstart 3.1 a SCSI CD works as it is; an A1200/A4000 IDE CD needs IDEfix97 (its `atapi.device` in `DEVS:` is enough; the unregistered demo shows a nag requester) or a newer `scsi.device` (see the README). No CD filesystem is needed. Give a Conflicts or Fantastic Worlds image to `prepare.py` as its second argument first, so that CD's Pick Music titles are in the game; otherwise that disc is skipped, and the tracks and titles always match.
* A missing or unreadable track in `Music` no longer stops the music: the game goes on with another track when it can, and waits quietly when none of the tracks it shuffles is present.
* The publisher's start-up splash is skipped at the start.
* The game's rules are unchanged from 0.9.512. You can keep your saved games and preferences.

## 0.9.512 (2026-12-19)

* The Civilopedia menu no longer lists Terrain Types, Game Concepts and Search Civilopedia, which did nothing: on the Mac they start a separate program that needs a PowerPC.
* A click outside a window that waits for an answer now beeps, with the beep your Workbench is set to (a flash of the screen or a sound), as the Mac did.
* The game shows its own pointers: the spinning globe while the computer plays its turn, and the others the original sets, in place of the Workbench's arrow.
* The README's comparison with ShapeShifter is now the middle of five runs on each machine, and includes the Mac's times for unit moves, a battle and the computer's turn in World War II, which the Mac game could not finish before. The battle is timed on equal terms on both sides.
* The game's rules are unchanged from 0.6.472. You can keep your saved games and preferences; replace the program with this version's.

## 0.6.472 (2026-12-15)

* The README now compares the game with ShapeShifter at 50 MHz on the AGA 68030 and 25 MHz on the RTG 68040. The timings cover the Rome interface and World War II gameplay.
* Gameplay is unchanged from 0.6.469. You can keep your installation, saved games and preferences.

## 0.6.469 (2026-12-15)

* If the game takes a long time to quit, starting it with DIAG now gives a more precise record of where it paused on the way back to Workbench.
* The README includes updated AGA and RTG speed comparisons with ShapeShifter and a workaround for slow exits in WinUAE 6.1.0.
* You can keep your saved games, preferences and Mac CD files from 0.4 or 0.5.

## 0.5.461 (2026-12-15)

* At normal zoom, the game draws terrain and units a little faster when you move around the map on AGA and RTG.
* The map, World and Status windows now fill the selected screen from the start, even with 8 MB of Fast RAM. Low-memory mode still limits large pictures and City View.
* On machines with 8 MB of Fast RAM the game now reserves its stack in Fast RAM before allocating the heap. This speeds up turns on both AGA and RTG.

## 0.4.453 (2026-12-15)

- The game now plays all 59 original QuickTime movies directly from the Mac CD files on AGA and graphics cards. The opening, heralds, Wonders, High Council and endings have improved playback and timing.
- When upgrading, prepare the files again from the Mac CD and replace the old Movies drawer. Earlier converted files have the same names and are incompatible. The game skips videos in its 8 MB low-memory mode.

## 0.3.380 (2026-12-11)

- Added video playback on AGA and graphics cards using movies converted on the PC. Version 0.4 replaces this installation procedure.
- Colours: the icon's new tool type `(MACGAMMA)`, off in brackets, shows the colours as a Mac of the time did, a little lighter (or `civ2 MACGAMMA` in a Shell). Without it they stay as Windows showed them, as before.

## 0.3.335 (2026-12-07)

- Fixes: the city window's View button no longer puts you back on the Workbench: the view of the city opens, and Return closes it.
- Memory: with 16 MB of fast RAM or more the game keeps more of the pictures it has drawn, so windows open quicker. With 8 MB it runs in its own low-memory mode, as the Mac version does when its memory is short: the large pictures are left out and View does nothing, but the game no longer quits there. The README says what each amount of memory gives.

## 0.3.332 (2026-12-07)

- Fixes: the throne room no longer stops the game with "The port stopped at trap": the text of each addition is shown, and the room can be improved.
- Fixes: many other places that could stop the game the same way, most of them rare, now go on as on the Mac. The game's own messages (a notice, an error) appear in a requester with their buttons. The movies, which the port does not play yet, are skipped.
- Saving: a game saved over a larger file of the same name no longer keeps a leftover piece of the old one at its end. The Hall of Fame is written the same way and is fixed too.
- Holding down the arrow keys, or the keypad's 4 and 6, scrolls the pictures the game scrolls that way.
- The Mac's dashes and curly quotes show as plain ones in the menus and requesters, instead of a question mark.

## 0.2.323 (2026-12-07)

- The screen, on a graphics card: the mouse pointer keeps its own colours. Before, it took the game's and turned dark grey, or pink on the start screen.
- The menus and the title bar are now in XHelvetica 13, a cleaner face at this size, in place of Times 15. The font is in the archive; Times 15 is still used where it is missing.
- Fixes, on a graphics card: the title bar and its gadget no longer show in odd colours while the game starts, and the screen stays black until the first picture is ready.
- Pictures and windows are copied to the screen a little quicker.

## 0.2.302 (2026-12-07)

- Fixes: at its start the game no longer writes into a part of the Amiga's memory that is not its own, which is safer on accelerators and FPGA machines (a PiStorm, a MiniMig).

## 0.2.297 (2026-12-07)

- Fixes: when the drawer `CD` is not beside the program, the game now says so in a requester and does not start. Before, its screen opened and stayed empty, while the system asked for a volume named CIV2CD.

## 0.2.293 (2026-12-06)

- The game in French or German: the icon's tool types `(LANGUAGE=FRENCH)` and `(LANGUAGE=GERMAN)`, off in brackets, choose the language (or `civ2 LANGUAGE=FRENCH` in a Shell). The texts are the Mac CD's own, which your prepared `CD` drawer already has. Without the option the game is in English, as before.
- The menus and the title bar are now in the Workbench's Times 15, which goes with the game's own text, in place of Helvetica 15.
- Fixes: accented letters now show in the menus, and an accented letter typed on the keyboard (a city's name) reaches the game as the right letter.
- Fixes: on a PiStorm the game no longer stops after its screen opens, with the title in the bar and nothing else. While it looked for a CD drive it read a part of the Amiga's memory that is empty on an A1200 and not on a PiStorm, and it went on looking for ever.

## 0.2.289 (2026-12-06)

- For reports: with DIAG, `Civ2-diag.txt` now records each step of the game's start as it happens, and then a line every 3 seconds while it runs. If the game freezes, the file shows where it stopped and whether the whole machine froze or only the game.
- Fixes: starting the game a second time while it is already running, or after a start that froze, now says so in a requester. Before, the second start froze as well.

## 0.2.281 (2026-12-06)

- Fixes: the coloured stripes that could appear on the AGA screen, at random and more often on a busy machine, are gone: the game sometimes wrote its keyboard and mouse events over a line of the screen.
- Fixes: when the machine has too little free memory for the game, it now says so in a requester, with how much more it needs, instead of crashing.
- The installation: the game no longer leaves its `CIV2DATA:` and `CIV2CD:` assigns (and the `FONTS:` it makes where there is none) behind when you quit, and it no longer looks for its files on your `DH1:` and `DH2:` when they are not beside it.

## 0.2.276 (2026-12-06)

- Sound: the music no longer breaks up while you browse the menus on an AGA screen.
- Keys: keys pressed while the game is busy redrawing no longer answer the notices that appear next before you can read them. A key pressed once a notice is shown is taken at once.
- Options: the icon now has two tool types, both off in brackets: `(DIAG)`, for reports, and `(CLOSEWB)`, which closes the Workbench while you play to give its chip RAM to the game, and opens it again when you quit (it works when the game is started from its icon, with no Shell window open on the Workbench). Remove the brackets in Icons > Information to turn one on.
- For reports: with DIAG, `Civ2-diag.txt` also records the speed of your CPU and of your chip and fast memory.
- Fixes: the game's request to refresh the CPU's caches after it copies code is now carried out, which accelerators that emulate the CPU (such as a PiStorm) may need.

## 0.2.267 (2026-12-05)

- The installation: the game's drawer has the Workbench's standard drawer icon.

## 0.2.264 (2026-12-05)

- Sound: the CD's music. The preparation script now also converts the CD's nine music tracks into the `Music` drawer (44 MB), and the game plays them as the original did from the CD, with no hiss on the quiet passages. Run `prepare.py` again to get them.
- Sound: the drums of the opening menus loop without a gap.
- The screen: an Amiga screen mode taller than 480 lines is now used whole (PAL interlaced 640x512 shows 32 more lines of the game instead of a black band).
- For reports: the game writes `Civ2-diag.txt` beside itself at every start, describing your machine; the tool type or Shell word `DIAG` makes it record more. Send it with a crash report.
- Fixes: bits of old text that could stay on the AGA screen after a window closed are gone.

## 0.1

- First public release.
