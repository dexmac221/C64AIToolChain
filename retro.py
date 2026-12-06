#!/usr/bin/env python3
"""
retro.py - retropixels inside the toolchain: any picture into C64 sprites
or a C64 bitmap, with the toolchain's subject masking in front and its
formats behind.

retropixels (Michel de Bree, MIT; archived in 2026, the npm package still
works) converts with a perceptual colour space (XYZ by default), Bayer
dithering and the usual C64 palettes, and picks the colours itself: for
sprites the two shared ones ($D025, $D026) and each sprite's own, for
bitmaps every cell's. It is installed in tools/retropixels:

    (cd tools/retropixels && npm install)

    ./retro.py sprite wasp.png --name WASP1 --ascii /tmp/wasp.txt --preview /tmp/wasp.png
    ./retro.py sprite sheet.png --grid 4x2 --dither none --ascii /tmp/all.txt
    ./retro.py bitmap title.png --out title.kla --preview /tmp/title.png
    ./retro.py bitmap title.png --keep-bg --prg /tmp/title.prg      (x64sc /tmp/title.prg)
    ./retro.py bitmap logo.png --hires --out logo.art

In front: the subject is masked as img2mosaic.py does (transparency, else
the corners' colour flooded in from the edges; --shadow drops the backdrop's
shadow too), cropped and put on black, because retropixels takes a picture
as it is and an image generator's grey backdrop would become the sprites'
background colour. Behind, for sprites: the SpritePad file read into the
ASCII rows the games' assetgen.py eat -

    ' '  transparent      '.'  bit pair 01 -> $D025
    '#'  bit pair 10 -> the sprite's own colour ($D027+n)
    '+'  bit pair 11 -> $D026

(hires: '#' set, ' ' clear) - with the colours it chose. A game that
has fixed its shared colours must take them from here or keep img2sprite.py,
which fits to given ones: retropixels can't be told which to use.
"""

import argparse
import os
import subprocess
import sys
import tempfile

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from img2mosaic import subject  # noqa: E402
from img2sprite import C64_NAMES  # noqa: E402

TOOL = os.path.join(HERE, "tools", "retropixels", "node_modules", ".bin", "retropixels")
INK = {0: " ", 1: ".", 2: "#", 3: "+"}


def retropixels(args):
    if not os.path.exists(TOOL):
        sys.exit("retropixels is not installed: (cd tools/retropixels && npm install)")
    r = subprocess.run([TOOL] + args, capture_output=True, text=True)
    if r.returncode != 0:
        err = r.stderr.strip() or r.stdout.strip()
        if "Index at" in err and "undefined" in err:
            sys.exit("retropixels 0.9.11 fails on a picture of fewer than three colours (a bug "
                     "in its colour maps; the project is archived): use img2sprite.py for it")
        raise RuntimeError(f"retropixels {' '.join(args)}: {err.splitlines()[0]}")


def prepare(src, out, bg=None, bg_tol=48, shadow=None, pad=0):
    """The subject alone on black, as a PNG for retropixels."""
    rgb, mask = subject(src, bg=bg, bg_tol=bg_tol, shadow=shadow, pad=pad)
    img = Image.new("RGB", rgb.size)
    img.paste(rgb, mask=mask)
    img.save(out)


def options(a, mode):
    opts = ["-m", mode, "-d", a.dither, "-r", str(a.radius), "-p", a.palette,
            "-c", a.colorspace, "-s", a.scale, "--overwrite"]
    if a.hires:
        opts.append("-h")
    if a.nomaps:
        opts.append("--nomaps")
    return opts


# A Koala viewer: BASIC stub, copy the screen and colour RAM into place,
# VIC bank 1 (bitmap $6000, screen $5C00), multicolour bitmap on; a key
# resets the machine. The Koala data goes at $6000, where it was drawn.
VIEWER = """
        .segment "LOADADDR"
        .word $0801
        .segment "CODE"
        .org $0801
view:   .word @next, 10
        .byte $9e, "2061", 0
@next:  .word 0
        ldx #0
@copy:  .repeat 4, k
        lda $7f40 + k*250,x
        sta $5c00 + k*250,x
        lda $8328 + k*250,x
        sta $d800 + k*250,x
        .endrepeat
        inx
        cpx #250
        bne @copy
        lda $8710
        sta $d020
        sta $d021
        lda $dd00
        and #$fc
        ora #$02
        sta $dd00
        lda #$78
        sta $d018
        lda #$3b
        sta $d011
        lda #$18
        sta $d016
@wait:  jsr $ffe4
        beq @wait
        jmp $fce2
        .res $6000 - *
        .incbin "PIC", 2
"""
VIEWER_CFG = """MEMORY { LA: file = %O, start = $07FF, size = 2;
         MAIN: file = %O, start = $0801, size = $8000; }
SEGMENTS { LOADADDR: load = LA; CODE: load = MAIN; }
"""


def koala_prg(kla, prg):
    """A Koala picture -> a C64 program that shows it (ca65 and ld65)."""
    with tempfile.TemporaryDirectory() as tmp:
        src, cfg, obj = (os.path.join(tmp, n) for n in ("v.s", "v.cfg", "v.o"))
        for path, text in ((src, VIEWER.replace("PIC", os.path.abspath(kla))),
                           (cfg, VIEWER_CFG)):
            with open(path, "w") as f:
                f.write(text)
        for cmd in (["ca65", "-o", obj, src], ["ld65", "-C", cfg, "-o", prg, obj]):
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(r.stderr)


