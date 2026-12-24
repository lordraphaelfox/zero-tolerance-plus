# Zero Tolerance Plus

**English** | [Português](README.pt-BR.md)

A mod for Zero Tolerance on the Mega Drive / Genesis, with split-screen co-op, widescreen, modern controls and enemies that keep the same pace at any CPU speed. Version 0.9 beta.

![Title screen with PLUS after TOLERANCE](imagens/abertura.png)

**[Download the mod (zero-tolerance-plus.bps)](../../raw/main/patches/zero-tolerance-plus.bps)**

**The mod was made for the Genesis Plus GX Wide core in RetroArch, with CPU Speed at 500%.** That's the setup to use. [How to play](#how-to-play) shows where to set it.

The file is 10 KB and holds only the changes. To play, you need your own Zero Tolerance ROM.

This is my second mod. The first one was [Urban Strike Plus](https://github.com/lordraphaelfox/urban-strike-plus).

- [What changes](#what-changes)
- [How to apply the mod](#how-to-apply-the-mod)
- [How to play](#how-to-play)
- [What's missing and what can go wrong](#whats-missing-and-what-can-go-wrong)
- [How the mod was made](#how-the-mod-was-made)
- [The tools](#the-tools)
- [Building the mod from source](#building-the-mod-from-source)
- [Versions](#versions)
- [Credits and license](#credits-and-license)

## What changes

- **Enemies at a fixed pace.** The original game runs faster when you raise the emulator's CPU speed, enemies included. At 500% the movement is smooth, but the enemies turn frantic. Now they never take more than 13.3 steps per second, whatever the CPU speed, and you keep the smooth movement.
- **Widescreen.** The 3D view goes from 256 to 400 pixels wide. You see more of the corridor on each side, and nothing is stretched.
- **2 players in split screen.** Each player gets half of the wide screen, with their own view, map, panel and character. Enemies chase whoever is closest.
- **Modern controls.** Left and right strafe, X and Z turn, Y crouches, MODE jumps. The original controls are still in the options.
- **Weapon switching both ways.** C switches one way, as in the original, and A switches the other way.
- **Steve Mode.** Damage without a vest counts double. Your health refills after 5 seconds without getting hit, the way it does in modern shooters. The handgun never runs out, and characters who start without one get one, but it hits much softer: a first-floor enemy takes 5 shots up close. You also move slower, to make it less of a run-and-gun: a third of the normal speed standing, a ninth crouched, and you turn at half speed. It comes on by default and you can turn it off in the options.
- **FLOOR CLEAR.** When the last enemy on a floor dies, FLOOR CLEAR / GO TO EXIT shows for 5 seconds. In co-op it shows on both halves.
- **PLUS on the title screen**, in the game's own lettering, and a credit at the bottom.

![The two halves of the screen in co-op](imagens/coop.png)

## How to apply the mod

You'll combine two files: your ROM and the `.bps` from this repository. This is the ROM you need:

| | |
|---|---|
| Name | Zero Tolerance (USA, Europe) (Rev A) |
| Size | 2 MB (2,097,152 bytes) |
| CRC32 | `23F603F5` |
| SHA-1 | `d6d9733a619ba6be0dd76591d8dec621e4fdc17e` |

Please don't ask for the ROM in the Issues. It isn't here and it won't be.

### In your browser

1. Download [zero-tolerance-plus.bps](../../raw/main/patches/zero-tolerance-plus.bps).
2. If your ROM is in a `.zip`, extract it first.
3. Open [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/).
4. Under **ROM file**, pick your ROM.
5. Under **Patch file**, pick the `.bps`.
6. Click **Apply patch** and keep the file it downloads. That's the modded game.

If you get a checksum error, your ROM is a different version. There are two releases of Zero Tolerance, and the mod only works on Rev A. Compare your CRC32 with the one in the table.

### On Windows, with Flips

1. Download [Flips](https://github.com/Sir-Walrus/Flips) and open it.
2. Click **Apply Patch**, pick the `.bps`, then the ROM.
3. Save it under a new name so you keep the original ROM.

## How to play

I play on [RetroArch](https://www.retroarch.com/) with the **Genesis Plus GX Wide** core. Other emulators and real hardware haven't been tested.

1. In RetroArch, go to **Online Updater > Core Downloader** and get Genesis Plus GX Wide.
2. Open the ROM with that core.
3. In the core options, set **CPU Speed** to **500%**.

The CPU speed matters here. At 100% the original draws its 3D at about 10 frames per second, and the wider view brings that down to 7. At 500% the game runs at around 23 frames per second, or 20 in co-op, and since the enemies have a fixed pace, they don't speed up with it.

On the regular Genesis Plus GX core the mod runs, but you only see the middle of the view, and the side boxes of the panel fall off the screen.

![One player in the 400-pixel view](imagens/tela-larga.png)

### The buttons

Modern controls need a 6-button controller. With 3 buttons, the game falls back to the classic controls.

| | Modern | Classic (original) |
|---|---|---|
| Up / down | walk / back up | walk / back up |
| Left / right | strafe | turn |
| X / Z | turn left / right | |
| A | switch weapon (the other way) | hold: strafe, jump, crouch |
| B | fire | fire |
| C | switch weapon | switch weapon |
| Y | crouch / stand up | |
| MODE | jump | |
| START | pause and map | pause and map |

Crouched, you move at a third of your walking speed. To switch between Modern and Classic, go to **Options > Controls**. The setting is for both controllers.

![The options menu, with Controls and Steve Mode](imagens/menu.png)

### Playing with 2 players

On the title screen, pick **2 PLAYERS**. Player 1 picks a character first, then player 2 picks with controller 2. The character your partner is using shows IN USE, and you can't pick them.

- Each character starts with their own weapons, as in the original.
- Shots don't hurt your partner, and you can walk through each other.
- An item goes to whoever touches it first.
- START on either controller pauses the game for both, and the map opens for whoever pressed it.
- At an elevator, stairway or exit, whoever gets there first waits with WAITING FOR PARTNER on their half. When the other arrives, both move on together.
- If you die, the game pauses and you pick your next character. You go back to the start of the floor and your partner stays where they are. Enemies you killed stay dead.
- Run out of characters and your half shows GAME OVER while your partner keeps playing. When both run out, the game goes back to the title screen.

## What's missing and what can go wrong

- There are no saves yet. Passwords still work as in the original. Saves with 3 slots are the next step.
- In co-op, the message for a picked-up item always shows on player 1's half, whoever took it.
- In co-op, doors may open faster than in the original.
- In co-op, an explosion or enemy shot only hits one of the players, the one that enemy is chasing.
- The inventory row shows 3 slots per half. The ones at the ends don't fit in 200 pixels.
- At 100% you'll get 7 frames per second, or about 6 in co-op. The console was already slow with this game, and the wider view only adds to the bill.

Found something else? Open an [Issue](../../issues) with your emulator, the floor, the number of players and what happened. If you want to change the code, send a pull request.

## How the mod was made

I'm not a programmer. Like Urban Strike Plus, this mod is an experiment in using AI. I don't want to make money from it. I want to trade knowledge and share the fun with people who played these games.

Claude wrote the code, through Claude Code. I decided what the game should be, played it and said what was wrong.

### The numbers

| | |
|---|---|
| Time | 2 days, December 11 and 12, 2026, plus fixes on December 24 |
| Conversations with Claude | 12, counting the one that published it |
| Mod code | 3,923 lines of assembly |
| Automated tests | 12 |

### 1. The workshop was already built

Urban Strike Plus took four days, and one of them went into tools before the mod had a single line. This time it was all there on day one, including a file listing every mistake the AI had made in the first mod. So the two days went to Zero Tolerance itself.

### 2. One conversation per step

Before any code, we set a plan with five steps: fixed pace, controls, widescreen, co-op and saves. One conversation coordinated the rest. It opened a new conversation for each step, checked the result with the automated tests and opened the next one.

Step 0 had one rule: if it turned out to be impossible or expensive, everything stopped and waited for me. In Zero Tolerance, everything walks one step per frame drawn. More CPU means more frames, so the whole game speeds up. The fix was cheap: the enemy list only moves once enough time has passed since its last step. One 6-byte detour in the game's code does it.

The first proposal was to lock the whole game at 20 frames per second. I played it at 500% and saw that the smoothness was perfect and only the enemies were too fast. I asked for enemies at the 200% pace and everything else free. Later I asked them to slow down another 22%.

### 3. What I found by playing

The automated tests pass a lot of things that a person notices in a minute.

- **Invisible enemies.** After the widescreen, they shot at me and took my health, but they didn't show up. A detour placed over a conditional jump had erased that jump. Now a test counts the sprites drawn.
- **Enemies twice as fast in co-op.** I felt it and I was right. The end of one routine ran straight into the next one, and the enemies took an extra step every frame.
- **Player 2 stuck with bare fists.** I sent the savestate from my emulator, and Claude loaded it in the tests. Player 2's ammo count was being drawn in player 1's slot. And the handgun has limited ammo in the original too: it was out.
- **Characters with no handgun.** Two of the characters start without one in the original. In Steve Mode, everyone gets one.
- **Partners who vanished on the next floor.** After the elevator, neither of us could see the other. The game only draws objects on the current floor, and each player's avatar kept the floor where it was born. Now it follows the player.
- **A shotgun that didn't kill.** The widescreen moved the center of the view, but only the handgun learned about it. The other weapons kept aiming at the old center and only hit enemies standing right next to me. Now a test fires every weapon at a first-floor enemy.
- **A flickering line** under the ammo numbers at 400%. The sprite list reached the video chip while the screen was being drawn. It now goes during the gap between frames.

### 4. What changed from the first mod

- **A plan in steps, with a stop rule.** If step 0 hadn't worked, I'd have lost an afternoon instead of a week.
- **The lessons file paid off.** Claude reads it before touching the game, and every new mistake goes into it for the next mod. The lessons are in [docs/lessons.en.md](docs/lessons.en.md).
- **Simulate before you build.** To find out what the wider view would cost, Claude made the game burn extra CPU in the same proportion before writing the real code. Half an hour of that showed what days of real code would have shown.
- **I still have to play it.** Every bug in the list above went through all the tests.

The method for changing a game without its source code, step by step, is in the [Urban Strike Plus README](https://github.com/lordraphaelfox/urban-strike-plus#how-the-mod-was-made). The instructions Claude reads in this project are in [CLAUDE.md](CLAUDE.md), in Portuguese.

## The tools

Made for this project, in the [ferramentas](ferramentas) folder.

| Tool | What it does |
|---|---|
| `mdtest.py` | Runs the game with no window, presses buttons, reads memory and saves the screen |
| `mdtrace.py` | Shows which code writes to an address and which parts run |
| `mdghidra.py` | Drives Ghidra from the command line |
| `mdpatch.py` | Assembles the new code, applies it to the ROM, makes the `.bps` and runs the tests |
| `mdis.py` | Shows the instructions in a stretch of the ROM |
| `mdpar.py` | Finds matching functions in two games |
| `mdtool.py` | Reads the ROM header, fixes the checksum, compares files and exports graphics |

Made by other people, and there'd be no mod without them.

- [Genesis Plus GX](https://github.com/libretro/Genesis-Plus-GX) and [Genesis Plus GX Wide](https://github.com/libretro/Genesis-Plus-GX-Wide): emulation
- [MAME](https://github.com/mamedev/mame): debugging
- [Ghidra](https://github.com/NationalSecurityAgency/ghidra) and [ghidra_sega_ldr](https://github.com/lab313ru/ghidra_sega_ldr): reverse engineering
- [AS](https://github.com/flamewing/asl-releases): assembler
- [Flips](https://github.com/Sir-Walrus/Flips) and [Rom Patcher JS](https://github.com/marcrobledo/RomPatcher.js): patches
- [Plutiedev](https://plutiedev.com/) and [Sega Retro](https://segaretro.org/): documentation

The full list is in [docs/ferramentas.md](docs/ferramentas.md), in Portuguese. What we found inside the game is in [NOTES.en.md](projetos/zero-tolerance/NOTES.en.md).

## Building the mod from source

You only need this to change the code. It takes Windows and Python 3.10 or newer. The code comments are in Portuguese.

1. Get the tools.

   ```powershell
   powershell -ExecutionPolicy Bypass -File ferramentas\setup.ps1 asl flips mame libretro
   pip install pillow numpy
   ```

2. Put your ROM at `roms\Zero Tolerance (USA, Europe) (Rev A).bin`.
3. Generate the data that comes from the ROM. It isn't in the repository because it contains parts of the game.

   ```powershell
   python projetos\zero-tolerance\patch\gerar_plus.py
   python projetos\zero-tolerance\patch\gerar_credito.py
   ```

4. Build and test.

   ```powershell
   python ferramentas\mdpatch.py projetos\zero-tolerance --testar
   ```

The game comes out at `projetos\zero-tolerance\build\mod.bin`.

## Versions

- **0.9**, December 24, 2026. The arrow in the OPTIONS menu sat one line below the item it marked. In co-op, your partner's character said DECEASED on the selection screen. Now it says IN USE.
- **0.8**, December 12. The shotgun and the other hitscan weapons hit at any range in the wide view. In Steve Mode a first-floor enemy takes 5 handgun shots.
- **0.6**, December 12. You move slower in Steve Mode, FLOOR CLEAR shows up when a floor is empty, and co-op partners see each other on every floor.
- **0.5**, December 12. First public version.

## Credits and license

Mod by SteveMauCarater, 2026, with code written by Claude, from Anthropic.

- The mod, the text and the images that are mine are under [CC BY-NC-SA 4.0](LICENSE). You can modify and republish them, with credit and without selling.
- The tools in the `ferramentas` folder are under [MIT](ferramentas/LICENSE).

Zero Tolerance was made by Technopop and published by Accolade in 1994. This project has no connection to them or to Sega.
