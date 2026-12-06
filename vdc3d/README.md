# VDC3D — a first-person shooter on the Commodore 128's 80-column screen

A first-person 3D game for the Commodore 128 in the style of the early-90s
shooters. It runs on the 80-column VDC screen with the CPU at 2 MHz. The
setting is a derelict orbital station; maintenance drones have turned
hostile, and you clear the station of them. It is a prototype for finding
the machine's limits: one level, one kind of enemy.

```
x128 -autostart vdc3d.prg        (look at the 80-column window)
```

On a real C128: `vdc3d.d71` (1571) or `vdc3d.d64` (1541) holds the game
and `vdcbench`; in 128 mode, with the 80-column monitor, `RUN"VDC3D"`. The
joystick goes in port 2.

| key | action |
|---|---|
| W/S, joystick up/down | move |
| A/D, joystick left/right | turn |
| Q/E | strafe |
| SPACE, fire button | shoot |
| F1 | how frames go to the VDC: RUNS, WAIT, NOWAIT, BLANK, BLANK+ (see below) |

The game opens on its title, drawn over the station while the view turns
slowly; SPACE or fire starts. The top HUD row shows health, ammo, the
drones left and the seconds of play (the clock stops when the game ends, so
it shows how long clearing the station took). The row below shows frames
per second, and how long the CPU work and the VDC took, in microseconds.
The drones wake up when you come within 6 cells, come at you and fire; the
closer they are, the more often they hit. Three hits destroy a drone; the
heavy drones (dark, with bars of light above and below the eye: three of
the eight, in the cyan, red and purple rooms) take five. When
you are hit, the screen flashes red. Holding fire shoots again every few
frames; the press that starts a game doesn't shoot.

## Why the 80-column screen

At 2 MHz the C128's VIC-II can't read memory, so the 40-column screen goes
blank; that is why games on the C128 mostly ran in C64 mode at 1 MHz. The
VDC has its own memory and works at any speed. Its drawbacks: no sprites,
and every byte goes through two registers (`$D600`/`$D601`), so drawing a
bitmap pixel by pixel is slow.

So VDC3D doesn't use the bitmap. It uses **character mode with redefined
characters**:
- the view is 80×20 characters, one ray per column;
- a wall column is drawn with characters that are empty, full, or a wall
  edge with 1 to 7 lines filled, so the vertical resolution is the full 160
  lines;
- there are four dither densities, each with a "seam" variant that draws a
  thin dark line where two blocks of wall meet;
- a **trim** runs along every wall: a raised line (a full line of the
  character, a blank one under it) at half the wall's half-height, above
  and below the horizon. Seen at an angle the lines converge towards the
  horizon, so the walls show their perspective even close up, where they
  would be flat colour. It takes 32 more characters (8 line positions × 4
  densities) and two more writes a column;