def read_spd(path, hires):
    """A retropixels SpritePad file -> background, $D025, $D026 and the
    sprites: (rows of bit pairs or bits, own colour, multicolour?)."""
    with open(path, "rb") as f:
        data = f.read()
    bg, mc1, mc2 = data[0], data[1], data[2]
    sprites = []
    for off in range(3, len(data) - 63, 64):
        raw, info = data[off:off + 63], data[off + 63]
        multi = bool(info & 0x80)
        rows = []
        for y in range(21):
            bits = raw[y * 3] << 16 | raw[y * 3 + 1] << 8 | raw[y * 3 + 2]
            if multi:
                rows.append([bits >> (22 - 2 * x) & 3 for x in range(12)])
            else:
                rows.append([bits >> (23 - x) & 1 for x in range(24)])
        sprites.append((rows, info & 15, multi))
    return bg, mc1, mc2, sprites


def ascii_rows(rows, multi):
    if multi:
        return ["".join(INK[v] for v in r) for r in rows]
    return ["".join("#" if v else " " for v in r) for r in rows]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["sprite", "bitmap"])
    ap.add_argument("image")
    ap.add_argument("--grid", default="1x1", help="sprites: COLSxROWS of the sheet")
    ap.add_argument("--name", default="SPRITE", help="sprites: the name (numbered if several)")
    ap.add_argument("--ascii", help="sprites: write the ASCII rows (assetgen.py style)")
    ap.add_argument("--spd", help="sprites: keep the SpritePad file")
    ap.add_argument("--out", help="bitmap: the Koala (.kla) or Art Studio (--hires) file")
    ap.add_argument("--prg", help="bitmap: a C64 program that shows it (multicolour)")
    ap.add_argument("--preview", help="a PNG of how the C64 shows it, magnified")
    ap.add_argument("--zoom", type=int, default=8)
    ap.add_argument("--hires", action="store_true")
    ap.add_argument("--nomaps", action="store_true", help="one colour per sprite / attribute")
    ap.add_argument("--dither", default="bayer4x4",
                    choices=["none", "bayer2x2", "bayer4x4", "bayer8x8"])
    ap.add_argument("--radius", type=int, default=32, help="dither strength 0-64")
    ap.add_argument("--palette", default="colodore",
                    choices=["PALette", "colodore", "pepto", "deekay"])
    ap.add_argument("--colorspace", default="xyz", choices=["xyz", "yuv", "rgb", "rainbow"])
    ap.add_argument("--scale", default="fit", choices=["fit", "fill", "none"])
    ap.add_argument("--keep-bg", action="store_true", help="convert the picture as it is")
    ap.add_argument("--bg", help="background colour to drop, as RRGGBB")
    ap.add_argument("--bg-tol", type=int, default=48)
    ap.add_argument("--shadow", type=float, default=None,
                    help="also drop the backdrop's shadow, down to this fraction of its brightness")
    a = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        src = a.image
        if not a.keep_bg:
            src = os.path.join(tmp, "in.png")
            prepare(a.image, src, a.bg, a.bg_tol, a.shadow)
        if a.what == "sprite":
            cols, rows = (int(v) for v in a.grid.lower().split("x"))
            grid = ["--cols", str(cols), "--rows", str(rows)]
            spd = a.spd or os.path.join(tmp, "out.spd")
            retropixels(options(a, "sprites") + grid + ["-o", spd, src])
            bg, mc1, mc2, sprites = read_spd(spd, a.hires)
            print(f"background {bg} {C64_NAMES[bg]}, $D025 {mc1} {C64_NAMES[mc1]}, "
                  f"$D026 {mc2} {C64_NAMES[mc2]}", file=sys.stderr)
            out = []
            for i, (rws, own, multi) in enumerate(sprites):
                name = a.name if len(sprites) == 1 else f"{a.name}{i}"
                print(f"{name}: own colour {own} {C64_NAMES[own]}", file=sys.stderr)
                out.append(f"{name} = [  # own colour {own} ({C64_NAMES[own]}); "
                           f"$D025 {mc1}, $D026 {mc2}")
                out += [f'    "{r}",' for r in ascii_rows(rws, multi)]
                out.append("]")
            text = "\n".join(out) + "\n"
            if a.ascii:
                with open(a.ascii, "w") as f:
                    f.write(text)
            else:
                print(text)
            if a.preview:
                png = os.path.join(tmp, "out.png")
                retropixels(options(a, "sprites") + grid + ["-f", "png", "-o", png, src])
                im = Image.open(png)
                im.resize((im.width * a.zoom, im.height * a.zoom), Image.NEAREST).save(a.preview)
        else:
            if not (a.out or a.preview or a.prg):
                sys.exit("bitmap: --out, --prg and/or --preview")
            if a.out:
                retropixels(options(a, "bitmap") + ["-o", a.out, src])
                print(a.out, file=sys.stderr)
            if a.prg:
                if a.hires:
                    sys.exit("--prg: multicolour (Koala) only")
                kla = a.out or os.path.join(tmp, "out.kla")
                if not a.out:
                    retropixels(options(a, "bitmap") + ["-o", kla, src])
                koala_prg(kla, a.prg)
                print(a.prg, file=sys.stderr)
            if a.preview:
                png = os.path.join(tmp, "out.png")
                retropixels(options(a, "bitmap") + ["-f", "png", "-o", png, src])
                im = Image.open(png)
                z = max(1, a.zoom // 4)
                im.resize((im.width * z, im.height * z), Image.NEAREST).save(a.preview)
        if a.preview:
            print(f"preview: {a.preview}", file=sys.stderr)


if __name__ == "__main__":
    main()
