# VDC3D — a first-person shooter on the Commodore 128's 80-column screen

A first-person 3D game for the Commodore 128 in the style of the early-90s
shooters. It runs on the 80-column VDC screen with the CPU at 2 MHz. The
setting is a derelict orbital station; maintenance drones have turned
hostile, and you clear the station of them. It is a prototype for finding
the machine's limits: one level, one kind of enemy.

```
x128 -autostart vdc3d.prg        (look at the 80-column window)
```

| key | action |
|---|---|
| W/S, joystick up/down | move |
| A/D, joystick left/right | turn |
| Q/E | strafe |
| SPACE, fire button | shoot |
| F1 | how frames go to the VDC (see below) |

The top HUD row shows health, ammo and the drones left. The row below shows
frames per second, and how long the CPU work and the VDC took, in
microseconds. The drones wake up when you come within 6 cells, come at you
and fire; the closer they are, the more often they hit. Three hits destroy a
drone. When you are hit, the screen flashes red.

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
- **every character cell has its own colour** (the VDC's attributes), so the
  walls are coloured and grow darker with distance;
- enemies, explosions and the gun are drawn with **mosaic characters**: all
  256 combinations of 2×4 blocks, so a picture has 160×80 resolution and can
  be scaled to any size. A block is 4 pixels by 2 scan lines, about square
  on the screen.

The pictures are pre-scaled in Python to 13 sizes. They are drawn column by
column, only where they are nearer than the wall (a z-buffer of one value
per column). The walls' attributes are the same in every row, so the
program sends one row and the VDC copies it down the other 19 by itself
(a block copy); the cells of the pictures are then rewritten on top.

Everything fits in the 16 KB of VDC memory of a stock C128 (the C128DCR has
64 KB):

| VDC address | contents |
|---|---|
| `$0000`, `$0800` | screen 0, attributes 0 |
| `$1000`, `$1800` | screen 1, attributes 1 |
| `$2000` | main character set: the 256 mosaic characters |
| `$3000` | alternate set: the wall characters (0-127), the HUD font (128-192, copied from the ROM font at start) |

A frame is drawn into the screen that isn't shown, then shown from the next
VDC frame on, so the picture never tears.

## How fast, and the open question

Measured in x128 (VICE 3.7.1):

| | CPU work | VDC | frames per second |
|---|---|---|---|
| walls only | 36-45 ms | 31 ms | 12 |
| walls, drones, gun, HUD | 50-60 ms | 35-58 ms | 8-11 |

F1 switches how the 1600 screen codes go to the VDC:
- **RUNS** (the default): three or more equal codes in a row are one VDC
  block fill, the rest single writes, waiting for the VDC before each;
- **WAIT**: one write per code, waiting for the VDC before each;
- **NOWAIT**: one write per code, without waiting. In x128 this is the
  fastest (15 fps with walls only) and nothing is lost, but the C128
  manual says to wait.

**The open question is the real VDC.** In x128, after each byte the VDC
says "busy" for about 20 µs, but block fills and copies run at about 1 µs
a byte. Nothing published gives real timings. `vdcbench.prg` measures it:
run it on a real C128 and compare.

| `vdcbench` in x128, 1000 bytes, 2 MHz | µs |
|---|---|
| write, waiting for ready | 19,690 |
| write, not waiting (0 bytes wrong when read back) | 7,265 |
| block fill | 730 |
| block copy | 1,261 |
| read, waiting for ready | 18,448 |
| 100 block fills of 10 bytes | 6,460 |

## Files

| file | what it is |
|---|---|
| `gen.py` | the map, ray tables, wall characters, sprite pictures (drone, explosion, gun), HUD; writes `tables.s` and `tables.inc` |
| `engine.s` | the program (ca65): setup, rays, sprites, transfer to the VDC, input, the game |
| `ref.py` | the renderer in Python, step for step; `ref.py X Y ANGLE OUT.png` draws a pose |
| `sim.py` | runs the 6502 code in a simulator (py65) and compares the frame with `ref.py`: `sim.py --sweep 25` |
| `prof.py` | where the cycles go, by code label |
| `check.py` | the same comparison in a running x128: `check.py PORT X Y ANGLE OUT.png` compares the VDC screenshot pixel by pixel |
| `vdcbench.s` | the VDC benchmark (build: see `build.sh`) |
| `build.sh` | builds `vdc3d.prg` and `vdcbench.prg` |

Units: positions are 8.8 fixed point in map cells; angles go from 0 to 2047
for a full turn (0 = east, growing clockwise on the map); wall heights are
half-heights in scan lines, 0 to 80.

Testing goes in this order: `sim.py` (seconds, no emulator), then
`check.py` in x128. Writing `$80` to `$033C` makes the program ignore the
keyboard and joystick (so a window that has the focus can't move the
player during a check); `$80` plus the joystick bits (16 = fire) plays from
the monitor.
