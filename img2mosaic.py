#!/usr/bin/env python3
"""
img2mosaic.py - turn any picture into block-mosaic characters: one colour
per character cell, each cell split into blocks that are on or off.

That is the rule of every character-mode picture on these machines: a cell
has one foreground colour (colour RAM, or the VDC's attribute) and the
background shows wherever its character is blank. Mosaic characters, the
ones made of whole blocks, turn the cell into a tiny bitmap, so a picture
becomes a grid of blocks where only the colour is shared, cell by cell.

Two targets:
    vdc  the C128's 80-column VDC with VDC3D's mosaic set: 2x4 blocks a
         cell (256 characters, bit 2*row+col = the block at col, row),
         a block 4 pixels by 2 lines, the 16 RGBI colours
    c64  the C64 in text mode with PETSCII's quarter blocks: 2x2 blocks a
         cell (the 16 screen codes below, in both character sets), a
         block 4x4 pixels, Pepto's palette, the background $D021

The steps: mask the subject (alpha, or the corners' colour as background,
as img2sprite.py does), crop it, average it down to the block grid keeping
the aspect the screen shows (a block of either target is 5/6 as wide as it
is tall), quantise every block, then pick each cell's colour - the one that
is wrong by the least over all its blocks, unless the cell holds a colour
named with --keep, which always wins (eyes, lights: the small things that
make a sprite read). A block the background colour is simply off.

    ./img2mosaic.py drone.png --blocks 48x48 --preview /tmp/drone.png
    ./img2mosaic.py logo.png --target c64 --cells 40x10 --c logo.h --name LOGO
    ./img2mosaic.py drone.png --blocks 48x48 --keep 9,15 --asm drone.s --colmajor
    ./img2mosaic.py drone.png --sizes 8,16,24,32,48 --preview /tmp/sizes.png

As with img2sprite.py: a converted picture is a bold shape with a few
colour areas. Fine detail does not survive 2x4 blocks; pick sources with
a strong silhouette, flat colours and a plain background.
"""

import argparse
import json
import os
import sys
from dataclasses import dataclass, field

try:
    from PIL import Image, ImageDraw
except ImportError:
    sys.exit("needs Pillow:  pip install pillow")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from img2sprite import C64, C64_NAMES  # noqa: E402


def dist(a, b):
    """'Redmean' colour distance: red and blue weighted by how red the pair
    is, close to how far apart the eye sees two colours, and as cheap as a
    plain RGB distance."""
    rm = (a[0] + b[0]) >> 1
    dr, dg, db = a[0] - b[0], a[1] - b[1], a[2] - b[2]
    return (((512 + rm) * dr * dr) >> 8) + 4 * dg * dg + (((767 - rm) * db * db) >> 8)

RGBI = [(0, 0, 0), (85, 85, 85), (0, 0, 170), (85, 85, 255), (0, 170, 0), (85, 255, 85),
        (0, 170, 170), (85, 255, 255), (170, 0, 0), (255, 85, 85), (170, 0, 170),
        (255, 85, 255), (170, 85, 0), (255, 255, 85), (170, 170, 170), (255, 255, 255)]
RGBI_NAMES = ["black", "dk grey", "dk blue", "lt blue", "dk green", "lt green", "dk cyan",
              "lt cyan", "dk red", "lt red", "dk purple", "lt purple", "brown", "yellow",
              "lt grey", "white"]

# PETSCII quarter blocks, by mask (bit 0 top left, 1 top right, 2 bottom
# left, 3 bottom right): screen codes, the same in both character sets.
# Read from the C64's character ROM (VICE's C64/chargen), not from memory.
PETSCII_QUAD = [32, 126, 124, 226, 123, 97, 255, 236, 108, 127, 225, 251, 98, 252, 254, 160]


