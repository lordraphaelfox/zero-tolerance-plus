# Zero Tolerance (Zero Tolerance Plus)

English translation of [NOTAS.md](NOTAS.md). Code identifiers and comments in the source stay in Portuguese.

## Base ROM

- No-Intro file: Zero Tolerance (USA, Europe) (Rev A) (kept locally as .md; the .ips next to it is NOT applied)
- CRC32: 23F603F5   SHA-1: d6d9733a619ba6be0dd76591d8dec621e4fdc17e
- Size: 2 MiB ($000000-$1FFFFF), no declared SRAM   Region: JUE
- Entry $000200, VBlank $000AA2, HBlank $000BAC, SSP $00FFF000
- Public disassembly: (link or "none")

## Goal of the mod

Fixed pace with overclock, modern controls, 400 px widescreen, split-screen co-op,
Steve Mode, weapon switching in both directions, PLUS and a credit on the intro. No save yet.

## RAM (68000, $FF0000-$FFFFFF)

The game addresses almost all RAM through **A6 = $FF8000** (`(-$7FFE,A6)` = `$FF0002`). Ghidra does not
resolve these accesses: to find who uses an address, search for the displacement in the linear
disassembly (`unidasm -arch m68000` of the whole ROM, grep for `-$56ea,A6`) or use `mdtrace --watch`.

