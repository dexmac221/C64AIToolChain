# VDC3D — a first-person shooter on the Commodore 128's 80-column screen

A first-person 3D game for the Commodore 128 in the style of the early-90s
shooters. It runs on the 80-column VDC screen with the CPU at 2 MHz. The
setting is a derelict orbital station; maintenance drones have turned
hostile, and you clear the station of them. It is a prototype for finding
the machine's limits: one level, one kind of enemy.

<p align="center">
  <img src="vdc3d_demo.gif" alt="VDC3D: the title over the turning view, then a game - a drone shot down in the hall, a second one behind the pillars, a walk into the east wing" width="640">
</p>

The film is the program itself, with a bot on the joystick, in the C128
model the tests use (`film.py`, below): every frame the VDC shows, each for
as long as it took - about 11 a second, which is also what x128 measures in
this hall.

```
x128 -autostart vdc3d.prg        (look at the 80-column window)
```

On a real C128: `vdc3d.d71` (1571) or `vdc3d.d64` (1541) holds the game,
`vdcbench`, `vdcprobe` and `vdcgfx`; in 128 mode, with the 80-column monitor, `RUN"VDC3D"`. The
joystick goes in port 2.

| key | action |
|---|---|
| W/S, joystick up/down | move |
| A/D, joystick left/right | turn |
| Q/E | strafe |
| SPACE, fire button | shoot |
| F1 | how frames go to the VDC: RUNS, WAIT, NOWAIT, BLANK, BLANK+ (see below) |
| F3 | the floor: WIDE (tiles two cells wide), FINE (one cell), BOTH (wide, and the ceiling's too), OFF |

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
- the view is 80×20 characters, one wall height per column (from a ray, or
  from the two rays beside it: see below);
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

**A floor from the rays.** The floor has tiles: lines where the map's cells
meet, in perspective, that move rightly as you walk and turn. They cost no
geometry of their own. On its way to a wall a ray crosses those very lines
(that is how it steps through the map), and the distance of each crossing is
at hand; a point of the floor at that distance is seen as far below the
horizon as the foot of a wall there would be, so the wall's own tables give
its height. Each crossing becomes one character with a single line at the
right height, in the cell below the horizon where it falls: 16 characters
(8 line positions, solid and - for the lines far away - dotted). A line
across the view comes out whole, one piece a column; a line running away
from you comes out as steps. The lines have the colour of the wall behind
them in that column (a cell has one colour, and a column one attribute),
which reads as a floor that mirrors the walls. F3 chooses: tiles of two
cells (every other line: the default), of one cell, two cells with the same
lines on the ceiling, or none.

It is not free - see the numbers below: about 90 cycles a crossing (noting
it on the ray's way, two table lookups for its height, one character
written), and an open view has 150-300 of them with the wide tiles. Lines
more than 8 cells away are left out: they would all fall in the one row of
characters under the horizon, where a cell shows one line whatever comes.

**Half the rays.** A wall's edge is a straight line on the screen, and so
is a line of the floor. So a ray is cast for every other column only; when
two rays hit the same face of the same block, and crossed the same lines of
the floor on their way, the column between them needs no ray: its wall
height and the heights of its floor lines are the means of its neighbours'.
Where the two differ (a corner, another block, a line one ray crossed and
the other didn't) the column in the middle gets a ray of its own, so every
edge is where it was. A view needs 41 rays at least and 48 on average,
instead of 80; the mean is the ray's own height in 92 columns of 100 and one
line off (of 160) in nearly all the others. The renderer takes 12% fewer
cycles without the floor, and the floor's lines cost less too: in x128 a
frame takes 6 to 10 ms less. `ref.py` does the same, so the two still agree
byte for byte.

**The shot lights the room.** For the two frames of the muzzle flash every
wall nearer than about nine cells has the shade one step brighter (its
attribute and its dither come from the table for a nearer wall), and the
floor's lines with it.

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
| `$3000` | alternate set: the wall characters (0-127), the HUD font (128-192, copied from the ROM font at start), the floor's lines (193-208), the trim (224-255) |

A frame is drawn into the screen that isn't shown, then shown from the next
VDC frame on, so the picture never tears.

The C128's second RAM bank is used too. The MMU shares the bottom 16 KB
(variables and all the code) between the two banks; above that each bank
has its own copy of the tables and, at `$E000`, of the frame's buffers
(screen codes, attributes). So one frame can be drawn in one bank while the
frame before goes to the VDC from the other (the BLANK modes below).

Two tables are not in the file: the program makes them when it starts, in
the low RAM the system no longer needs (`$0700-$19FF`, seen by both banks).
They are the quarter squares for the multiplications (2 KB, each from the
one before: `SQ1[i+1] = SQ1[i] + (i+1)/2`) and the half-heights for every
distance up to 12 cells (2.75 KB, the floor's lines look their height up
there without shifting the distance first). Next to them is a page for the
floor's lines along the last two rays.

## How fast, and the open question

Measured in x128 (VICE 3.7.1), frames per second in two places of the map,
for each way of sending the frame (F1 switches), without the floor and with
the wide tiles (F3; the default). The quiet view is walls only; in the busy
one drones are awake and close, so it varies as they move:

| F1 mode | how the frame goes to the VDC | quiet, no floor | quiet, floor | busy, no floor | busy, floor |
|---|---|---|---|---|---|
| RUNS | at once; three or more equal codes in a row are one VDC block fill; waits for "ready" before each write | 12 | 10 | 10 | 9 |
| WAIT | at once; one write per code, waiting for "ready" before each | 11 | 10 | 10 | 9 |
| NOWAIT | at once; without waiting | 14 | 12-13 | 12-13 | 11 |
| BLANK (the default) | in the vertical blank only, while the next frame is drawn; waits for "ready" before each write | 12-13 | 11-12 | 12-13 | 11 |
| BLANK+ | the same, but the screen codes go without waiting, one every 8 CPU cycles | 15-16 | 13 | 14 | 11-12 |

The floor in five views with walls only: the CPU's work for a frame (rays,
sprites, the game), then the frames per second in BLANK and in BLANK+:

| the view from (x y angle) | no floor | WIDE | FINE | BOTH |
|---|---|---|---|---|
| 11.5 15.5 0 | 45 ms: 12-13, 15-16 | 58 ms: 11, 13 | 69 ms: 10, 11-12 | 63 ms: 11, 12 |
| 4.5 6.5 300 | 41 ms: 12-13, 16-17 | 47 ms: 12-13, 15 | 51 ms: 12-13, 14-15 | 50 ms: 12, 14-15 |
| 26.5 20.5 520 | 46 ms: 12-13, 15-16 | 61 ms: 11, 12-13 | 72 ms: 10, 11 | 66 ms: 10-11, 11-12 |
| 15.5 23.0 1536 (the most open) | 52 ms: 12, 13-14 | 70 ms: 10, 11-12 | 81 ms: 9, 10 | 75 ms: 9-10, 10-11 |
| 13.0 28.0 30 | 43 ms: 12-13, 16-17 | 55 ms: 12-13, 13-14 | 63 ms: 10-11, 12 | 59 ms: 11-12, 13 |

So the wide tiles cost 7 to 17 ms a frame, a frame a second or two; the
trim costs about 3 ms. With a drone filling the view the rate falls to
about 8: its cells cost CPU work and one more VDC write each, for the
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
called once per column, sends the finished frame a blank at a time and then
shows it, while the CPU draws the next one. The price is one more frame
between the joystick and the picture.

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

**On a real C128 (2026-12-11).** Through an MCE2HDMI converter, only
RUNS draws a right picture; WAIT, NOWAIT, BLANK and BLANK+ put wrong
characters on the screen. RUNS without the floor runs at 10 fps (x128:
12-13). NOWAIT and BLANK+ don't wait, so that was expected; WAIT and BLANK
do wait for "ready" before every byte, but look at it again 12-13 cycles
(about 6 µs) after a write, where RUNS's single writes leave about 26
cycles. So the guess is that right after a write the real chip's ready
bit can't be trusted yet. `vdcprobe` is the test for it:

- status bit 7, read every 8 cycles for 280 µs after one access: a write
  to R31 in the display rows and in the blank, a register select, a write
  to R18, a read of R31;
- 70 reads of `$D600` against 70 reads of RAM: is the CPU slowed for the
  VDC?
- 1024 writes waiting for ready, with 6.5 to 22.5 µs from a write to the
  next look at ready, then with R31 selected again before every byte (as
  the KERNAL does), then at 1 MHz; each read back byte by byte, the slow
  way, counting the wrong ones and showing the first;
- a control written the slow way, which must have no wrong byte.

Everything it shows is written slowly, after the measurements. In x128
the traces show VICE's model (about 44 µs busy after a write in the
display rows, 4 µs in the blank, nothing after a register select) and no
byte is ever wrong.