@dataclass
class Target:
    name: str
    cell: tuple             # blocks across, down
    block_px: tuple         # screen pixels a block: across, down
    screen: tuple           # the screen in pixels, shown at 4:3
    palette: list
    names: list
    codes: list             # mask -> character code

    @property
    def aspect(self):
        """How wide a block looks, height = 1."""
        return (self.block_px[0] / self.screen[0] * 4) / (self.block_px[1] / self.screen[1] * 3)


TARGETS = {
    "vdc": Target("vdc", (2, 4), (4, 2), (640, 200), RGBI, RGBI_NAMES, list(range(256))),
    "c64": Target("c64", (2, 2), (4, 4), (320, 200), C64, C64_NAMES, PETSCII_QUAD),
}


@dataclass
class Picture:
    target: Target
    w: int                  # cells
    h: int
    codes: list             # row by row
    colours: list           # palette index a cell (the background where empty)
    blocks: list = field(default_factory=list)   # rows of palette index / None (off)

    def colmajor(self):
        """codes, colours column by column (as VDC3D's sprites are stored)."""
        order = [y * self.w + x for x in range(self.w) for y in range(self.h)]
        return [self.codes[i] for i in order], [self.colours[i] for i in order]


# --- the subject ----------------------------------------------------------------
def subject(src, bg=None, bg_tol=48, alpha=128, crop=True, pad=0, shadow=None):
    """RGB image and an L mask (255 = the subject). The background is the
    transparent pixels, or else the colour bg (RRGGBB), or else the corners':
    only where it reaches from the picture's edge, so a highlight inside the
    subject the colour of the backdrop stays. bg "none": all of it is the
    subject. shadow (0-1): the backdrop's shadows go too - a darker shade of
    its colour, down to that fraction of its brightness, reached from the
    edge; a dark outline round the subject (pixel art has one) stops them."""
    im = src.convert("RGBA") if isinstance(src, Image.Image) else Image.open(src).convert("RGBA")
    w, h = im.size
    a = im.getchannel("A")
    rgb = im.convert("RGB")
    if bg == "none":
        mask = Image.new("L", (w, h), 255)
    elif a.getextrema()[0] < 250:                       # it has transparency
        mask = a.point(lambda v: 255 if v >= alpha else 0)
    else:
        if bg is not None:
            key = tuple(int(bg[i:i + 2], 16) for i in (0, 2, 4))
        else:
            px = rgb.load()
            cs = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]
            key = tuple(sum(c[i] for c in cs) // 4 for i in range(3))
        tol = bg_tol * bg_tol * 7                       # about bg_tol a channel
        b = rgb.tobytes()
        like = Image.new("L", (w, h))                   # 255: the backdrop's colour
        ks = sum(key) or 1
        kc = [v / ks for v in key]

        def backdrop(p):
            if dist(p, key) <= tol:
                return True
            if shadow is None:
                return False
            ps = sum(p)
            return (shadow * ks <= ps < ks and
                    max(abs(p[j] / ps - kc[j]) for j in range(3)) < 0.03)
        like.putdata([255 if backdrop((b[i], b[i + 1], b[i + 2])) else 0
                      for i in range(0, len(b), 3)])
        lp = like.load()
        seeds = [(x, y) for x in range(0, w, max(1, w // 16)) for y in (0, h - 1)] + \
                [(x, y) for y in range(0, h, max(1, h // 16)) for x in (0, w - 1)]
        for xy in seeds:                                # the backdrop: from the edges in
            if lp[xy] == 255:
                ImageDraw.floodfill(like, xy, 128)
        mask = like.point(lambda v: 0 if v == 128 else 255)
    if crop:
        box = mask.getbbox()
        if box is None:
            raise ValueError("everything was read as background - try --bg or --bg-tol")
        box = (max(0, box[0] - pad), max(0, box[1] - pad), min(w, box[2] + pad),
               min(h, box[3] + pad))
        rgb, mask = rgb.crop(box), mask.crop(box)
    return rgb, mask


def to_blocks(rgb, mask, bw, bh, aspect, stretch=False):
    """Average the subject down to bw x bh blocks: (colour, coverage) each,
    the colour from the subject's pixels only. Unless stretched, the subject
    keeps the shape the screen will show (a block is 'aspect' as wide as it
    is tall) and is centred, the rest of the grid empty."""
    w, h = rgb.size
    if stretch:
        cw, ch = w, h
    else:
        want = bw * aspect / bh                         # the grid's shape on screen
        cw, ch = (w, round(w / want)) if w / h > want else (round(h * want), h)
    canvas = Image.new("RGB", (cw, ch))
    cmask = Image.new("L", (cw, ch))
    ox, oy = (cw - w) // 2, (ch - h) // 2
    canvas.paste(Image.composite(rgb, Image.new("RGB", (w, h)), mask), (ox, oy))
    cmask.paste(mask, (ox, oy))
    small = canvas.resize((bw, bh), Image.BOX).load()
    cover = cmask.resize((bw, bh), Image.BOX).load()
    out = []
    for y in range(bh):
        row = []
        for x in range(bw):
            c = cover[x, y]
            if c == 0:
                row.append((None, 0.0))
            else:
                r, g, b = small[x, y]
                k = 255 / c                             # undo the black outside
                row.append(((min(255, round(r * k)), min(255, round(g * k)),
                             min(255, round(b * k))), c / 255))
        out.append(row)
    return out


STEP = dist((170, 170, 170), (85, 85, 85))      # one RGBI step, about 65000


def nearest(rgb, palette):
    return min(range(len(palette)), key=lambda i: dist(rgb, palette[i]))


def to_cells(grid, t, bg_colour=0, coverage=0.5, keep=(), dark_to=None, smooth=False,
             pattern=False):
    """Blocks -> one character and one colour a cell.

    Plain: every block of the subject is on, in the cell's colour, but for
    those that come out the background colour (off - or, with dark_to, that
    colour: a dark outline that should stay one).
    pattern: the colour and the blocks are chosen together, as the bitmap
    converters do with their two colours a cell: for each colour, a block is
    on where it is nearer that colour than the background, and the colour is
    the one wrong by the least so. A dark outline stays dark, a highlight or
    a shade becomes a pattern of blocks - the cell keeps what is inside it.
    smooth: a cell whose colour none of its four neighbours has takes the
    colour all of them but one at most share, if that costs at most one step
    of the palette a block (STEP; kept colours stay)."""
    cw, ch = t.cell
    bh, bw = len(grid), len(grid[0])
    w, h = (bw + cw - 1) // cw, (bh + ch - 1) // ch
    pal = t.palette
    back = pal[bg_colour]
    inks = [i for i in range(len(pal)) if i != bg_colour]

    def lit(blocks, c):
        """The blocks colour c lights."""
        if pattern:
            return [b for b in blocks if dist(b[1], pal[c]) < dist(b[1], back)]
        return blocks

    def cost(blocks, c):
        if pattern:
            return sum(min(dist(rgb, pal[c]), dist(rgb, back)) for _, rgb, _ in blocks)
        return sum(dist(rgb, pal[c]) for _, rgb, _ in blocks)

    cells, colours = [], []
    for cy in range(h):
        for cx in range(w):
            blocks = []                                 # (bit, rgb, palette index)
            for by in range(ch):
                for bx in range(cw):
                    x, y = cx * cw + bx, cy * ch + by
                    if x >= bw or y >= bh:
                        continue
                    rgb, cov = grid[y][x]
                    if rgb is None or cov < coverage:
                        continue
                    q = nearest(rgb, pal)
                    if not pattern:
                        if q == bg_colour and dark_to is not None:
                            q, rgb = dark_to, pal[dark_to]
                        if q == bg_colour:              # the background colour: off
                            continue
                    blocks.append((by * cw + bx, rgb, q))
            cells.append(blocks)
            present = {q for _, _, q in blocks} - {bg_colour}
            if not present:
                colours.append(None)
                continue
            kept = [k for k in keep if k in present]
            c = kept[0] if kept else min(inks, key=lambda i: (cost(blocks, i),
                                                              -sum(q == i for _, _, q in blocks)))
            colours.append(c if lit(blocks, c) else None)
    if smooth:
        out = list(colours)
        for i, c in enumerate(colours):
            if c is None or c in keep:
                continue
            cy, cx = divmod(i, w)
            near = [colours[j] for j in (i - w if cy else None, i + w if cy < h - 1 else None,
                                         i - 1 if cx else None, i + 1 if cx < w - 1 else None)
                    if j is not None and colours[j] is not None]
            if near and c not in near:
                c2 = max(set(near), key=near.count)
                if (near.count(c2) >= max(2, len(near) - 1) and
                        cost(cells[i], c2) <= cost(cells[i], c) + STEP * len(cells[i])):
                    out[i] = c2
        colours = out
    blocks_out = [[None] * bw for _ in range(bh)]
    codes = []
    for i, (blocks, colour) in enumerate(zip(cells, colours)):
        cy, cx = divmod(i, w)
        mask = 0
        for bit, _, _ in (lit(blocks, colour) if colour is not None else []):
            mask |= 1 << bit
            blocks_out[cy * ch + bit // cw][cx * cw + bit % cw] = colour
        if not mask:
            colours[i] = None
        codes.append(t.codes[mask])
    return w, h, codes, [bg_colour if c is None else c for c in colours], blocks_out


def convert(src, target="vdc", blocks=None, cells=None, stretch=False, aspect=None,
            bg=None, bg_tol=48, alpha=128, crop=True, pad=0, coverage=0.5, keep=(),
            bg_colour=0, dark_to=None, shadow=None, smooth=False, pattern=False):
    """Any picture (path or PIL image) -> a Picture. Give the size as blocks
    (bw, bh) or cells (w, h); a 0 in either keeps the subject's shape."""
    t = TARGETS[target] if isinstance(target, str) else target
    aspect = t.aspect if aspect is None else aspect
    rgb, mask = subject(src, bg, bg_tol, alpha, crop, pad, shadow)
    if cells:
        bw, bh = cells[0] * t.cell[0], cells[1] * t.cell[1]
    else:
        bw, bh = blocks
    w, h = rgb.size
    if not bw:
        bw = max(1, round(bh * (w / h) / aspect))
    if not bh:
        bh = max(1, round(bw * aspect / (w / h)))
    grid = to_blocks(rgb, mask, bw, bh, aspect, stretch)
    w, h, codes, colours, bl = to_cells(grid, t, bg_colour, coverage, keep, dark_to, smooth,
                                        pattern)
    return Picture(t, w, h, codes, colours, bl)


def sizes(src, block_sizes, target="vdc", aspect=1.0, remap=None, **kw):
    """The same picture at several sizes, n blocks tall, as VDC3D's gen.py
    wants its sprites: [(w, h, codes, colours)] column by column, the colour
    0 where a cell is empty. With aspect 1 the grid is n blocks wide too (a
    block taken as square); with aspect None it is as wide as n blocks look
    tall on the screen, so a round picture stays round. remap(colour, x, y)
    -> what the game stores instead (a palette index it animates, say)."""
    t = TARGETS[target] if isinstance(target, str) else target
    out = []
    for n in block_sizes:
        bw = n if aspect is not None else max(1, round(n / t.aspect))
        p = convert(src, target, blocks=(bw, n), aspect=aspect, **kw)
        codes, colours = [], []
        for x in range(p.w):
            for y in range(p.h):
                k, c = p.codes[y * p.w + x], p.colours[y * p.w + x]
                codes.append(k)
                colours.append((remap(c, x, y) if remap else c) if k != p.target.codes[0] else 0)
        out.append((p.w, p.h, codes, colours))
    return out


# --- seeing it ------------------------------------------------------------------
def rom_font():
    for path in ("/usr/share/vice/C64/chargen", "/usr/lib/vice/C64/chargen"):
        if os.path.exists(path):
            with open(path, "rb") as f:
                return f.read()
    return None


def render(p, bg_colour=0, scale=2):
    """The picture as the screen shows it, at 4:3 (each screen pixel scaled)."""
    t = p.target
    bpx, bpy = t.block_px
    cw, ch = t.cell
    pw, ph = p.w * cw * bpx, p.h * ch * bpy
    img = Image.new("RGB", (pw, ph), t.palette[bg_colour])
    px = img.load()
    font = rom_font() if t.name == "c64" else None
    for cy in range(p.h):
        for cx in range(p.w):
            code, colour = p.codes[cy * p.w + cx], p.colours[cy * p.w + cx]
            fg = t.palette[colour]
            for y in range(ch * bpy):
                for x in range(cw * bpx):
                    if font:
                        on = font[code * 8 + y] >> (7 - x) & 1
                    else:
                        on = code >> ((y // bpy) * cw + x // bpx) & 1
                    if on:
                        px[cx * cw * bpx + x, cy * ch * bpy + y] = fg
    line = scale * t.screen[0] / t.screen[1] * 3 / 4         # a line's height at 4:3
    return img.resize((pw * scale, round(ph * line)), Image.NEAREST)


def sheet(pictures, bg_colour=0, scale=2, gap=8):
    ims = [render(p, bg_colour, scale) for p in pictures]
    out = Image.new("RGB", (sum(i.width for i in ims) + gap * (len(ims) + 1),
                            max(i.height for i in ims) + 2 * gap), (40, 40, 48))
    x = gap
    for i in ims:
        out.paste(i, (x, gap))
        x += i.width + gap
    return out


# --- writing it -----------------------------------------------------------------
def rows(values, per=16):
    for i in range(0, len(values), per):
        yield values[i:i + per]


def write_asm(p, name, path, colmajor=False):
    codes, colours = p.colmajor() if colmajor else (p.codes, p.colours)
    order = "column by column" if colmajor else "row by row"
    with open(path, "w") as f:
        f.write(f"; {name}: {p.w}x{p.h} cells, {p.target.name} mosaic, {order}\n")
        f.write(f"; img2mosaic.py - codes, then a colour a cell\n")
        f.write(f"{name}_W = {p.w}\n{name}_H = {p.h}\n")
        for label, data in ((f"{name}_CODES", codes), (f"{name}_COLOURS", colours)):
            f.write(f"{label}:\n")
            for r in rows(data):
                f.write("        .byte " + ",".join(f"${v:02x}" for v in r) + "\n")


def write_c(p, name, path, colmajor=False):
    codes, colours = p.colmajor() if colmajor else (p.codes, p.colours)
    with open(path, "w") as f:
        f.write(f"/* {name}: {p.w}x{p.h} cells, {p.target.name} mosaic, "
                f"{'column' if colmajor else 'row'} by {'column' if colmajor else 'row'}"
                f" - img2mosaic.py */\n")
        f.write(f"#define {name}_W {p.w}\n#define {name}_H {p.h}\n")
        for label, data in ((f"{name}_codes", codes), (f"{name}_colours", colours)):
            f.write(f"static const unsigned char {label}[{len(data)}] = {{\n")
            for r in rows(data):
                f.write("    " + ", ".join(str(v) for v in r) + ",\n")
            f.write("};\n")


def write_json(p, path, colmajor=False):
    codes, colours = p.colmajor() if colmajor else (p.codes, p.colours)
    with open(path, "w") as f:
        json.dump({"target": p.target.name, "w": p.w, "h": p.h,
                   "order": "columns" if colmajor else "rows",
                   "codes": codes, "colours": colours}, f)


def size_arg(s):
    a, b = s.lower().split("x")
    return int(a or 0), int(b or 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--target", choices=sorted(TARGETS), default="vdc")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--blocks", type=size_arg, help="WxH in blocks (0 = keep the shape)")
    g.add_argument("--cells", type=size_arg, help="WxH in cells (0 = keep the shape)")
    g.add_argument("--sizes", help="square sizes in blocks, e.g. 8,16,32,48 (a sprite's sizes)")
    ap.add_argument("--stretch", action="store_true", help="fill the grid, aspect thrown away")
    ap.add_argument("--square", action="store_true",
                    help="treat a block as square (VDC3D's sprites are drawn so)")
    ap.add_argument("--keep", default="", help="colours that win their cell, e.g. 9,15")
    ap.add_argument("--coverage", type=float, default=0.5,
                    help="how much of a block the subject must cover to be on")
    ap.add_argument("--bg", help="background colour to drop, as RRGGBB, or none "
                                 "(default: transparency, else the corners' colour)")
    ap.add_argument("--bg-tol", type=int, default=48)
    ap.add_argument("--alpha", type=int, default=128)
    ap.add_argument("--no-crop", action="store_true")
    ap.add_argument("--pad", type=int, default=0)
    ap.add_argument("--bg-colour", type=int, default=0,
                    help="the screen's background (VDC R26, C64 $D021): blocks of it are off")
    ap.add_argument("--shadow", type=float, default=None,
                    help="also drop the backdrop's shadows, down to this fraction of its "
                         "brightness (0.35 say)")
    ap.add_argument("--pattern", action="store_true",
                    help="choose each cell's colour and its blocks together (keeps outlines, "
                         "shading as patterns)")
    ap.add_argument("--smooth", action="store_true",
                    help="a cell coloured unlike all its neighbours takes theirs, if close")
    ap.add_argument("--dark-to", type=int, default=None,
                    help="colour for the subject's blocks that come out the background's "
                         "(dark outlines), instead of off")
    ap.add_argument("--name", default="PIC")
    ap.add_argument("--asm", help="write ca65 source")
    ap.add_argument("--c", help="write a C header (cc65)")
    ap.add_argument("--json", help="write JSON")
    ap.add_argument("--colmajor", action="store_true", help="data column by column")
    ap.add_argument("--preview", help="write a PNG as the screen shows it")
    ap.add_argument("--scale", type=int, default=2)
    a = ap.parse_args()

    kw = dict(target=a.target, stretch=a.stretch, aspect=1.0 if a.square else None,
              bg=a.bg, bg_tol=a.bg_tol, alpha=a.alpha, crop=not a.no_crop, pad=a.pad,
              coverage=a.coverage, keep=[int(k) for k in a.keep.split(",") if k],
              bg_colour=a.bg_colour, dark_to=a.dark_to, shadow=a.shadow, smooth=a.smooth,
              pattern=a.pattern)
    if a.sizes:
        pics = [convert(a.image, blocks=(n, n), **kw) for n in map(int, a.sizes.split(","))]
    else:
        size = a.cells and {"cells": a.cells} or {"blocks": a.blocks or (48, 0)}
        pics = [convert(a.image, **size, **kw)]
    for p in pics:
        used = sorted(set(c for c, k in zip(p.colours, p.codes) if k != p.target.codes[0]))
        print(f"{p.w}x{p.h} cells, colours: " +
              ", ".join(f"{c} {p.target.names[c]}" for c in used), file=sys.stderr)
    p = pics[-1]
    if a.asm:
        write_asm(p, a.name, a.asm, a.colmajor)
    if a.c:
        write_c(p, a.name, a.c, a.colmajor)
    if a.json:
        write_json(p, a.json, a.colmajor)
    if a.preview:
        sheet(pics, a.bg_colour, a.scale).save(a.preview)
        print(f"preview: {a.preview}", file=sys.stderr)


if __name__ == "__main__":
    main()
