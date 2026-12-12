# VDCWIRE — wireframe ships on the C128's VDC

![VDCWIRE in x128: five ships, the HUD below the view](vdcwire.png)

<img src="vdcwire_demo.gif" alt="VDCWIRE running: one ship, then three, then five, with the HUD's rates" width="640">

The film above is the program itself in the C128 model the tests use
(`film.py`): one ship, then three, then five, each frame shown for as long
as it took there. The model's VDC is always ready, so the rates are its
own, not the real chip's.

A feasibility test for an Elite-style space game in the C128's 80-column
mode: 3D ships drawn as lines with hidden lines removed, on the VDC's
640×200 bitmap, with the CPU at 2 MHz. The ships are original designs: a
kite-shaped fighter, a needle interceptor, a boxy hauler with two engine
ports, a rock, and an octagonal station with a docking slot.

It answers one question before a game is built on it: how many ships, how
big, at how many frames a second.

## Running it

| Where | What |
|---|---|
| A real C128 with a **Kung Fu Flash** | pick `vdcwire64.prg`. A C128 with a C64 cartridge starts in C64 mode; this build runs there (the VDC and the 2 MHz are still available in C64 mode) and sets up all the VDC registers itself. |
| A real C128 from disk (1541/1571, SD2IEC) | `vdcwire.d64`, in C128 mode: `RUN"VDCWIRE"` |
| VICE, C128 mode | `x128 -autostart vdcwire.prg` |
| VICE, C64 mode | `x128 -go64 -autostart vdcwire64.prg` |

The picture is on the 80-column (RGBI) output; the 40-column screen is
switched off.

`vdcwire.d64` also holds `vdcbench` from [../vdc3d](../vdc3d), the VDC
timing test (C128 mode only).

Keys:
- `1`–`5`: the number of ships. It starts with 3.
- `F1`: how frames go to the VDC. `BLANK` (the default) sends only during
  the VDC's vertical blank, while the next frame is drawn. `WAIT` sends at
  once.
- `F3`: hidden lines on or off.
- `SPACE`: pause.

The HUD under the view shows frames a second, the settings, and the queue's
entries a frame (`BYTES`). The second line gives the average time a frame
spends in each phase, in microseconds (CIA ticks):
- `DRAW`: the scene, the ships, the lines, the stars;
- `DIFF`: comparing the new frame with the one on show and queueing the
  changes;
- `SEND`: writing to the VDC;
- `WAIT`: waiting for the previous frame's queue to go out.

A value of 65535 means "more than that". `FULL` means a frame's changes
overflowed the queue, and the rest went to the VDC directly.

## How it works

**The bitmap in RAM.** Lines are drawn into RAM, not into the VDC, whose
memory can only be reached one byte at a time through a register. The RAM
bitmap is column-major: page `$80+c` holds 8-pixel column `c`. Rows 0–127
of the view sit at offsets 0–127 for one frame and at 128–255 for the
next, so a line steps a row with `INY` and both frames fit in 20 KB
(`$8000-$CFFF`). The view is 640×128; the HUD uses the bitmap's last 72
rows.

**Only the changes go to the VDC.** Each ship's screen box (now or a frame
ago) goes through a "chain": 80 unrolled pieces of code, one per column,
that compare the new frame with the old one at a row. A byte that is empty
in both costs 13 cycles. A changed byte goes to a queue of (column, byte)
entries, with a marker for each new row. The old frame is cleared on the
way and becomes the next frame's canvas. Stars are single bytes and skip
the chain.

**Sending.** In `BLANK` mode, `pump` is called all through the drawing. It
sends queue entries while the VDC is in its vertical blank, when VICE (and,
by all accounts, the real chip) takes bytes quickly. It sets the VDC
address only where the bytes stop following each other.

**The 3D.**
- Each ship's matrix comes from three angles. The vertices are turned with
  quarter-square products, `m·v = T(m+v) − T(v−m)`, whose table reads have
  the matrix entries patched into their addresses.
- Hidden lines are removed by the faces' normals. The camera's direction is
  turned into the model's space once a ship, so each face then needs three
  products.
- Only the vertices of edges to be drawn are projected, through a
  reciprocal table.
- Edges that cross the view's border are clipped by halving them.

**Lines.** Bresenham in three loops, each unrolled by the pixel's bit
position, with rows stepping up or down:
- shallow lines collect a byte's pixels and write it once;
- steep x-major lines and y-major lines plot one pixel at a time.

**Two builds, one source.** `main.s` assembles as a C128-mode program at
`$1C01`, or with `-D C64` as a C64-mode one at `$0801`. Only the start-up
differs. The C64-mode build:
- copies the C128 KERNAL's VDC register table ($E2F8 in ROM 318020-05);
- detects PAL by the raster;
- reads the font from the character ROM through `$01` instead of the MMU.

## Measurements

The program in `c128sim.py` (CPU cycles a frame, the VDC always ready):

| Ships | Cycles a frame | At 2 MHz |
|---|---|---|
| 1 | 80,000 | 40 ms |
| 2 | 136,000 | 68 ms |
| 3 | 206,000 | 103 ms |
| 4 | 319,000 | 160 ms |
| 5 | 396,000 | 198 ms |

In x128 (VICE 3.7.1, its VDC timing model), `BLANK` mode, from the HUD:

| Ships | FPS | DRAW | DIFF | SEND | WAIT |
|---|---|---|---|---|---|
| 1 | 27 | 21,565 | 7,867 | 5,856 | 1,041 |
| 3 | 7 | >65,535 | 39,802 | 30,880 | 5,068 |
| 5 | 5 | >65,535 | 49,477 | 37,556 | 2,610 |

The rates move with the ships' sizes on the screen; the 3-ship figure had
the fighter close and large.

Where the time goes with 5 ships (sim profile):
- the vertices, about 100,000 cycles;
- the lines, about 95,000;
- sending, about 60,000 (mostly CPU: an isolated byte needs its address
  written first);
- the chain, about 47,000;
- queueing, about 33,000.

A frame's changes are 200–900 queue entries.

**Still to measure: the real C128.** VICE's VDC model is approximate (see
the notes in [../vdc3d/README.md](../vdc3d/README.md)). The numbers to note
from the HUD are FPS, DRAW, DIFF, SEND, WAIT and BYTES, with 1, 3 and 5
ships, in both `F1` modes. Also worth noting: any garbage left on the
screen, which would mean the real VDC loses writes.

## Files

| File | What |
|---|---|
| `main.s` | the program, both builds |
| `gen.py` | the ship models (convex hulls of point sets, normals, decals), the tables, the scene → `tables.s`, `tables.inc` |
| `ref.py` | the same integer arithmetic in Python; `ref.py OUT.png N` draws frame N |
| `c128sim.py` | a C128 for the tests (py65, the MMU, the VDC, the CIAs, the character ROM) |
| `film.py` | the GIF above: the program in `c128sim.py`, a frame taken each time the previous one has gone out to the VDC (`film.py OUT.gif`) |
| `tests.py` | the 6502's VDC bitmap against `ref.py`, byte for byte, over many frames (`--cycles` for the table above) |
| `build.sh` | tables, both programs, `vdcwire.d64` |
| `vdcwire.cfg`, `vdcwire64.cfg` | the memory maps of the two builds |