`vdcgfx` asks the same question in a way the eye can read, and keeps
asking. Ten rows of the screen hold the same stripes, which move one
column a pass. Each pass every row is written again in its own way, then
read back slowly:

- the control, the address set for every byte;
- waiting for ready with 13 (WAIT), 15, 17, 21, 25 (RUNS) and 45
  (STARWAKE) cycles from a write to the next look at ready;
- the KERNAL's way, R31 selected before every byte;
- no waiting, a byte every 13 cycles (NOWAIT) and every 64.

A way the chip can't keep up with breaks its stripes, and its counts (this
pass, all passes, passes with a wrong byte) grow. In x128 it does about
1.5 passes a second and every row stays at 0.

**What the real C128 said (2026-12-12, 271 passes, VDC version 1, that is
an 8563 R8 or R9; x128 says 2).** Every way that waits for ready, from 13
cycles up and the KERNAL's, wrote all 21,680 bytes right. Both ways
that don't wait lost bytes: a byte every 13 cycles, 6464 wrong, in 182 of
the 271 passes; even a byte every 64 cycles (32 µs), 6608 wrong in 204.
The clean passes are about the share of the frame that is vertical blank,
so in the blank the chip takes a byte every 6.5 µs, and in the display
rows it can't take one every 32 µs. So the guess above was wrong: the
ready bit can be trusted 13 cycles after a write, and nothing that doesn't
wait can write in the display rows. VDC3D tried again the same day, from
the Sidekick, agrees: WAIT, BLANK and RUNS draw a right picture, NOWAIT
and BLANK+ (the two that don't wait) garble it. BLANK+ sends a byte every
8 cycles in the blank, where vdcgfx shows that one every 13 is fine; a
slower BLANK+ (`PFNOPS`) is the next thing to try.

## Files

| file | what it is |
|---|---|
| `gen.py` | the map, ray tables, wall characters, sprite pictures (drone, explosion, gun), the title, HUD; writes `tables.s` and `tables.inc` |
| `engine.s` | the program (ca65): setup, rays, sprites, transfer to the VDC, input, the game |
| `ref.py` | the renderer in Python, step for step; `ref.py X Y ANGLE OUT.png [FLOOR]` draws a pose (FLOOR 0-3: off, wide, fine, with the ceiling) |
| `sim.py` | runs the 6502 code in a simulator (py65) and compares the frame with `ref.py`: `sim.py --sweep 25 [FLOOR]` |
| `prof.py` | where the cycles go, by code label |
| `check.py` | the same comparison in a running x128: `check.py PORT X Y ANGLE OUT.png` compares the VDC screenshot pixel by pixel |
| `scene.py` | the sprites in the game, from `ref.py`: a drone close, at mid range, far, and an explosion (`scene.py OUT.png`) |
| `candidates.py` | pictures side by side as the drone, each next to its game views, to pick one (`candidates.py A.png B.png --out SHEET.png`) |
| `art/` | optional pictures that replace the drawn sprites (below) |
| `c128sim.py` | a small C128 for the tests: py65's 6502, the two RAM banks behind the MMU, the VDC (registers, 16 KB, block fill and copy as VICE does them, the vertical blank from the cycle count), joystick, keyboard and timers |
| `tests.py` | the tests (below) |
| `film.py` | the GIF above, without an emulator: the program in `c128sim.py`, a bot on the joystick that turns to the drones, fires and walks from point to point, the VDC's screen drawn as `ref.py` draws it (`film.py OUT.gif`) |
| `vdcbench.s` | the VDC benchmark (build: see `build.sh`) |
| `vdcprobe.s` | what the VDC's ready bit does after each access, and which polled writes go wrong |
| `vdcgfx.s` | ten striped rows, each rewritten every pass its own way and read back: which ways of writing the real VDC keeps up with, live |
| `build.sh` | builds `vdc3d.prg`, `vdcbench.prg`, `vdcprobe.prg`, `vdcgfx.prg` and the disks |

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
| `render` | the 6502 renderer against `ref.py`, 25 random poses, byte for byte (rays, the columns between them, seams, trim) |
| `floor_render` | the same for each floor (none, wide, fine, with the ceiling), 15 poses each, and the cycles each costs |
| `startup` | the whole program from its first instruction in `c128sim.py`: bank 1 holds the tables, the VDC the 3D characters, the HUD font (copied from the ROM's), the floor's and the 256 mosaic characters; the tables made at the start (quarter squares, the floor's half-heights) are right |
| `mode_*` | F1 to each mode (BLANK, BLANK+, RUNS, WAIT, NOWAIT), three poses: the screen the VDC shows is exactly `ref.py`'s frame, codes and attributes; the character sets are untouched |
| `modes_cycle` | F1 steps through the five modes in order, the picture right after each switch |
| `title` | the title's pictures cell by cell, the view turning, fire starting the game without a shot |
| `animation` | frame by frame against `ref.py`, in RUNS (the frame drawn is the frame shown): a drone waking up, its lights and eye; the explosion growing and fading; the muzzle flash; the gun swaying while walking and coming back to the middle |
| `clock` | TIME counts the seconds of play and stops at the end |
| `shoot` | three hits down a drone, the explosion burns out, ammo and HUD count it |
| `heavy` | a heavy drone takes five |
| `death_and_restart` | dying while firing; fire still held doesn't restart, let go and pressed it does |
| `station_clear` | the last drone down: state and message; its explosion still burns out |
| `floor` | F3 steps through the floors; in each the VDC shows `ref.py`'s frame and the HUD its name; the same through `$033D` |
| `flash_light` | a shot: the walls a shade brighter for the flash's two frames, then as before; one round gone |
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
plus the joystick bits (16 = fire) plays from the monitor. Writing 1-4 to
`$033D` sets the floor (OFF, WIDE, FINE, BOTH), as F3 would.