- **every character cell has its own colour** (the VDC's attributes), so the
  walls are coloured and grow darker with distance;
- enemies, explosions and the gun are drawn with **mosaic characters**: all
  256 combinations of 2×4 blocks, so a picture has 160×80 resolution and can
  be scaled to any size. A block is 4 pixels by 2 scan lines, about square
  on the screen.

The pictures are pre-scaled in Python to 13 sizes. They are drawn column by
column, only where they are nearer than the wall (a z-buffer of one value
per column).

**Animation without more pictures.** Each sprite cell's colour goes through
a palette page in RAM as it is drawn. Colours 0-15 stay what they are; the
pictures use the indices from 16 on for the parts that move, and the
program sets those few bytes every frame, or for each object as it draws
it:
- the drone's band has lights that run round it, and its antenna blinks;
- its eye is a dim cyan while it sleeps and red with a white heart once it
  is awake and hostile, so you can tell which ones are coming;
- an explosion grows (a size larger every two frames) and fades from
  white and yellow through red to grey smoke;
- the muzzle flash flickers, and a light runs down the title's logo.

The gun sways half a cell at a time while you walk (a second copy of it,
shifted by one block) and comes back to the middle when you stop.

**Pictures from elsewhere.** The drone and the explosion are drawn by code
in `gen.py`. A PNG in `art/` (`drone.png`, `explosion.png`) takes their place
at build time: the toolchain's [`img2mosaic.py`](../img2mosaic.py) turns it
into all 13 sizes, and `gen.py` maps its colours onto the animated ones (the
drone's light red becomes the eye, white its heart, yellow the antenna's
light, the cyans the band's lights in turn), so a new picture animates like
the old one. `scene.py OUT.png` shows it where it will be seen, before any
build. A good source has a strong silhouette, flat colours and a plain
background; a cell is 8 pixels by 8 lines, so detail smaller than that goes.
The loop with an image generator: `../comfygen.py` makes a batch,
`candidates.py` shows them as the game will, the chosen one is copied to
`art/drone.png`. What worked better was the generator as a sketchbook: the
heavy drone (`heavy()` in `gen.py`) is SDXL's seed 6 redrawn in code, in
the large areas one colour a cell can show. Three batches (SDXL with the pixel-art-xl LoRA) came out
on grey backdrops with a shadow, and with many small lights and panels;
the clearest, cleaned up (`shadow`, `smooth` and the screen's aspect in
`ART_OPTS`), was tried in the game and the drawn drone was liked better. The walls' attributes are the same in every row, so the
program sends one row and the VDC copies it down the other 19 by itself
(a block copy); the cells of the pictures are then rewritten on top.

Everything fits in the 16 KB of VDC memory of a stock C128 (the C128DCR has
64 KB):

| VDC address | contents |
|---|---|
| `$0000`, `$0800` | screen 0, attributes 0 |
| `$1000`, `$1800` | screen 1, attributes 1 |
| `$2000` | main character set: the 256 mosaic characters |
| `$3000` | alternate set: the wall characters (0-127), the HUD font (128-192, copied from the ROM font at start), the trim (224-255) |

A frame is drawn into the screen that isn't shown, then shown from the next
VDC frame on, so the picture never tears.

The C128's second RAM bank is used too. The MMU shares the bottom 16 KB
(variables and all the code) between the two banks; above that each bank
has its own copy of the tables and, at `$E000`, of the frame's buffers
(screen codes, attributes). So one frame can be drawn in one bank while the
frame before goes to the VDC from the other (the BLANK modes below).

## How fast, and the open question

Measured in x128 (VICE 3.7.1), frames per second in two places of the map,
for each way of sending the frame (F1 switches). The quiet view is walls
only; in the busy one drones are awake and close, so it varies as they
move:

| F1 mode | how the frame goes to the VDC | a quiet view | a busy view |
|---|---|---|---|
| RUNS | at once; three or more equal codes in a row are one VDC block fill; waits for "ready" before each write | 12 | 10 |
| WAIT | at once; one write per code, waiting for "ready" before each | 11 | 10 |
| NOWAIT | at once; without waiting | 15 | 12 |
| BLANK (the default) | in the vertical blank only, while the next frame is drawn; waits for "ready" before each write | 12-13 | 10-12 |
| BLANK+ | the same, but the screen codes go without waiting, one every 8 CPU cycles | 16 | 12-13 |

The CPU work for a frame is 43-56 ms there (rays, sprites, the game); the
trim costs about 3 ms of it. With a drone filling the view the rate falls
to about 8: its cells cost CPU work and one more VDC write each, for the
colour.

In the BLANK modes the frame rate moves in steps of a whole PAL frame
(20 ms), so a little more CPU work can cost a lot: with the trim, BLANK
first fell from 12-13 to 10, because the blanks that came while the CPU
projected the objects or moved the drones (5-7 ms with no call to `pump`)
were lost. `pump` is now called once per object there too, and BLANK is
back to 12-13.

Why the blank: while the VDC draws the visible rows it is busy reading its
own memory, and takes few bytes from the CPU; in the vertical blank
(7.2 ms of every 20 on a PAL machine) it is nearly free. In the BLANK
modes the program never waits for the VDC in the visible rows: `pump`,
called once per ray column, sends the finished frame a blank at a time and
then shows it, while the CPU draws the next one. The price is one more
frame between the joystick and the picture.

**The open question is the real VDC.** Nothing published gives real
timings, and x128's VDC is a rough model. Its source (`src/vdc/vdc-mem.c`)
shows two simplifications:
- after each memory access the VDC says "busy" for a fixed time: 43 µs
  while the visible rows are drawn, 4 µs in the vertical blank;
- a write made while it is busy is never lost.

So in x128 a write costs about 50 µs in the visible rows and about 10 µs
in the blank, and writing without waiting can't fail there. On a real C128
it does fail somewhere: NOWAIT is expected to lose bytes there (it is kept
to see it happen). Whether BLANK+ is safe - no waiting, but only in the
blank - is what `vdcbench` has to tell: its "256 writes not waiting in
blank, 8 cyc" line is exactly BLANK+'s pace.

`vdcbench.prg` (on `vdc3d.d71` and `vdc3d.d64`) measures it: run it on a real C128 and
compare with this table. It separates the visible rows from the vertical
blank, for the CPU's writes and for the VDC's own block copy and fill, and
it writes without waiting at fixed paces, reading the bytes back to count
the wrong ones. After the tests, SPACE shows the 80×50 mode (cells of 8×4
pixels, one colour each) as a colour test.

| `vdcbench` in x128 (VICE 3.7.1), CPU at 2 MHz | µs | |
|---|---|---|
| 1000 writes, waiting for ready | 19,685 | |
| 1000 writes, not waiting | 7,263 | 0 wrong |
| block fill of 1000 | 729 | |
| block copy of 1000 | 1,257 | |
| 1000 reads, waiting for ready | 18,853 | |
| 100 block fills of 10 | 4,994 | |
| writes, waiting, while status bit 5 = 0 (visible rows) | 12,692 | 256 bytes |
| writes, waiting, while status bit 5 = 1 (vertical blank) | 7,216 | 664 bytes |
| writes, waiting, visible rows, no refresh cycles (R36 = 0) | 12,702 | 256 bytes |
| block copy of 500, from the display start / the blank start | 643 / 643 | |
| block fill of 500, from the display start / the blank start | 423 / 393 | |
| 256 writes not waiting in the blank, one every 6 / 8 / 12 cycles | 838 / 1,103 / 1,642 | 0 wrong |
| 2000 writes not waiting, one every 18 / 32 cycles | 20,697 / 35,154 | 0 wrong |
| 1000 writes not waiting, one every 50 / 80 / 100 cycles | 26,882 / 42,377 / 52,702 | 0 wrong |

What others report about the real chip: a routine that pushed bytes to
the VDC without waiting worked in emulators and not on the machine (YTM,
the C128 port of Amaurote), and the cc65 VDC driver warns to test changes
on a real VDC, not only in VICE.

## Files

| file | what it is |
|---|---|
| `gen.py` | the map, ray tables, wall characters, sprite pictures (drone, explosion, gun), the title, HUD; writes `tables.s` and `tables.inc` |
| `engine.s` | the program (ca65): setup, rays, sprites, transfer to the VDC, input, the game |
| `ref.py` | the renderer in Python, step for step; `ref.py X Y ANGLE OUT.png` draws a pose |
| `sim.py` | runs the 6502 code in a simulator (py65) and compares the frame with `ref.py`: `sim.py --sweep 25` |
| `prof.py` | where the cycles go, by code label |
| `check.py` | the same comparison in a running x128: `check.py PORT X Y ANGLE OUT.png` compares the VDC screenshot pixel by pixel |
| `scene.py` | the sprites in the game, from `ref.py`: a drone close, at mid range, far, and an explosion (`scene.py OUT.png`) |
| `candidates.py` | pictures side by side as the drone, each next to its game views, to pick one (`candidates.py A.png B.png --out SHEET.png`) |
| `art/` | optional pictures that replace the drawn sprites (below) |
| `c128sim.py` | a small C128 for the tests: py65's 6502, the two RAM banks behind the MMU, the VDC (registers, 16 KB, block fill and copy as VICE does them, the vertical blank from the cycle count), joystick, keyboard and timers |
| `tests.py` | the tests (below) |
| `vdcbench.s` | the VDC benchmark (build: see `build.sh`) |
| `build.sh` | builds `vdc3d.prg` and `vdcbench.prg` |

Units: positions are 8.8 fixed point in map cells; angles go from 0 to 2047
for a full turn (0 = east, growing clockwise on the map); wall heights are
half-heights in scan lines, 0 to 80.

## Tests

```
./build.sh && python3 tests.py          (about 30 s, no emulator)
python3 tests.py --vice                 (also x128 on monitor port 6512)
python3 tests.py shoot death            (only the tests with these names)
```

| test | what it checks |
|---|---|
| `layout` | the memory map: code below `$4000` (the RAM both banks share), tables loaded by `$CFFF`, variables and frame buffers in place |
| `render` | the 6502 renderer against `ref.py`, 25 random poses, byte for byte |
| `startup` | the whole program from its first instruction in `c128sim.py`: bank 1 holds the tables, the VDC the 3D characters, the HUD font (copied from the ROM's) and the 256 mosaic characters |
| `mode_*` | F1 to each mode (BLANK, BLANK+, RUNS, WAIT, NOWAIT), three poses: the screen the VDC shows is exactly `ref.py`'s frame, codes and attributes; the character sets are untouched |
| `modes_cycle` | F1 steps through the five modes in order, the picture right after each switch |
| `title` | the title's pictures cell by cell, the view turning, fire starting the game without a shot |
| `animation` | frame by frame against `ref.py`, in RUNS (the frame drawn is the frame shown): a drone waking up, its lights and eye; the explosion growing and fading; the muzzle flash; the gun swaying while walking and coming back to the middle |
| `clock` | TIME counts the seconds of play and stops at the end |
| `shoot` | three hits down a drone, the explosion burns out, ammo and HUD count it |
| `heavy` | a heavy drone takes five |
| `death_and_restart` | dying while firing; fire still held doesn't restart, let go and pressed it does |
| `station_clear` | the last drone down: state and message; its explosion still burns out |
| `walls` | walking and turning into walls: the player never comes nearer than its radius |
| `--vice` | x128 started on port 6512: three poses in BLANK, BLANK+ and RUNS, the VDC screenshot against `ref.py`, pixel by pixel |

`c128sim.py` runs the program as it is (from `start`, through the MMU's bank
switching and the BLANK pump) but its VDC is always ready: like x128 it
can't tell how fast the real chip is, only whether every byte goes where it
should. Two bugs the tests found on their first run: the last drone down
showed a garbage message (the message number was overwritten before the
call), and the press that starts a new game fired a shot.

Writing `$80` to `$033C` makes the program ignore the keyboard and joystick
(so a window that has the focus can't move the player during a check); `$80`
plus the joystick bits (16 = fire) plays from the monitor.
