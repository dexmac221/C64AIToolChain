# Christmas demos

## 2026: a tree, falling snow and a carol medley

![Christmas 2026 demo](xmas2026.gif)

*The English version in VICE. The GIF has 10 frames a second; the demo runs at 50.
A 3x copy without the border, for sharing: [xmas2026_large.gif](xmas2026_large.gif).
The Italian version: [xmas2026_it.gif](xmas2026_it.gif), [3x copy](xmas2026_it_large.gif).*

A Christmas card for a real Commodore 64, written by Claude (Opus 5.5) in
Claude Code on 2026-12-03, first for a video on an SX-64:

- **a multicolour bitmap** drawn by a program (`xmasgen.py`): the tree in
  five tiers lit by the moon, garlands of lights, baubles, presents, a
  snowy village with lit windows, a starry sky and a gold title;
- **lights that twinkle** by colour RAM alone, in three moods that take
  turns (random twinkle, a rainbow chase along the garlands, red and
  yellow blinking), a star that breathes and flashes, stars and windows
  that come and go, a glint running along the title;
- **falling snow** in three depths from the eight hardware sprites, each
  one a "lane" reused four times down the screen;
- **a big scroll text** in the two bottom rows, colour bands drifting
  through it;
- **music**: "Jingle Bells" and "We Wish You a Merry Christmas" (both
  traditional) as a three-voice SID medley in G, with sleigh bells, a
  90-second loop;
- a fade-in from black.

Two versions, the same demo: **Italian** (`xmas.prg`, `xmas.d64`, title
"BUON NATALE") and **English** (`xmas_en.prg`, `xmas_en.d64`, title
"MERRY CHRISTMAS"). Neither scroll text names a particular machine, so
both can go to any C64, any emulator, any feed.

### On the real machine

Each disk image holds one file. On a C64 or an SX-64 (drive 8):

    LOAD"XMAS",8
    RUN

It is 17 KB: about 40 seconds with a stock drive, much less with a fast
loader. RUN/STOP-RESTORE does nothing; switch off to leave.

Written to be safe on real hardware: nothing depends on cycle-exact
raster timing (the snow's sprites are moved 41 lines before they are
needed, and the one mid-screen register write lands on a line that is
all black), no SID filter (6581 filters vary from chip to chip), PAL with
the music slowed to the right tempo on NTSC machines.

### Build and run

    ./build_xmas.sh        # both versions ("it" or "en" for one only)
    ./run_xmas.sh          # VICE, Italian, with sound
    ./run_xmas.sh en       # English ("nosound" for silence)

Needs cc65, Python 3 (Pillow only for `xmasgen.py --preview DIR`) and, for
the disk image, VICE's `c1541`.

**The scroll text and the title** are `TEXTS` and `TITLES` at the top of
`xmasgen.py`, one entry per language (`--lang it|en`): upper case, digits
and `. , ! ? ' - : * + ( ) / &`, `#` for a heart. A title of up to 12
letters gets dots two fat pixels wide; a longer one is drawn condensed so
it still fits the 38 visible columns. Rebuild after changing them.

| file | what |
|---|---|
| `xmasgen.py` | the picture, the lights' cells, the snowflakes, the font, the scroll text, the fade tables; `--lang it\|en`; `--preview DIR` renders the scene |
| `xmas_music.py` | the medley, as patterns for the driver |
| `xmas.s` | the demo: unpacking, fade-in, snow multiplexer, scroll text, twinkling |
| `xmas_sound.s` | the SID driver (FULGOR's, without sound effects) |
| `xmas_shift.s` | generated: the scroll text's unrolled one-cell step |

### Fitting in a frame

Every frame the main loop computes the snow for the next one (32
flake-sprite positions, 24 of them as raster events) and has to be done
before the next frame interrupt. On a PAL machine a frame is 19,656
cycles, and about half of it is not the main loop's: the event
interrupts, the music, the sprites' and the bitmap's DMA. The jobs are
spread over four frames by `frame & 3`:

| frame & 3 | besides the snow |
|---|---|
| 1 | the scroll text's cell step (585 bytes moved, ~4,700 cycles), nothing else |
| 2 | the title glint, part of the flakes' sway; the music's bar starts |
| 3 | the scroll text's colours, part of the sway |
| 0 | the title glint, the star, the light chase, part of the sway |

The fine scroll follows the frame count, so the cell step always lands
on its own frame, and the tune starts one frame late so that no row of
the music starts on it either. The snow's events are written with
absolute stores (their high bytes patched once a frame), the flakes' x
with the sway is cached and refreshed half at a time, events within the
same 16 lines share one interrupt, and the title glint rewrites only the
columns it passes. The fade-in works in steps of an eighth of the
screen, 18 a level, about three seconds in all.

Telemetry: `$0350` (two bytes) counts frames in which the snow could not
move (the main loop late). The first version of 2026-12-03 missed about
one frame in three without anyone noticing at once (the snow and the
text stuttered); after the rework it stays at 0, measured from power-on
over 110 seconds (more than a whole loop of the music) in both versions.
On NTSC (fewer cycles a frame, the music skipping a tick in six) it has
not been measured.

## 2025: an image in characters, with snow

![Christmas Demo 2025](christmas.gif)

A festive Commodore 64 demo featuring:
- **High-Quality Image Rendering**: Uses an improved Python converter with LAB color space matching and Floyd-Steinberg dithering to display images using standard C64 characters.
- **SID Music**: Plays a simplified "Jingle Bells" melody using the SID chip (Pulse wave).
- **Snow Animation**: Procedural snow effect falling over the image.

### How it works

1. **Image Conversion**: 
   The `image_improved.py` script converts a PNG image into C64 character data (`charmap.h`), screen map (`img.h`), and color data (`clrs.h`). It uses advanced dithering to simulate more colors than the C64's fixed 16-color palette allows.

2. **Display Engine**:
   The C program (`main.c`) loads these headers and writes them to Screen RAM ($0400) and Color RAM ($D800).

3. **Snow Effect**:
   A custom "snow" character (asterisk/star shape) is animated by saving/restoring the underlying image data as the snow flakes move down the screen.

### Usage

#### Build and run
```bash
make
./run_vice.sh
```

#### Change the image
You can use your own image (PNG format recommended):

```bash
# Convert new image (with preview)
python3 image_improved.py my_image.png --preview

# Rebuild
make clean && make
./run_vice.sh
```

### Image Converter Options
The converter supports various options to tune the output:

```bash
python3 image_improved.py image.png --threshold 100   # Adjust brightness threshold
python3 image_improved.py image.png --invert          # Invert pattern
python3 image_improved.py image.png --no-dither       # Disable dithering
```