| Address | Size | What it is | How I found it |
|---|---|---|---|
| $FF0000 | w | VBlank counter (+1 per VBlank, $AA2). The loop waits compare against it ($14B6, $151C, $15E8, $1A34) | VBlank disassembly; loop trace |
| $FF0002 | w | Framebuffer DMA request: the loop writes 2 when it closes a frame ($146A, also $141C and $57200/$57466 outside the game); each VBlank sends one half and decrements by 1. That is why the minimum frame is 2 VBlanks (30 fps ceiling) | `mdtrace --watch FF0002:2:w` |
| $FF0EB6 | w | Logic frame counter (+1 per loop iteration, at $23C2). In-game it rises in step with drawn frames | `mdtest`: RAM 60 frames apart; watch: written at $23C2 every 5 VBlanks at 100% |
| $FFBE5C | w | Animation script word, +2 per logic frame on the 1st floor (written at $23F8). Works as a "3D running" marker | same sweep |
| $FF2916 | w | VBlanks since it was zeroed ($143E, $167C, $19D0); $168C compares it with 180 (3 real seconds) when `$FF2912` is nonzero; $1C244 adds 30. Real time, unaffected by the fps lock | VBlank disassembly + grep `-$56ea,A6` |
| $FF08CC | w | Per-VBlank countdown of a command queue at `$FF088C` (duration/command pairs, run by $D796 via $1E2BC/$1E2E2). Real time | grep `-$7734,A6` |
| $FF2718 | w | Per-VBlank countdown (written with 15 or 20 in dozens of places, $A78E, $12158...). No reader found outside the VBlank | grep `-$58e8,A6` |
| $FF1072 | w | Scroll/effect value decremented in the VBlank (3 per VBlank or $110) and written to VSRAM. Real time | VBlank disassembly |
| $FF0DE5 | b | Player health (100 = full) | `mdtest`: byte that only goes down while being hit |
| $FF0DEC / $FF0DEE | w / w | **Player master position** X / Y in 1/256 of a cell (Y decreases when walking up). `$FF0DE8`/`$FF0DEA` = another point (ahead). Writing here teleports (tested in MAME) | search for the value cell*256+fraction in RAM |
| $FF0E06 / $FF0E0A | w / w | Player: X cell / X fraction (0-255), derived from the master position every frame (writing here does nothing) | `mdtest` walking and standing |
| $FF0E08 / $FF0E0C | w / w | Player: Y cell / Y fraction (walking up: cell goes down, fraction goes up; `$FF0E10` = 255 - fraction) | same |
| $FF0E14, $FF0E18 | w | $8000 + cell*32 + ... (player's index in the map, changes by 32 per Y cell) | same |
| $FF24E8 / $FF24EA | w / l | Object list (enemies, their shots, effects): count and pointer to the first. Object: +$00 next, +$12 handler, +$1F wait in steps before calling the handler, +$20/+$22 X/Y (same scale as the player), +$32. The player's shots are **not** in the list | MAME trace with the RAM copied from mdtest (see log) |
| $FF119C | | The player's own object (receives the position every frame at $131F4) | disassembly of $131E8 |
| $FF0014 | w | Options that survive the $BD2 zeroer: bit 0 music, 1 and 3 read by sound ($C61A4/$C61C6/$C6284), 2 effects; cold boot writes $000F to $6CC (only when `$FF0004` = 0). **Mod: bit 8 = modern controls, bit 9 = Steve Mode** (the mod's boot writes $030F; the sound test swaps it for $000F and puts it back) | disassembly of the options menu and the readers |
| $FF0016 | w | Players: 0 = one, 1 = "Two (via Cable)" (only the options menu writes it) | options menu |
| $FF802E | b | Controller (already inverted, 1 = pressed): bits 0-7 = up, down, left, right, B, C, A, START | disassembly of $804 (reads $A10003 in the TH phases of the 6-button pad) |
| $FF802F | b | 6-button controller: bits 0-3 = Z, Y, X, MODE; bit 4 = 1 if the pad is 6-button (0 on 3-button). The original game does not use it | same; the only "reader" at $1DE18 is data, not code |
| $FF8032 / $FF8033 | b / b | $FF802E / $FF802F of the previous frame (copied at $81C) | same |
| $FF06DC | w | (-$7924, A6; earlier noted wrongly as $FF86DC) Intro demo: 0 = normal game; nonzero = recording/playing (the $D36 swaps the controller for the recorded one) | disassembly of $D36 |
| $FF0E04 | w | Player angle, 0-$1FF; `$FF0E00/$FF0E02` = sine/cosine from table $8124 | $DC7A |
| $FF0E1A | w | Player height: > 0 in the air (jump), < 0 crouched (then $DC16 divides the walk and strafe targets by 2: crouched walks at 1/2); `$FF0E20` = jump speed (9 on jumping, -2 per frame) | $DB58, $DBF4 |
| $FF0E1C / $FF0E24 | w / w | Height target (-$10 = crouched, -$1C forced by $FF0DE2) / frames until standing (30, -1 per frame; at 0 clears the target) | $DB80, $DBE2 |
| $FF0E7E / $FF0E80 | w / w | Current / target turn (left -$10, right +$10; approaches 1/8 per frame, 1/2 on release) | $DB96, $DC3C |
| $FF0E82 / $FF0E84 | w / w | Current / target walk (+$28 up, -$14 down; character `$FF1030` = 3: +$2D/-$23; 1/16 per frame) | $DBB2, $DCA0 |
| $FF0E86 / $FF0E88 | w / w | Current / target strafe (±$28, only with A held in the original). The engine adds walk and strafe ($DD7E): diagonal comes out 1.4x | $DB14, $DCD8 |
| $FF1030 | w | Character (3 = the fastest forward/backward) | $DBB8 |
| $FF2704 | w | Options menu: cursor item (0 Password, 1 Players, 2 Music, 3 Voice, 4 Sound Test, 5 Exit; in the mod 1 = Controls and, with Steve Mode, 2 Steve Mode ... 6 Exit). Outside the menu the sound uses the same address ($E082) | $10B120 |
| $FF0873 | b | Title cursor: 1 = START, 2 = OPTIONS | RAM diff on the title |
| $FFFF00 / $FFFF02 | w / w | Mod: `INI_DEVIDO` (next step in the list, in 1/4 VBlank) / `INI_PASSOS` (counter for tests). In the $FFFE00-$FFFF0F range only the boot writes (zeroers at $25C and $BEA, frames 1 and 12); nothing reads or writes from the title to the 1st floor | `mdtrace --watch FFFF00:16:rw --watch FFFE00:256:w`, 3800 frames |
| $FF3926-$FF6125 | 10 KB | **3D framebuffer**: 320 tiles (32 tile columns × 10), 256×80 px. DMA in two halves of $A00 words: $FF3926 → VRAM $0020 and $FF4D26 → VRAM $1420 (VBlank $AEE/$B74) | VBlank disassembly |
| $FF8E74 | w | Current ray of the ray loop ($BB00/$BB28), 0..$80 | disassembly of $BAD0 |
| $FF8E68 | w | Start column of the wall segment being drawn (limit $80; from $40 it waits for `$FF0002` = 0, the 2nd half of the DMA) | $CCC8, $D5E0 |
| $FF6126 | 256 | z-buffer: one word per column (128), wall height; 0 = column not drawn ($7F92 fills those). $FF6196/$FF61A6 = center columns (crosshair, effects) | decomp of $7F92 and $B9D2 (clears it); `lea (-$1EDA,A6)` with A6 = $FF8000 |
| $FFF000-$FFFFFF | 4 KiB | Above the stack (SSP $FFF000): stayed zero from boot to the game in 7200 frames. **Candidate** for mod RAM; the procedure in `docs/licoes.md` is still missing (zeroers, `faixa`, sentinels) | `mdtest`: 120 RAM copies |

## ROM: routines and data

| Address | What it is | Note |
|---|---|---|
| $000AA2 | VBlank: +1 at $FF0000 and $FF2916, -1 at $FF08CC and $FF2718, DMA of half the framebuffer if $FF0002 is nonzero (screen off during the DMA), talks to the Z80 ($C5BB6/$C5BF4) | |
| $00102C | `LacoPrincipal` (Ghidra): initializes the floor and runs the game loop | |
| $001618-$0016xx | Start of the iteration: $79A (sends list to the VDP), `LeControles` $D36, `PassoQuadroLogico` $23C2, pause (START), $DAB8, logic, drawing... | mdtrace trace |
| $00146A | `move.w #2,(-$7FFE,A6)`: closes the frame and requests the DMA. **Fps-lock point** (6 bytes, fits a `jsr`) | |
| $0015E8 | Waits 1 VBlank after the request (DMA half 1). $14B6 and $151C are identical waits on an alternate path (horizontal scroll) | |
| $001A34 | Generic `EsperaVBlank` | |
| $0023C2 | `PassoQuadroLogico`: +1 at $FF0EB6 and runs the animation scripts (table at A6+$3CD6, destination A6-$1C3A) | once per logic frame |
| $0131E8 | **Object step**: updates the player's object and walks the `$FF24EA` list calling each one's handler (`jsr (A1)` at $13286). Once per logic frame, called from $16B0. Hook point for "enemies at fixed pace" (INI_PASSO = 18, 13.3 steps/s since 2026-12-12; was 14 = 17.1): $13224 (6 bytes, `move.w (-$5B18,A6),D7` + `bne`) | jump mask in mdtest + trace |
| $0182FC | First-floor enemy handler (moves at $14624/$14628: `add.w D0,($20,A0)`) | |
| $015AC4 | Handler of a short object that spawns near the enemy (its shot or effect) | |
| $000804 | Reads the controller (3 and 6 buttons) into $FF802E/$FF802F, keeping the previous one in $FF8032 | called by $D36 and the menus |
| $000BD2 | RAM zeroer: $FF0018 up to the stack and $FFF000-$FFFFFF. Runs at boot and on every `jmp $976` (restart after game over: $E14, $E70, $1AC0, exception vector $A98). Only $FF0000-$FF0017 survives | that is why the mod's option lives at $FF0014 |
| $00DAB8 | **Player control.** C pressed: switches weapon ($1125E). Without A: left/right = turn target, up/down = walk target. With A held: left/right = strafe; A+up (one of the two pressed now, without left/right) = jump; A+down = crouch (stands up 30 frames after release). Then ($DBE2) smooths the targets and moves. B fires at $11C32 (pressed) and $124BA/$128B4 (held); START pauses at $1648 | disassembly |
| $00DAFA | Hook of step 1 (`btst #6` A + `beq $DB8E`, 10 bytes): classic redoes it and continues; modern writes the targets and jumps to $DBE2 | |
| $012BDA | Throw: up +2, down -2, right -1 on distance/direction (reads the raw directional) | |
| $10B11A | Options menu (loop at $10B120; texts at $10B710; drawing $10B3D2/$10B4EE; action per item $10B5B2; cursor $10B4C8). Text through $C6AA4 (D0 = position in the plane, A0 = ASCII string) | strings found in the ROM |
| $00B9D2 | **3D drawing (raycaster)**: prepares, ray loop at $BAD0-$BB4C (65 rays, one every 2 columns; or 129 at $BB28), calls $BC90 per ray; then $7F92 (empty columns), $9D72 and `jmp $1329A` (objects). Profile: rays = 98% of the drawing | profiler with HV counter (step 2) |
| $009124 | Table of 129 angles (words, -64..64 of 512 = 90° field of view), spaced by tangent; added to the player's angle | |
| $00BC90 | One ray: walks through the map cells (32×32) and draws the wall segments ($9226, $CCxx/$D5xx) | |
| $007F92 | Fills the columns that no segment drew (z-buffer $FF6126 = 0) | |
| $00B9A6 | 3D drawing (skipped, the game rises to 90 logic frames and the enemies almost stop: they only act when seen?) | jump mask |
| $000D36 | `LeControles` (port $A10003, 3 and 6 buttons) | once per logic frame |
| $0C5BB6 | Locks/releases the Z80 to swap a sound command ($A01B20) | music runs on the Z80 |

## Text

- Character table: `texto.tbl`
- Where the texts / pointers are:

## Graphics

- Format (raw 4bpp / Nemesis / Kosinski / custom):
- Palettes:

## Free space in the ROM

## Game pace (step 0, 2026-12-11)

- One logic frame per drawn frame: the loop does logic + drawing into the framebuffer, requests
  the DMA ($146A) and waits. The DMA takes 2 VBlanks, so the game never goes past 30 fps; below
  that it takes as long as the CPU allows (5-8 VBlanks at 100%).
- **Everything moves per logic frame, with no time delta:** walking up, the sequence of
  positions per logic frame is the same at 100% and at 400% (accelerates 3, 6, 9... up to ~38 per
  frame). Real speed = step × fps. No read of "VBlanks since the last frame" was found in the
  loop.
- What is real time (VBlank) and does not change with the lock: $FF2916 (3 s), queue $FF08CC,
  $FF2718, $FF1072, the music (Z80).
- **Measurement trap:** Genesis Plus GX only applies the overclock some 80-150 frames after
  boot or `load_state` (at 400% the first 80 frames came out the same as at 100%). Measure only
  after warming up. `testes/medir_fps.py` already does this.
- Selection screen after dying: no 3D, ~250-460 frames with no DMA request (discounted).

## Screen (step 2, 2026-12-11)

- VDP in game: reg 1 = $64/$74 (DMA on only in the framebuffer VBlank), reg 12 = $81 (H40), plane A $E000, plane B $C000, window $E000, SAT $B800, HScroll $BC00, planes 64×32. Read from the savestate (regs right after the VSRAM).
- The 3D view is 256×80 in the middle of the panel; the panel is a fixed HUD. The main loop also writes VSRAM and one tile column of the background plane at every turn ($1470-$15E6: the background scrolls with the angle).
- VRAM unused in game (zero in 12 samples): $9C00-$9FFF, $AC60-$AE5F, $B380-$B7FF, $B880-$BBFF, $BC20-$BFFF, $CDE0-$DFFF, $F000-$FDFF.
- On the Wide core with no change at all: left side black, right side shows the star background.
- Drawing cost and the widescreen verdict: the internal roadmap (not published), "Step 2". Profiler and simulations were left out of the project (disposable): hook at $16CE reading the HV counter ($C00008) + VBlank counter before/after `jsr $B9A6`, and marks at $BB4E and at the `jmp $1329A`.

### Wide view: what the mod changed (step 2, `patch/wide.asm`)

- **View parameters** at $FFFF10-$FFFF24: center (VIS_C), columns (VIS_N), last (VIS_ULT), column at which the drawing waits for the DMA (VIS_DMAC), first column in the framebuffer (VIS_COL0), z-buffer (VIS_Z), angle table (VIS_TAB), sine/cosine scaled by 64/VIS_C (VIS_S00/S02). `ModoOriginal` (128 columns, the game's z-buffer and table) holds from boot (hook at the end of the zeroer $BEA) until the 1st game frame; `ModoLargo` (200 columns) turns on at $16CE before the `jsr $B9A6`. The intro ($5711E) uses the same drawer with the original arithmetic. For co-op: two views = swap these parameters between the two drawing calls.
- **Framebuffer**: columns 0-127 in the original ($FF3926), 128-199 at $FFC700 (5760 bytes); wide z-buffer at $FFDD80 (400 bytes). Column address in `EnderecoCol`; tile-column steps cross from one block to the other (`PassoCol`, `PassoSpr`).
- **Rays**: table of 200 angles (`TabAng200`, `patch/gerar_wide.py`, same formula as $9124: trunc(atan((i-c)/64)·256/π)), ~115° field of view. Camera ($C9D6/$CA2A) with scaled sine/cosine, wall projection x/(z>>6)·VIS_C/64 + VIS_C ($CA86/$CAB4/$CB1A/$CBDE), right clip VIS_ULT ($CB32/$CC7A), segment limits and address ($CCDC/$D5F4, $CD26/$D622), empty columns ($7F92), z-buffer ($B9F6).
- **Objects**: column projection = x/z + VIS_C at $132FC and $11392 (enemies, shots), $16840 and $12EF2 (crosshair); sprite drawers $EDA0 and $EFCA: cut $80/$7F → VIS_N/VIS_ULT ($EDAC, $EEBC, $F00A; `hookjmp` hooks that also cover the conditional branch), z-buffer ($EDFC, $EE96, $EFF0), address ($EE5E), steps ($EF32, $EFB0, $F080, $F0F4, and $D05E in the walls). Center columns: $1266A, $167C4, $10A08/$10A10, $131A2. $12062 also projects, but uses only |x/z| for distance: I did not touch it.
- **VRAM**: tiles of columns 128-199 at $D000 (12 tile columns) and $F000 (6), unused areas. DMA in the VBlank in 4 pieces ($AEE, $B74): 8000 bytes in part 1, the rest (2240 + 3840 + 1920) in part 2; WIDE_DMA ($FFFF26) turns on at the 1st wide frame, DMA_LARGO ($FFFF28) keeps the part 1 value for part 2 of the same frame (without it, part 2 of one frame erased the signal before part 1 of the next and columns 64-99 vanished).
- **View map** in plane B, 50×10 (columns 59-63 and 0-44, rows 5-14): `MapaVista` only rewrites when two sentinels ($C280 = $8033, $C74E) moved, that is, when the game redrew the panel. Before that it copies the panel's **side boxes** (columns 0-3 and 36-39, rows 5-14, which the view covers) to the wide margins below (rows 16-25, columns 60-63 and 40-43).
- **Enemy counter** in the left box: only `$1E00E` writes it (VRAM $C482, tiles $E58E + digit, called by $57E0C when the number changes). The hook at $1E028 writes into the new box and keeps the tiles at $FFFF2A/$FFFF2C so the box copy can rewrite them. The "99" in the right box is the **health**: `$D98E` (called on damage $D8EE, on items $11BC6/$11BD4 and at $2ABC) computes (health×100−1)/100, picks the color by range (>80, >60, >40, >20) and draws the two digits (font at $16E618, 32 bytes per digit) in the tile of cell $C4CA of plane B and the next one. In the wide view that cell belongs to the view: `VidaTile` (hook at $D998) hands over tile $395 directly. Writing the health to RAM does not redraw the box.
- **Player at fixed pace**: one step = `$DAB8` (control and movement) + `$EC1C` (camera sway, taken out of the loop at $16C2). `PassoJogador` (hook at $1680) gives 28 steps/s through a VBlank accumulator (up to 3 per frame); a frame with more than 4 VBlanks gives 1 step with no catch-up (at 100% it stays like the original). Extra steps see PAD_ANT = PAD (no new button); buttons pressed in a frame with no step stay in $FFFF32 and count on the next step. Intro demo and $FFFF38 <> 0 (tests): 1 step per frame. Step counter at $FFFF34.
- Measured on the Wide core: the wide view costs 8-10 VBlanks per frame at 100% (was 5-6) and 3 at 400%.

## Co-op (step 3, 2026-12-11, `patch/coop.asm`)

Game findings that co-op uses (the code and the new variables are commented in `coop.asm`):

- **Title**: cursor at -$778E (A6) = $FF0872 (0 hidden, 1 START, 2 2 PLAYERS, 3 OPTIONS); choice at $1C9E0, up/down at $1D3D0, menu sprites at $1D304. Cable mode: $FF0016 (never leaves 0 in the mod).
- **Controller 2**: the same read as $804 on port $A10005; the cable code leaves $A1000B in serial mode, so the mod rewrites the port's control on every read. An empty port reads "everything pressed".
- **Player state** swapped per frame (`TabTroca`): $FF0DDE-$FF0EB5 (position, angle, health $FF0DE5, death -$721E, cells), $FF1030-$FF10A1 (character at $FF1030 = -$6FD0, inventory, weapons, ammo), $FF116E (6 bytes: height and stair/elevator step) and the player object $FF119C ($44 bytes). $FF0EB8-$FF102F belongs to the world: doors and triggers ($FF0EC6), cable message ($FF0FFA), map pointer $FF1024 and floor $FF1028.
- **Objects**: pool at $FF11E8 (64 × $4C, allocator $13466); object step $1322C; its beginning ($131E8-$13222) copies the player's position to object $FF119C. The handlers read the player's position directly ($FF0DEC, 139 reads).
- **Partner avatar**: the cable-mode one (type $0D, created by $1C826, drawn by $16B74, state assembled at $1C43C), called directly without a cable. Spawns ±$40 from the floor start ($1304).
- **Character selection** $C6362: loop that blocks the game. A1 = $13298, controller at $FF002E/$FF0032, cursor = character at -$6FD0. Only confirms if the character is in $FF28EC (5 bytes, 1 = available). On opening it writes $E082 to $FF2704 (the tests use this). Called by $E0A (start of game) and $1802 (death).
- **Start of game**: $E00 clr -$6FD0 → jsr $C6362 → bsr $102C → bra $976.
- **Inventory**: each floor start assembles the inventory from the team table (-$570F/-$570A, $13A2-$13D0); $E78 stores and $EB6 reloads.
- **Death** ($1742-$19D4): health (-$721C) ≤ 1 counts -$721E up to 30 → $1788: $C62E8, erases the character in $FF28EC, OR of the 5 (0 → game over at $19D8, which goes back to the title). Otherwise $E78, selection, reload ($C6156 and others), start cell (class $77; x = (i&31)<<8+$80), $EB6, drawing; ends at $19D0 clr.w (-$56EA) / $19D4 bra $1442. **Does not reload the map**: dead enemies stay dead.
- **Character sheet**: table $2CC8[character] → image; header with tile count, tile offset ($188), width 16, height 12, map (flags 0) and the raw tiles. Drawn by $1F72 with d0 = $80A0 (tile $405), d1 = $C830 (plane B row 16, column 24), d2 = $30, d3 = $E000. The co-op crop (image columns 0-11) has ~127-133 different tiles.
- **Panel map** $E816: camera at -$7218/-$7216 (clamped between $500 and $1B00), redraws the cells only when the player changes cell ($E8A6 → $E930). With the detector (-$6F9E ≥ 0) it goes through $EA34/$EA92, redraws every frame and places enemy sprites (classes $29-$2B and $65-$6B; y = $10A+8·row, x = $EA+8·column, tile d5+5). Player dot: $E966, y = $12E + (y − camera cell)/32, x = $10E + ..., tile from table $E956 (animated by -$714A, $E34F...). Tile $34F in palette 2 comes out blue (partner's dot).
- **Stairs and elevators**: dispatch per cell $B4E4 (classes ≥ $12, table $B51A), called from **inside the drawing** $B9A6 (at $BAE6), not from movement. Elevator: $E6EC/$E74C set -$6E90 = ±1, the rise/descent animates at $B768/$B7AA through -$6E92 ±$40 ($FF116E). $B7EC goes up a floor and $B862 goes down, both continue at $B8FC. The maps of all floors sit in RAM at $FF7CD6 + floor·$400.
- **End of the part**: exit cell (class $81, handler $E634) writes -$58DE = 1 → $1A40 → fade $1CBC → next part ($102C, $976). Current part at -$58E4. Handler table per class at $E420 (dispatch $E3C4/$E3F8).
- **Floor 1 of part 1**: elevator at cell (15,4), class $56; start at (15,29).
- **Framebuffer** (from step 2): FB_A $FF3926 (columns 0-127), FB_B $FFC700 (128-199); one tile column = 4 columns × 80 rows = 320 bytes, one byte = one doubled pixel. Palette 0: color 15 black, 12 light.
- **Sky**: $1470-$15E6 writes the panorama column by angle; needs a4 = $C00000 on entering $15E8.
- **Number of an inventory slot** (ammo, %): eight routines compute d0 = slot × $200 + $9600 ($10B0C, $10BE2, $10CD0, $10DCA, $10EB6, $10FA2, $124E8, $128CE: `lsl #8 / lsl #1 / addi #$9600`); `EndEspaco` diverts to player 2's tiles when player 2 is active. Inventory records at $FF1036 + 4 × slot (byte 1 = type, byte 2 = quantity); carousel order at $FF104A (5 bytes). Target weapon $FF1051 comes from table $11C1C by type (pistol 8, shotgun 12); the pistol has 6 shots and disappears at zero, as in the original.
- **Player 2's health** in the 99 box of half 2: tiles $5D8/$5D9 (VRAM $BB00, after the 80-sprite SAT), chosen by `VidaTile` when player 2 is active; `VidaCheca` (in `BlocoFim`) redraws when the health changes, with the last one drawn in `VID_ULT` ($FFFF7C, 2 w); `PainelCoop` points cells (3,21)/(3,22) at these tiles.
- **VRAM used by co-op**: player 2's inventory slots 1-3 at $F780 (tiles $7BC+), player 2's weapon in hand at $B380 (tiles $59C+), player 2's sheet in free tiles (`PoolFicha`: $7EC, $5B1, $5E1, $563, $670, $6F8, $7F7 and those of player 1's sheet outside the crop).
- **Panel notices**: queue at -$7732 ($FF08CE, 16 pointers) and counter at -$76F2 ($FF090E); $1E0C2 enqueues. The processor ($1E0FA, called at $1464) writes 4 lines of 9 characters in plane B ($CA04 = row 20, column 2; font at $1E04C, from $1E204), plays the sound from the list that follows the text ($1E288 → $D796) and, after -$76F0 frames, erases with tile $E573 ($1E148). Texts at $1E5C2-$1E7EA. HEALTH CONDITION LOW comes from $D952 when health (-$721C) is ≤ $32.
- **Palette 0 changes mid-screen** (sky and floor gradient): a sprite that must stay black uses palette 3. A 1×4 sprite uses 4 consecutive tiles in VRAM.
- **Mod RAM**: $FFF000-$FFF193 (P2_BUF), $FFF400 (DONO_TAB), $FFF500-$FFF628 (panel), $FFF900-$FFFB18 (tile bank and sheet), $FFFF40-$FFFF79. The stack stays below $FFF000 (SSP). Static references to $FFF000+: only the boot zeroer ($BEA) and the reset ($FFFFF8). Sentinels ($A5) in the free ranges $FFF1A0-$FFF3EF, $FFF640-$FFF8EF, $FFFB20-$FFFEEF and $FFFF80-$FFFFEF intact after 60 s of co-op with two deaths.

## Steve Mode (new item, 2026-12-11, `patch/steve.asm`)

- **Damage** `$D800` (entry: D0 = distance; returns early if dying, -$721E nonzero, or out of
  range, D1 ≥ $400). D1 = 16 − dist/64, character 3 takes 3/4 and 4 takes 1/2. Vest =
  `-$6F9C` (A6) = $FF1064: inventory slot of the vest, -1 = none. With a vest all the damage
  goes to it (`$10EAC`: slot ammo − $100 per hit) and health does not drop. Without a vest:
  `$D85E` stores the health in -$721A ($FF0DE6, the HEALTH notices compare before/after at `$D940`)
  and `$D864` subtracts. `$D7DC` is a second path that protects with the item at `-$6F9A` instead of
  the vest (forces -$6F9C = -1 and calls `$D800`). All damage goes through `$D800` (5 callers and a
  pointer in an object). Found by reading the linear disassembly from the writers of -$721C.
- **Hooks**: `$D834` (`SteveAcerto`, hit within range, with or without a vest: resets the
  count), `$D85E` (`SteveDano`, 10 bytes: subtracts D1 twice; D1 stays intact for the
  knockback), `$10B2A` (`StevePistola`, 8 bytes, inside the ammo spending `$10B00`).
- **Ammo**: `$10B00` spends one shot from slot `-$6FB6` (A6) = $FF104A (the weapon in hand):
  record at $FF1036 + 4 × slot, word 0 = type, word 2 = ammo × $100; the number
  shown is ((n − 1) >> 8) + 1, so $6300 = 99. With ≤ $100 the slot disappears (`$10B8C`). Type 8 =
  pistol (table $11C1C → weapon 8, handler `$12EAC`, which calls `$10B00`). Weapon handler table
  at `$12A98` (15 entries).
- **Per frame**: `SteveQuadro`, once per player with that player's state in the game RAM (called
  by co-op's `BlocoFim`; without co-op, hook at `$16D4`). Time = difference of VB_CONT since the
  last frame of that player; a frame with more than 20 VBlanks (pause, selection, floor change)
  does not count. Pistol below $6300: writes $6400 and calls `$10B00` with -$6FB6 swapped, which
  draws the 99 in its slot (in co-op, `EndEspaco` sends it to player 2's tiles).
- **Options menu** (7 rows): cursor $FF2704 = 0 Password, 1 Controls, 2 Steve Mode, 3 Music,
  4 Voice, 5 Sound Test, 6 Exit. Plane rows every $100 starting at $C314 (row 6, column
  10); the original drew Exit (item 5) one row lower (`$10B4C8` added 1) and left
  row 16 empty. Action per item in `MenuDespacho` (in place of `$10B5B2`). Option in bit 1 of byte
  $FF0014 (word: bit 9); the cold boot writes $030F.
- **RAM**: $FFFF80 `STV_VB` (2 w), $FFFF84 `STV_T` (2 w, VBlanks without a hit, saturates at 300),
  $FFFF88 `STV_ACC` (2 w, regeneration remainder in VBlanks × 100), $FFFF8C `STV_REGEN` (points
  regenerated, for tests). In the range that step 3 checked free with sentinels.

## Weapon switching in both directions (new item, 2026-12-12, `patch/troca.asm`)

- The game's switch: `$DADA` (C pressed now, inside `$DAB8`) → `$1125E`: sound $6B through `$D760`,
  rotates the 5 bytes of the carousel `-$6FB6` (A6) = $FF104A to the left (the 2nd comes to the front) and
  `$11C02` picks the weapon of the front slot (record type → table $11C1C → -$6FAF).
- `TrocaModerno` (called by `Moderno` in `main.asm` on every player step): A pressed now
  rotates to the right, with the same sound and `$11C02`. The modern jump moved to MODE (bit 3
  of $FF802F; on controller 2, of PAD2_6). Test counter `TROCA_CONT` = $FFFF8E (w).

## Kit per character (2026-12-12)

- `$F2A`: the character's kit in $FF1030, table `$F98` (8 bytes per character: type.w, ammo.w ×
  2; type 0 = nothing). 0 = pistol 6 + type 3 × 10; 1 = pistol 6 + type 2 × 2; 2 = pistol 6 + type
  1 × 10; 3 = nothing; 4 = type $C × 6 + type 1 × 10. Called at the start of each part (`$13D6`, after
  `$13A2` rebuilds the stored inventory) and on the new character after death (`$195C`, after
  `$EB6` inherits the dead one's inventory). Skips the kit in part 1 when -$6FD8 = $F (path of
  `$F6C`). End at `$F66` (hook `SteveKit`).
- `$11084`: puts an item (D0 = type, -$6FCC = ammo; 0 = default from table `$11222`, cap at
  `$11240`); adds to the slot of the same type; with all 5 slots full (-$6FB1 = 5) it does not put (D7 = -1).
- Team's stored inventory: types at -$570F (5 b, $FF28F1) and ammo at -$570A; `$E78` stores
  (on death, `$17F8`, and at the end of the part, `$1AB8`), `$EB6` reloads; a new game zeroes it (`$FEC`).
  -$6FB1 ($FF104F) = slots used. `$10A30` restarts the carousel ($01020304, 4).
- Co-op: `InvInicio` (coop.asm) gives the kit to both; in a new game player 2 starts with an empty inventory and
  their own character (before, it copied player 1's).

## DMA queue and sprite list (2026-12-12, `patch/sat.asm`)

- **DMA queue**: 14-byte requests (regs $93-$97 + command) starting at $FF0544 (-$7ABC, A6);
  end of the queue at $FF0036 (-$7FCA). `$744` enqueues (D6 = words, D4 = source, D5 = VRAM
  destination) and does not write the -1; `$171E` writes the -1 at the end, after enqueuing the SAT at `$1714`.
  `$79A` (start of the iteration, with the screen on and being drawn) sends everything up to the -1 and returns the
  pointer to $FF0544 without writing -1. Also zeroed at `$11C8`.
- **Sprite list** (SAT): assembled at $FF0044 during the frame (inventory slots $108FE,
  map $E978, $ECF6...), 11-14 sprites in 1P, goes to VRAM $B800. The inventory slots
  are 5 sprites 4×4 (tiles $4B0-$4FF, palette 3) at y = 3, x = 40/88/144/200/248 (320 px).
- At 400% `$79A` always lands on screen lines 32-34, and swapping the list in the middle of the drawing
  makes the foot of the slots flicker. `SatVBlank` (called by `DmaParte1` of wide.asm, in game only)
  sends the queue in the part 1 VBlank if it is finished (-1 in the pointer), zeroes the pointer
  and writes -1 at $FF0544; `$79A` finds the queue empty. Test counter `SAT_CONT` = $FFFF90 (w).
  Found by: frame-by-frame image diff (`teste_sat.py`), `mdtrace --watch FF0044:112:w --bp
  079A --bp 146A` (the list is ready before $146A) and the queue read in `mdtest`.

## PLUS on the intro (new item, 2026-12-12, `patch/plus.asm`)

- **Title screen** $1D000: uploads the name font ($119A86: 143 tiles, header count/offset)
  to VRAM from tile 1 and the rest of the scenery; loop at $1D144 (one frame per iteration).
- **Name**: ready-made tile map at $119B8E, 128 columns × 12 rows, one row every $100 bytes;
  value v draws tile v+1 (the mirror flags go along). Every 4 frames ($1D1B8, counter
  -$76EC = $FF0914) $1D1CA writes column -$76EE/2 ($FF0912, in bytes) of the map to column
  (-$76EE/2 + 42) & 127 of plane A ($E000, 128 × 32), rows 0-11; from $100 on it writes empty
  columns. Plane A scrolls 2 px per frame: -$76EA ($FF0916) decreases by 2 and goes to the per-row
  scroll table ($FF0938, DMA to $BC00). Rows 13-27 of planes A and B are the floor in
  perspective; the silhouette is 16 sprites.
- **Cycle**: with -$76EA = -$560, $1D472 clears rows 0-11 of plane A, zeroes the counters and
  shows the START cursor. Demo: -$7928 ($FF06D8) starts at $564 ($1D13A), decreases 1 per frame and at
  0 goes to the demo ($1D370) = two passes.
- **Letter**: core of index 1 and a 4 px outline that grows with distance (4, 7, 10, 13 on
  straights; 3, 5, 7, 9, 11, 13 on diagonals; concave corners rounded with 2 and 3). Palette 0 in
  alternating gradient (neighboring indices are not neighboring colors). Original cores: Z 8, E 80, R
  152, O 224, T 360, O 432, L 520, E 584, R 648, A 720, N 792, C 864, E 952 (x in px), rows 8-87;
  8 px between letters, 56 px between words.
- **Floor flashes** ($1D4F6, per frame): two channels, each a list of durations (channel 1
  $1D584, count -$7788 = $FF0878; channel 2 $1D594, -$7786); the brightness lights up in the last 64
  frames of each stretch and $7C16 holds dark. In the original they end ~613/~573 frames after the
  start; pointers written at $1D108/$1D110 and at the restart $1D492/$1D49A.
- **The mod**: `gerar_plus.py` builds P, U and S from pixels of the R (belly closed by mirroring, rotated
  for the U, shortened by 8 rows for the S) and of the L (top of the stem, tip of the bar), joined by the
  lowest index, and generates `plus.inc` (map of 168 columns and the tiles that do not exist in the font, not even
  mirrored: 33). New tiles in the title VRAM from $440 ($8800, after co-op's "2 PLAYERS"
  at $430), uploaded at $1D0F4. The column loop ($1D1EC-$1D224) is redone because the
  original uses D5 = $100 as the row step **in the map and in the plane** (changing only the $100 breaks the
  plane). Column written 48 ahead instead of 42 ($1D1D0): it stays outside the 400 px of the Wide core.
  Cycle at -$6D0, demo at $6D4, flashes with two more stretches (+184 frames).
- VRAM unused on the title (zero at frame 1440): $8600-$B7FF, $BA00-$BBFF.

## Credit in the title footer (new item, 2026-12-12, `patch/credito.asm`)

- **Menu font** (8×16): table $C7196, per ASCII−32 character two words (top tile,
  bottom tile, palette 3); raw tiles in the ROM at $11BB16 + tile × 32 (they only exist in VRAM
  on menu screens). Palette 3 of the options: 9 = light stroke, 8 = black border, D/E = shadow. Plane
  drawing by $C6AA4 (D0 = cell, A0 = ASCII text ending in 0).
- **Title palettes**: in the name loop palette 0 is fixed (1 = white of the big letters,
  15 = black); 1 to 3 blink with the floor flashes.
- **Title sprite list**: assembled in the loop at $FF0044 (pointer -$7FC2 = $FF803E, next
  link -$7FBE = $FF8042), 8-byte entries as in the SAT; the silhouette is 16 sprites ($1D2BA) and the
  menu a few more ($1D2DA); $1D338 closes the chain and $744 sends it to $B800. The VRAM SAT
  shows the list from 0 to 2 frames later (the tests tolerate this).
- **The mod**: hook at $1D31C adds 6 sprites of 4×2 (tiles $470-$49F, VRAM $8E00, uploaded
  on the 1st frame of each pass, scroll −2) when the scroll ≤ −28 (the Z reaches the 360 px of the
  Wide); the restart zeroes the scroll and the credit disappears. `gerar_credito.py` generates `credito.inc`.

## Slower Steve Mode (new item, 2026-12-12, `patch/lento.asm`)

- `$DAB8` zeroes the three targets (turn $FF0E80, walk $FF0E84, strafe $FF0E88) at the start of each step
  (`$DAEE`); the classic scheme and `Moderno` write them and both go on to `$DBE2`, which smooths them.
  Crouched (height $FF0E1A < 0), `$DC16` divides walk and strafe by 2; turning doesn't change.
- `LentoAlvos` (6-byte `hook` at `$DBE2`, only the `cmpi`; the `bne` at `$DBE8` uses the flags the
  routine redoes at the end): with Steve Mode, turn ÷ 2, walk and strafe ÷ 3; classic crouched
  × 2/9 (with the game's ÷ 2 = 1/9; the modern scheme already pre-scales by 2/3). Measured targets:
  40/40/16 → 13/13/8, crouched 4.

## FLOOR CLEAR notice (new item, 2026-12-12, `patch/limpo.asm`)

- **Enemy count** `$57E0C`: floor objects -$58D6 ($FF272A) with flags `$14` + floor map cells with an
  enemy class ($29-$2B, $65-$6B) not yet activated; capped at 99; result in -$58D2 ($FF272E), box
  counter through `$1E00E` when it changes. At 0 it writes -$58D4 ($FF272C) = $E1 (`$57EAC`) and puts
  "ZERO ENEMIES REMAINING" ($1E7B8) in the notice queue; with -$58D4 ≠ 0 it stops counting. Called by
  the loop every 64 logic frames (`$1452`, `$FF0EB6 & $3F`), on floor change (`$B900`) and when
  enemies die (`$14AD8`, `$15698`, `$18532`...).
- `LimpoMarca` (hook at `$57EAC`) turns the notice on for 300 VBlanks: `LIMPO_ATE` $FFFF92,
  `LIMPO_ON` $FFFF94, `LIMPO_CONT` $FFFF96 (tests). Drawn in the framebuffer, own 5×7 font (copy of
  co-op's `GameOver.frase`): 1P through `LimpoUm` in `BlocoFim`, co-op through `LimpoMetade` at the
  start of `AvisoEspera` (skips the half waiting at an exit).
- Careful: `move.w (sp)+,dN` changes the flags; to return Z from a routine, use `movem.w`.

## Partner avatar on another floor (fix, 2026-12-12)

- Object drawing (`$132AE`) skips any object whose floor (+$32) isn't the current one ($FF1029); the
  enemy count does the same. The avatar was born with the starting floor and never changed: on the
  next floor nobody saw the partner. `AtualizaAvatar` (coop.asm) writes $FF1029 into +$32 every
  frame. Found by reading the avatar object in mdtest after the elevator and the disassembly of `$1329A`.
- Part 1 maps (RAM $FF7CD6 + floor × $400; class = table $FF7BC6[byte]): elevators by class,
  handlers at $E420: $56/$52/$5A go up ($E6FE), $55/$51/$59 go down ($E69E), $57/$53/$5B both
  ($E75E), $54/$50/$58 the door cell ($E7D6); floor start = class $77.

## Weapons: aim in the wide view and Steve Mode handgun (2026-12-12, `wide.asm`, `patch/pistola.asm`)

- **Item types** (order of the "... COLLECTED" messages at $1E326-$1E5CB, checked against handgun 8 and
  shotgun 12): 2 mine, 3 vest, 4 fire extinguisher, 5 fire suit, 6 flashlight, 7 hand grenade, 8
  handgun, 9 night vision, 10 laser aimed gun, 11 rocket launcher, 12 shotgun, 13 flame thrower, 14
  pulse laser, 15 scanner. Weapon in hand = table $11C1C[type] in -$6FAF ($FF1051); shot handler
  through table $12A98 (2 $12BFE, 4 $12CFE, 7 $12E7C, 8 $12EAC, 10 $12F62, 11 $12FF4, 12 $1303C, 13
  $13024, 14 $130DE). -$6FA8 ($FF1058) ≠ 0 = weapon busy (switching); writing the weapon every frame
  locks that value at $20 and the weapon won't fire.
- **Aim**: `$167B0` finds the target (D1 = half width of the window, D2 = aim column; returns A1 =
  object or 0). Called with D2 = -$71D8 + $40 at 9 places: $11DF6, $12574, $1271E, $1294E, $12D2A,
  $12EF2 (handgun), $12F96, $1307A (shotgun), $1311C. The widescreen only replaced the $40 with the
  view center at $12EF2; the other 8 kept aiming at column 64 (left of the center of 100, right of the
  center of 50 in co-op) and only hit up close. Now all 9 use `ColunaMira`. Found with
  `teste_armas.py` (shotgun with no hit on v0.6) and a grep for `bsr $167b0` in the linear disassembly.
- **Damage**: the weapon handler calls the enemy's hit handler (+$0A of the object) with D0 = distance
  measure and D3/D4 = player − enemy. Damage = $400 − D0 on health +$36 (dies below 0), knockback =
  direction × (damage >> 3) on +$2A/+$2C. Handgun: D0 = dist²/512 (characters 0 and 2: /1024); shotgun:
  dist (character 0: /2); extinguisher: fixed damage 24 up to $12C. First-floor enemy ($182FC): 400
  health, hit at $187C8, death at $184E4 (becomes $186B8). 11 handlers do `sub.w D0,($36,A0)`; 5 have
  the special death (damage ≥ $338 and dead: `bsr $157CA` + `move.b (-$5910,A6),($30,A0)`; $157CA uses
  D0 = damage and D3/D4 = direction × 256 / (dist + 1) and creates object $158CC).
- `PistolaAcerto` (hook at $12F46, 6 bytes `movea.l ($A,A0),A1 / jsr (A1)`): with Steve Mode,
  D0 = $400 − damage/11 (v0.8; it was /6 in v0.7). If the handler pushed (+$2A/+$2C changed), the
  knockback is redone at scale (damage/6) >> 3 instead of (damage/11) >> 3; if the shot killed and the
  original damage ≥ $338, it redoes the special death when the handler has one (looks for
  `cmpi.w #$338,D0` up to the `rts`). RAM: `PST_CONT` $FFFF98 (weakened hits), `PST_ESPECIAL` $FFFF9A
  (special deaths redone), `PST_ESCALA` $FFFF9C (scale of the last knockback), for the tests only.

## Two visual bugs in v0.8 (fixed in v0.9, 2026-12-24)

**Options arrow 16 px below the item** (all 7 items; in the original the 6 are right).
- Cursor routine `$10B4C8` (D3 = item): `cmpi.w #5,D3` / `bne $10B4D2` / `$10B4D0 addq.w #1,D3` /
  `lsl #4` / `addi #$B4` → sprite y (tile $4AE, x 56). The `addq` was only meant for the original's Exit.
- Cause: `steve.asm`'s `remendo $10B4C8, 8` replaced the compare and the branch with `nop`, but left the
  `addq` at `$10B4D0`, which then ran every time. The action follows `$FF2704` and matched the **text**; only the arrow was off.
- Fix: `remendo $10B4C8, 10` with 5 `nop`. The arrow sits at y = 52 + 16 × item (Exit at
  148, as in the original). `teste_steve.py menu` missed it because it only reads `$FF2704`; the `seta` scene compares the sprite with the text.
- To measure: SAT in VRAM $B800, sprite with tile $4AE; y − 4 = text line (48 + 16 × item).

**"DECEASED" on the character the partner is using** (start of co-op and on each death).
- `$C6A16` stamps the tilemap `$CA0B2` (40×28, tiles $3A3-$4AF, base $43A2) on plane A ($C000 or
  $D000, depending on `$FF2704` = $E082 or not). Called at `$C63D8` (open), `$C685E` (up) and `$C68B8`
  (down), whenever `$FF28EC`[character] ≠ 1. `$C64EE` uses the same list to refuse the confirmation.
- Cause: `SelecaoInicio` and `MorteFim` (`coop.asm`) also zero `$FF28EC` for "in use", the same value
  as dead. It's only visual: the partner's character can't be picked, and the list stays right.
- It can be told apart without new RAM: the partner's is `P2_BUF+R2_P2` (already right on deaths; on player 2's
  first selection, `SelecaoInicio` writes player 1's there before the `jsr $C6362`). Don't use value 2 in the list: `MorteLista` tests ≠ 0.
- Fix: `CarimboSel`, a hook at `$C6A16` (6 bytes) that, with COOP and character = the partner's, writes
  "IN USE" through `$C6AA4` on line 25 ($CCA0/$DCA0), free below the description; otherwise it goes on to the original stamp.
  Dead characters keep DECEASED in 1P and co-op. Test: `teste_coop.py em_uso`.

## Savestate from one version in another (2026-12-24)

A v0.8 savestate loads in v0.9 and plays the same, but **freezes at the end of the game**: it holds addresses of the mod's
code, which move with every build. Addresses swapped in the playtest savestates (v0.8 → v0.9):
- `$FFEFFC` (top of the stack): return of the `jsr $102C` at the end of `SelecaoInicio`, $201AD2 → $201B20. This is what froze.
- `$FFEFB8`: return of a `bsr`, $2025A0 → $2025EE (only in one of them). `$FF087C`/`$FF0880`: `PlusFlash1`/`2`, + $4E.
- In the file: RZIP (byte 6: 1 = zlib, 2 = zstd) → RASTATE → `MEM ` block → 68000 RAM at offset 16, with
  the bytes swapped inside each word. Check through the end of the game, the title and co-op, not just a few seconds.

## Player 2 regeneration at 500%: it was the test (2026-12-24)

- `teste_steve.py coop` flagged player 2 regenerating at 143 VBlanks. `vida_de` only looked at bit 0 of `ATIVO`; with bit 1
  set (swapping) the healths may already be swapped, and player 1's, going up, passed through player 2's (`ATIVO` = 3, player 2's `STV_T` at
  144 of 300). At 500%, 8 to 17 of every 699 VBlanks fall in the middle of the swap; at 100% and 400%, none in the measurements.
- Correct reading: player 2 starts at 299-302 VBlanks, at 4 different moments and at 100, 400 and 500%. **Rule: don't read player
  state with `ATIVO` & 2.**
- Random active play (12 sessions of 7,000 VBlanks, 1P and co-op, 100/400/500%): no early regeneration.
  Health going up before 5 s is the medkit (`$11BB2`: +20, or +40 for character 2; `STV_REGEN` doesn't change)
  or a new character (0 → 100).

## Log

- 2026-12-11: step 0 (feasibility of the fps lock). Ghidra imported and seeded with coverage from
  boot to the 1st floor (582 functions). Loop, counters and timers above; measurements and verdict in
  the internal roadmap (not published) ("Step 0: feasibility"). Disposable proof of concept (hook at $146A
  waiting N VBlanks since the last request, variable at $FFFF00) left out of the project.
- 2026-12-11 (2): requested during playtesting: enemies at a 200% pace and everything else at 500%. How I found the
  object loop: (1) test ROM with a mask at $FFFF10 that skips each `jsr` of the loop
  ($16B0-$16EC, $1452-$1464, $1680, $1642) and mdtest measuring what stops; (2) the enemies did
  not spawn in MAME through the input path, not even with teleport; fixed by copying the whole RAM
  ($FF0000-$FFDFFF) of the mdtest state to MAME with `--escreve` (calling
  `mdtrace.main([...])` from Python, the command line cannot hold it) and then `--watch`/`--trace`
  showed $14624 → $183FA → `jsr (A1)` at $13286 → $131E8. Disposable proof of concept:
  `hookjmp $13224` that only lets the list run every 3.5 VBlanks (count in 1/4 VBlank,
  no catch-up of delay). Result in the internal roadmap (not published).
- 2026-12-11 (3): test version in `patch/main.asm` (same hook as the PoC, `INI_PASSO = 14`).
  `testes/teste_inimigos.py`: 100% same as the original, 400% and 500% with the list at 17.1 steps/s,
  no freeze in 40 s of play.
- 2026-12-11 (4): step 1, modern controls. Controller map: $804 reads the port, $DAB8 applies it
  (see tables). The game already had strafe (A+left/right), smoothed turning, jump and crouch; the
  modern one only writes the same targets as the original ($FF0E80/84/88, $FF0E1C/20) with other
  buttons, so speeds and smoothing are the game's. Options menu found by the ASCII strings
  ("Players:" at $10B71A) and read in the disassembly. The option lives in bit 8 of $FF0014
  because the zeroer $BD2 (boot and restart) clears $FF0018 onwards and $FFF000-$FFFFFF.
  Notes for the tests: turning also shifts the position (pivot off center); walking
  fast the game sways the angle ±2 and the height ±1; at 100% a 3-frame tap can fall
  between two controller reads (one per logic frame, 5-8 VBlanks), also in the original.
- 2026-12-11 (5): crouched in the modern scheme at 1/3 (pre-scaling the targets by 171/256 before the game's
  division by 2). Measured: standing cruise 40/logic frame (reached in ~25 frames), crouched
  original 20, modern 13.
- 2026-12-11 (6): step 2, widescreen feasibility. Screen assembly read in the VBlank and in the loop; drawing profile with HV counter; cost of widening simulated (CPU burned in proportion + stretched DMA) and measured with `medir_fps.py`. Verdict: fails the criterion at 400% at any width; options in the internal roadmap (not published).
- 2026-12-11 (7): step 2 done, option 2 chosen (400 px, player at ~28 steps/s, at 100% one step per frame). How I found the rest: the objects' projection points by the pattern `addi.w #$40` after `divs` and `move.l #$10000,D5` in the linear disassembly; the sprite drawers by the `lea (-$46DE,A6)` (framebuffer − 4) and `#$FF6126`; the readers of the z-buffer center by `-$1E5A,A6` and `#$FF6196`; the box counter by the only constant VDP command in that range (`#$44820003`, grep for `#$4[2-7]xx0003`). The empty strip in columns 64-99 showed up only on screen, with the right framebuffer in RAM: it was the DMA (signal erased between the parts). Entering the game in the tests by health = 100 and $FF0E06 <> 0 (the rate of $FFBE5C changes with the wide view).
- 2026-12-11 (8): played in a test on the Wide core: movement and fluidity approved, but the enemies were invisible (on the map, shooting and taking health). Cause: the hook at $EDAC was a 6-byte `jsr` on top of `cmpi.w #$80,D1 / blt $EDB4`; the `blt` vanished and the `rts` at $EDB2 always ran, so the sprite drawer never drew. At $EEBC/$F00A the `sub.w D1,D7` after the covered stretch started running always. Replaced by `hookjmp` that redo the branch. Counter $FFFF3A (sprites that went past the cut) and a check in `teste_widescreen.py`.
- 2026-12-11 (9): step 3, split-screen co-op, stages 1-7, each with scenes in `teste_coop.py` (12 scenes at the end). Addresses in the "Co-op" section above. The sky crash (address error with a player out) came from the mdtest exception frame: PC $1616, read by OCR in 3×; a4 = $C00000 was missing when jumping to $15E8.
- 2026-12-11 (10): playtest of step 3. The enemies were too fast at 400% in 2P because `BlocoFim` fell into `ObjetosCoop` (found with counters in a debug build: the return address at the start of `ObjetosCoop` was $16DA, which is the return of `BlocoFim`). Also: notices over player 1's map, the sheet after player 2's pause and the strip between the halves (internal roadmap, not published).
- 2026-12-11 (11): Steve Mode. Damage, vest and ammo read in the linear disassembly (writers of
  -$721C and of -$6F9C; weapon table through the `jsr (A0)` of `$12A90`). Options menu with 7 rows.
- 2026-12-12 (12): reverse weapon switch on the modern scheme's A, jump on MODE. Switch routine read from
  the `bsr $1125E` at `$DAEA`.
- 2026-12-12 (13): playtest: characters 3 and 4 with no pistol in the kit; co-op copied player 1's
  inventory to player 2. Kit read from the `jsr ($F2A,PC)` of `$13D6`. Enemies at 13.3 steps/s.
- 2026-12-12 (14): flickering line at the foot of the ammo numbers at 400%: the SAT went to the VDP mid-
  screen through `$79A`. Moved to the VBlank (`sat.asm`).
- 2026-12-12 (15): PLUS on the intro. Name routine found with a 2-frame `mdtrace --trace` on the
  title and the disassembly of $1D000; floor flashes through the pointers $1D584/$1D594 after seeing the
  dark floor with the PLUS on screen.
- 2026-12-12 (16): credit in the footer. Menu font found through the text routine $C6AA4 and through the
  tiles read from VRAM on the options screen, searched for in the ROM.
- 2026-12-12 (17): slower Steve Mode, FLOOR CLEAR notice and avatar on the right floor (sections above).
- 2026-12-12 (18): shotgun not killing (aim of 8 weapons at column 64) and handgun ÷ 6 in Steve Mode (section above).
- 2026-12-12 (19): handgun ÷ 11 (5 shots) in Steve Mode, knockback kept at 1/6.
