#!/usr/bin/env python3
"""
xmasgen.py - the picture, the snow, the font and the scroll text of the
2026 Christmas demo, as data for xmas.s.

The scene is drawn at the resolution of the multicolour bitmap (160 x
200 fat pixels, each a C64 colour) and then cut into 4x8 cells: every
cell may show the black background and three more colours, two from
screen RAM and one from colour RAM. Whatever is meant to twinkle (tree
lights, the star, the stars in the sky, windows, the title) owns the
colour-RAM colour of its cell, so animating it costs one store.

    python3 xmasgen.py [--lang it|en] [--preview DIR]

writes xmas_assets.s, xmas_shift.s and, with --preview, PNGs of the
scene and of the snowflakes.
"""

import math
import os
import random
import sys
from collections import Counter

W, H = 160, 200
BG = 0
HERE = os.path.dirname(os.path.abspath(__file__))

# Pepto's PAL palette, for the previews and for colour matching
PAL = [(0x00, 0x00, 0x00), (0xFF, 0xFF, 0xFF), (0x68, 0x37, 0x2B), (0x70, 0xA4, 0xB2),
       (0x6F, 0x3D, 0x86), (0x58, 0x8D, 0x43), (0x35, 0x28, 0x79), (0xB8, 0xC7, 0x6F),
       (0x6F, 0x4F, 0x25), (0x43, 0x39, 0x00), (0x9A, 0x67, 0x59), (0x44, 0x44, 0x44),
       (0x6C, 0x6C, 0x6C), (0x9A, 0xD2, 0x84), (0x6C, 0x5E, 0xB5), (0x95, 0x95, 0x95)]

BLACK, WHITE, RED, CYAN, PURPLE, GREEN, BLUE, YELLOW = range(8)
ORANGE, BROWN, LRED, DGREY, GREY, LGREEN, LBLUE, LGREY = range(8, 16)

# ------------------------------------------------------------------ text
# What scrolls along the bottom. Upper case, digits and  . , ! ? ' - : * + ( ) / &
# '#' is a heart. Edit freely: the demo loops it. "--lang en" picks the English
# version (no mention of a particular machine, for sharing anywhere).
TEXTS = {
    "it": ("      BUON NATALE E FELICE ANNO NUOVO A TUTTI!     ***     "
           "MERRY CHRISTMAS AND A HAPPY NEW YEAR 2027!     ***     "
           "QUESTA DEMO GIRA SU UN VERO COMMODORE SX-64, IL PORTATILE A COLORI DEL 1984     ***     "
           "ALBERO, NEVE, MUSICA E CODICE SCRITTI DA ZERO DA CLAUDE CON LA C64AITOOLCHAIN     ***     "
           "AUGURI DA DEXMAC #     ***     "),
    "en": ("      MERRY CHRISTMAS AND A HAPPY NEW YEAR 2027!     ***     "
           "SEASON'S GREETINGS TO ALL COMMODORE 64 FANS AROUND THE WORLD     ***     "
           "TREE, SNOW, MUSIC AND CODE WRITTEN FROM SCRATCH BY CLAUDE WITH THE C64AITOOLCHAIN     ***     "
           "THE SNOW IS 8 SPRITES REUSED 4 TIMES A FRAME, THE PICTURE A MULTICOLOUR BITMAP     ***     "
           "MUSIC: JINGLE BELLS AND WE WISH YOU A MERRY CHRISTMAS, ON THREE SID VOICES     ***     "
           "BEST WISHES FROM DEXMAC #     ***     "),
}
TITLES = {"it": "BUON NATALE", "en": "MERRY CHRISTMAS"}
LANG = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else "it"
TEXT, TITLE = TEXTS[LANG], TITLES[LANG]

# A 5x7 face for the title and the scroll text
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".###.", "#...#", "#....", ".###.", "....#", "#...#", ".###."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "#.#.#", ".#.#."],
    "X": ["#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "..##.", ".#...", "#....", "#####"],
    "3": [".###.", "#...#", "....#", "..##.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": ["..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."],
    " ": ["....."] * 7,
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ",": [".....", ".....", ".....", ".....", ".##..", "..#..", ".#..."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "..##.", "..#..", ".....", "..#.."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    "-": [".....", ".....", ".....", ".###.", ".....", ".....", "....."],
    ":": [".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."],
    "*": [".....", "#.#.#", ".###.", "#####", ".###.", "#.#.#", "....."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "(": ["...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."],
    ")": [".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."],
    "/": ["....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."],
    "&": [".##..", "#..#.", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"],
    "#": [".#.#.", "#####", "#####", "#####", ".###.", "..#..", "....."],
}
GLYPHS = sorted(FONT)            # the order of the scroller's glyph table

# ------------------------------------------------------------- the canvas
pix = [[BG] * W for _ in range(H)]
role = [[None] * W for _ in range(H)]


def put(x, y, c, r=None):
    if 0 <= x < W and 0 <= y < H:
        pix[y][x] = c
        role[y][x] = r


def get(x, y):
    if 0 <= x < W and 0 <= y < H:
        return pix[y][x]
    return None


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

# geometry, in fat pixels (x) and lines (y)
CX = 80                      # the tree's axis
STAR_Y = 29
TIERS = [  # (top, bottom, half-width at the bottom)
    (31, 60, 14),
    (50, 84, 21),
    (72, 110, 29),
    (97, 137, 37),
    (123, 163, 45),
]
GROUND_Y = 164               # where the snow in front begins
LAST_Y = 183                 # the last line of the picture: kept black
SCROLL_Y = 184               # rows 23-24: the scroll text


def tier_shape(t):
    top, bot, hw = TIERS[t]
    rng = random.Random(100 + t)
    period = 7 + t                    # branch tips along the bottom edge
    phase = rng.random() * period
    jit = [rng.choice((-1, 0, 0, 0, 1)) for _ in range(H)]

    def half(y):
        f = (y - top) / (bot - top)
        return hw * (f ** 0.92) + jit[y]

    def bottom(x):
        d = (x - CX + phase) / period
        dip = (1 - math.cos(2 * math.pi * d)) / 2       # 0 at a tip, 1 between
        edge = abs(x - CX) / max(1, hw)
        return bot - round(5 * dip * (1 - 0.6 * edge))

    def inside(x, y):
        return top <= y <= bottom(x) and abs(x - CX) <= half(min(y, bot))

    return inside, bottom, half


def draw_sky():
    rng = random.Random(7)
    for y in range(118, GROUND_Y):          # a blue glow over the horizon
        f = (y - 118) / float(GROUND_Y - 118)
        if f < 0.35:
            on = (y % 4 == 0) and True
            step = 2
        elif f < 0.7:
            on = (y % 2 == 0)
            step = 2 if y % 4 else 1
        else:
            on = True
            step = 1 if y % 2 else 2
        if not on:
            continue
        for x in range((y // 2) % 2, W, step):
            put(x, y, BLUE)
    # stars: one per cell, never near the tree, the moon or the title
    stars = 0
    tries = 0
    used = set()
    while stars < 48 and tries < 5000:
        tries += 1
        x, y = rng.randrange(2, W - 2), rng.randrange(19, 118)
        if abs(x - CX) < 22 + (y - 20) * 0.42:
            continue
        if (x - 22) ** 2 * 4 + (y - 38) ** 2 < 22 ** 2:
            continue
        cell = (x // 4, y // 8)
        if any((cell[0] + dx, cell[1] + dy) in used for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
            continue
        used.add(cell)
        c = rng.choice((WHITE, WHITE, LGREY, LGREY, GREY, YELLOW, CYAN))
        put(x, y, c, "sky")
        if rng.random() < 0.2:                 # a few brighter, cross-shaped
            for dx, dy in ((0, -1), (0, 1)):
                put(x + dx, y + dy, c, "sky")
        stars += 1


def draw_moon():
    mx, my, r = 22, 38, 11
    for y in range(my - r - 1, my + r + 2):
        for x in range(mx - r // 2 - 1, mx + r // 2 + 2):
            dx, dy = (x - mx) * 2, y - my
            if dx * dx + dy * dy <= r * r:
                sx, sy = (x - mx - 3) * 2, y - my + 2     # the shadow of the crescent
                if sx * sx + sy * sy < (r - 1) ** 2 and x > mx - 2:
                    continue
                c = LGREY
                if dx * dx + dy * dy > (r - 2) ** 2 and dx < 0:
                    c = WHITE
                if (x * 7 + y * 3) % 11 == 0:
                    c = GREY
                put(x, y, c)


def draw_hills():
    rng = random.Random(3)
    # far hills, moonlit snow, behind everything
    for x in range(W):
        h = 146 + 6 * math.sin(x / 13.0) + 4 * math.sin(x / 5.3 + 1)
        for y in range(int(h), GROUND_Y + 2):
            d = y - int(h)
            put(x, y, WHITE if d == 0 else (LGREY if d < 3 else LBLUE))
    # a village on each side, with lit windows
    houses = [(4, 9, 7), (14, 12, 9), (27, 8, 6), (118, 10, 8), (131, 13, 10),
              (146, 9, 7)]
    for hx, hw, hh in houses:
        base = int(150 + 6 * math.sin(hx / 13.0)) + 6
        top = base - hh
        for y in range(top, base):
            for x in range(hx, hx + hw):
                put(x, y, DGREY)
        for k in range(hw // 2 + 2):                    # a snowy roof
            for x in range(hx - 1 + k, hx + hw + 1 - k):
                put(x, top - 1 - k, WHITE if k == 0 or x in (hx - 1 + k, hx + hw - k) else LGREY)
        for wx in range(hx + 1, hx + hw - 1, 3):        # windows
            if rng.random() < 0.85:
                put(wx, top + 2, YELLOW, "window")
                put(wx, top + 3, YELLOW, "window")


def draw_tree():
    rng = random.Random(11)
    shapes = [tier_shape(t) for t in range(len(TIERS))]
    # trunk
    for y in range(156, GROUND_Y + 4):
        for x in range(CX - 5, CX + 6):
            put(x, y, BROWN if (x + y) % 5 else ORANGE)
    # tiers, the lowest first: each tier's tips hang over the next one
    for t in reversed(range(len(TIERS))):
        inside, bottom, half = shapes[t]
        top, bot, hw = TIERS[t]
        for y in range(top, bot + 1):
            for x in range(CX - hw - 2, CX + hw + 3):
                if not inside(x, y):
                    continue
                side = x - CX
                # how far down this column of the tier we are, 0..1
                ytop = top
                while ytop < y and not inside(x, ytop):
                    ytop += 1
                f = (y - ytop) / max(1.0, bottom(x) - ytop)
                f += -0.12 if side > 0 else 0.08          # moonlight from the left
                chk = (x + y) % 2 == 0
                if f < 0.18:
                    c = BG if chk else GREEN
                elif f < 0.55:
                    c = GREEN
                elif f < 0.8:
                    c = LGREEN if (chk and (y % 2 == 0)) else GREEN
                else:
                    c = LGREEN if chk else GREEN
                # needles: a few strokes leaning out and down
                lean = (x + (y // 2)) % 4 if side < 0 else (x - (y // 2)) % 4
                if lean == 0 and 0.3 < f < 0.8 and rng.random() < 0.5:
                    c = LGREEN if side < 0 else GREEN
                if abs(side) > half(min(y, bot)) - 1.5 and rng.random() < 0.25:
                    c = BG
                put(x, y, c)
        # snow on the slopes and on the tips
        for x in range(CX - hw - 2, CX + hw + 3):
            for y in range(top, bot + 1):
                if inside(x, y):
                    if not inside(x, y - 1) and rng.random() < 0.75:
                        put(x, y, WHITE)
                        if rng.random() < 0.4 and inside(x, y + 1):
                            put(x, y + 1, WHITE)
                    break
            yb = bottom(x)
            if inside(x, yb) and yb >= bot - 1 and rng.random() < 0.6:
                put(x, yb - 2, WHITE)
    return shapes


def free_cell(cx, cy, taken):
    return (cx, cy) not in taken


def draw_lights(shapes):
    """Garlands: silver tinsel along a swag on each tier, and on it one
    light per cell, every other cell. Returns the lights in garland
    order (top tier first, left to right)."""
    bulbs = []
    taken = set()
    rng = random.Random(9)
    for t in range(1, len(TIERS)):
        inside, bottom, half = shapes[t]
        top, bot, hw = TIERS[t]
        y0 = top + (bot - top) * 0.5

        def curve(x):
            f = (x - (CX - hw)) / (2.0 * hw)
            return y0 + 6 * math.sin(f * math.pi) + 5 * (f - 0.5) * (1 if t % 2 else -1)
        for x in range(CX - hw, CX + hw + 1):
            y = int(round(curve(x)))
            if inside(x, y) and inside(x, y + 1):
                put(x, y, LGREY)
        for cx in range((CX - hw) // 4 + 1, (CX + hw) // 4):
            if (cx + t) % 2:
                continue
            x = cx * 4 + 1
            y = int(round(curve(x + 1))) - 1
            cy = y // 8
            if y % 8 > 5 or (cx, cy) in taken:
                continue
            if not (inside(x, y) and inside(x + 1, y + 2)):
                continue
            taken.add((cx, cy))
            for dy in range(3):
                for dx in range(2):
                    put(x + dx, y + dy, rng.choice((RED, YELLOW, CYAN, LRED)), "bulb")
            bulbs.append((cx, cy))
    return bulbs, taken


def draw_baubles(shapes, taken):
    rng = random.Random(5)
    colours = [RED, PURPLE, CYAN, LRED, ORANGE, LBLUE, WHITE, YELLOW]
    out = []
    for t in range(0, len(TIERS)):
        inside, bottom, half = shapes[t]
        top, bot, hw = TIERS[t]
        period = 7 + t
        xs = [x for x in range(CX - hw + 3, CX + hw - 3) if bottom(x) >= bot and bottom(x - 1) < bot]
        for x in xs[::2]:
            y = bot - 3
            cx, cy = x // 4, y // 8
            if (cx, cy) in taken or (cx, cy + 1) in taken:
                continue
            if y % 8 > 4:                      # the whole ball in one cell
                y = cy * 8 + 4
            c = colours[len(out) % len(colours)]
            for dy, row in enumerate((".#.", "###", "###", ".#.")):
                for dx, ch in enumerate(row):
                    if ch == "#":
                        put(x - 1 + dx, y + dy, c, "bauble")
            put(x - 1, y + 1, WHITE)            # a highlight
            put(x, y - 1, GREY)                 # the hook
            taken.add((cx, cy))
            out.append(((cx, (y) // 8), c))
    return out


def draw_star():
    # a five-pointed star, its points in screen proportion (fat pixels
    # are two lines wide)
    pts = []
    for k in range(10):
        a = -math.pi / 2 + k * math.pi / 5
        r = 11.0 if k % 2 == 0 else 4.4
        pts.append((CX + r * math.cos(a) / 2.0, STAR_Y + r * math.sin(a)))

    def inpoly(px, py):
        c = False
        j = len(pts) - 1
        for i in range(len(pts)):
            xi, yi = pts[i]
            xj, yj = pts[j]
            if (yi > py) != (yj > py) and px < (xj - xi) * (py - yi) / (yj - yi + 1e-9) + xi:
                c = not c
            j = i
        return c
    for y in range(STAR_Y - 12, STAR_Y + 12):
        for x in range(CX - 7, CX + 8):
            if inpoly(x + 0.5, y + 0.5):
                put(x, y, YELLOW, "star")
    for y in range(STAR_Y - 1, STAR_Y + 2):
        put(CX, y, WHITE)
    # rays: they flash
    for k in range(1, 6):
        put(CX, STAR_Y - 11 - k, YELLOW if k < 3 else LGREY, "ray")
    for k in range(1, 7):
        put(CX - 6 - k, STAR_Y - 1, YELLOW if k < 3 else LGREY, "ray")
        put(CX + 6 + k, STAR_Y - 1, YELLOW if k < 3 else LGREY, "ray")
    for k in range(1, 4):
        put(CX - 4 - k, STAR_Y - 8 - k, LGREY, "ray")
        put(CX + 4 + k, STAR_Y - 8 - k, LGREY, "ray")


def draw_presents():
    boxes = [  # x, width, height, box colour, ribbon colour
        (55, 9, 10, RED, YELLOW),
        (65, 7, 7, CYAN, WHITE),
        (88, 8, 12, PURPLE, YELLOW),
        (97, 7, 8, LRED, WHITE),
    ]
    for bx, bw, bh, c, rc in boxes:
        base = GROUND_Y + 8
        for y in range(base - bh, base):
            for x in range(bx, bx + bw):
                put(x, y, c)
        mid = bx + bw // 2
        for y in range(base - bh, base):
            put(mid, y, rc)
        for x in range(bx, bx + bw):
            put(x, base - bh + bh // 2, rc)
        put(mid - 1, base - bh - 1, rc)
        put(mid + 1, base - bh - 1, rc)


def draw_ground():
    for x in range(W):
        h = GROUND_Y + 3 * math.sin(x / 9.0 + 0.5) + 2 * math.sin(x / 3.7)
        for y in range(int(h), LAST_Y):
            d = y - h
            c = WHITE
            if d > 5:
                c = LGREY if BAYER[y % 4][x % 4] < 8 else WHITE
            if d > 10:
                c = LGREY if BAYER[y % 4][x % 4] < 11 else LBLUE
            put(x, y, c)
    for x in range(W):                       # the gap above the scroll text
        for y in range(LAST_Y, H):
            put(x, y, BG)


def draw_title():
    """The title in the 5x7 face, each dot two lines tall, in rows 0-1:
    yellow in row 0 (role t0), orange in row 1 (t1), a brown shadow. Dots
    two fat pixels wide when it fits the 38 visible columns (about 150
    fat pixels); otherwise condensed, the columns 2,1,2,1,2 wide."""
    big = len(TITLE) * 12 <= 150
    widths = [2] * 5 if big else [2, 1, 2, 1, 2]
    gap = 2 if big else 1
    xs = [sum(widths[:k]) for k in range(5)]
    lw = sum(widths) + gap
    span = len(TITLE) * lw
    x0 = (W - span) // 2 + 1
    y0 = 1

    def dots(i, ch):
        for fy, row in enumerate(FONT[ch]):
            for fx, b in enumerate(row):
                if b == "#":
                    for dy in range(2):
                        for dx in range(widths[fx]):
                            yield x0 + i * lw + xs[fx] + dx, y0 + fy * 2 + dy

    for i, ch in enumerate(TITLE):
        for x, y in dots(i, ch):           # shadow first, then the letter over it
            if get(x + 1, y + 1) == BG:
                put(x + 1, y + 1, BROWN)
        for x, y in dots(i, ch):
            if y < 8:
                put(x, y, YELLOW, "t0")
            else:
                put(x, y, ORANGE, "t1")


# Each colour on its way to black, for the fade-in: level 8 is the colour,
# level 0 black.
FADE_CHAINS = {
    0: [0], 1: [1, 15, 12, 11, 0], 2: [2, 9, 0], 3: [3, 14, 6, 0], 4: [4, 6, 0],
    5: [5, 11, 0], 6: [6, 0], 7: [7, 15, 8, 9, 0], 8: [8, 9, 0], 9: [9, 0],
    10: [10, 8, 2, 9, 0], 11: [11, 0], 12: [12, 11, 0], 13: [13, 5, 11, 0],
    14: [14, 4, 6, 0], 15: [15, 12, 11, 0],
}


def fade_table():
    out = []
    for level in range(9):
        for c in range(16):
            ch = FADE_CHAINS[c]
            k = int(round((1 - level / 8.0) * (len(ch) - 1)))
            out.append(ch[k])
    return out


# --------------------------------------------------------------- convert
PRIORITY = {"star": 9, "ray": 8, "bulb": 7, "bauble": 6, "t0": 5, "t1": 5,
            "window": 4, "sky": 3}


def dist(a, b):
    return sum((p - q) ** 2 for p, q in zip(PAL[a], PAL[b]))


def convert():
    bitmap = bytearray(8000)
    screen = bytearray(1000)
    colour = bytearray(1000)
    cell_role = {}
    reduced = 0
    for cy in range(25):
        for cx in range(40):
            px = [(pix[cy * 8 + r][cx * 4 + c], role[cy * 8 + r][cx * 4 + c])
                  for r in range(8) for c in range(4)]
            roles = [r for _, r in px if r]
            chosen = max(set(roles), key=lambda r: PRIORITY[r]) if roles else None
            anim = None
            if chosen:
                anim = Counter(c for c, r in px if r == chosen).most_common(1)[0][0]
                cell_role[cy * 40 + cx] = (chosen, anim)
            stat = Counter(c for c, r in px if c != BG and not (chosen and r == chosen))
            slots = 2 if chosen else 3
            remap = {}
            while len(stat) > slots:
                reduced += 1
                worst = min(stat, key=lambda c: stat[c])
                rest = [c for c in stat if c != worst] + [BG]
                to = min(rest, key=lambda c: dist(c, worst))
                remap[worst] = to
                if to != BG:
                    stat[to] += stat[worst]
                del stat[worst]
                for k in list(remap):
                    if remap[k] == worst:
                        remap[k] = to
            order = [c for c, _ in stat.most_common()]
            if chosen:
                c11 = anim
                hi = order[0] if len(order) > 0 else BG
                lo = order[1] if len(order) > 1 else BG
            else:
                c11 = order[0] if len(order) > 0 else BG
                hi = order[1] if len(order) > 1 else BG
                lo = order[2] if len(order) > 2 else BG
            screen[cy * 40 + cx] = (hi << 4) | lo
            colour[cy * 40 + cx] = c11
            for r in range(8):
                byte = 0
                for c in range(4):
                    col, ro = px[r * 4 + c]
                    if ro == chosen and chosen:
                        bits = 3
                    else:
                        col = remap.get(col, col)
                        if col == BG:
                            bits = 0
                        elif chosen is None and col == c11:
                            bits = 3
                        elif col == hi:
                            bits = 1
                        elif col == lo:
                            bits = 2
                        else:
                            bits = 0
                    byte |= bits << (6 - 2 * c)
                bitmap[(cy * 40 + cx) * 8 + r] = byte
    return bitmap, screen, colour, cell_role, reduced


def render(bitmap, screen, colour, scale=3):
    from PIL import Image
    im = Image.new("RGB", (320, 200))
    p = im.load()
    for cy in range(25):
        for cx in range(40):
            i = cy * 40 + cx
            cols = [BG, screen[i] >> 4, screen[i] & 15, colour[i]]
            for r in range(8):
                b = bitmap[i * 8 + r]
                for c in range(4):
                    v = (b >> (6 - 2 * c)) & 3
                    rgb = PAL[cols[v]]
                    p[cx * 8 + c * 2, cy * 8 + r] = rgb
                    p[cx * 8 + c * 2 + 1, cy * 8 + r] = rgb
    return im.resize((320 * scale, 200 * scale), Image.NEAREST)


# ---------------------------------------------------------------- sprites
FLAKES = {
    "dot": ["#"],
    "dot2": ["##"],
    "plus": [".#.", "###", ".#."],
    "x": ["#.#", ".#.", "#.#"],
    "star": ["..#..", "#.#.#", ".###.", "#.#.#", "..#.."],
    "big": ["...#...", ".#.#.#.", "..###..", "#######", "..###..", ".#.#.#.", "...#..."],
}


def sprite(parts):
    grid = [[0] * 24 for _ in range(21)]
    for name, x, y in parts:
        for dy, row in enumerate(FLAKES[name]):
            for dx, ch in enumerate(row):
                if ch == "#" and 0 <= x + dx < 24 and 0 <= y + dy < 21:
                    grid[y + dy][x + dx] = 1
    data = bytearray(64)
    for y in range(21):
        for b in range(3):
            v = 0
            for i in range(8):
                v = (v << 1) | grid[y][b * 8 + i]
            data[y * 3 + b] = v
    return data, grid


def make_sprites():
    rng = random.Random(21)
    imgs = []
    layers = [  # (shapes, how many per image)
        (["dot", "dot", "dot2", "dot"], 5),
        (["plus", "x", "dot2"], 3),
        (["star", "big"], 2),
    ]
    for shapes, n in layers:
        for k in range(4):
            parts = []
            for i in range(n):
                name = shapes[(k + i) % len(shapes)]
                w = len(FLAKES[name][0])
                h = len(FLAKES[name])
                x = rng.randrange(i * 24 // n, max(i * 24 // n + 1, (i + 1) * 24 // n - w + 1))
                y = rng.randrange(0, 21 - h)
                parts.append((name, x, y))
            if n <= 2:   # the near flakes get a small companion
                parts.append(("dot", (parts[0][1] + 12) % 22, (parts[0][2] + 9) % 20))
            imgs.append(sprite(parts))
    return imgs


# ------------------------------------------------------------ scroll font
def glyph_cells(ch):
    """A character of the scroll text: 8 fat pixels wide (two cells), 16
    lines (rows 23 and 24). Bold 5x7 face, each dot two lines tall; top
    half in the screen-RAM colour (01), bottom half in the colour-RAM
    colour (11), a shadow (10) down and to the right."""
    g = [[0] * 8 for _ in range(16)]
    on = [[False] * 8 for _ in range(16)]
    for fy, row in enumerate(FONT[ch]):
        for fx, b in enumerate(row):
            if b == "#":
                for dy in range(2):
                    for dx in (0, 1):            # bold
                        on[fy * 2 + dy][1 + fx + dx] = True
    for y in range(16):
        for x in range(8):
            if on[y][x]:
                g[y][x] = 1 if y < 6 else 3
            elif y > 0 and x > 0 and on[y - 1][x - 1]:
                g[y][x] = 2
    out = bytearray()
    for cell in range(2):
        for y in range(16):
            v = 0
            for c in range(4):
                v = (v << 2) | g[y][cell * 4 + c]
            out.append(v)
    return out


# Lines of rows 23 and 24 that ever hold a pixel of the scroll text:
# glyph lines 0..14 (14 is the shadow of line 13).
SCROLL_LINES = [(23, l) for l in range(8)] + [(24, l) for l in range(7)]


def shift_code():
    """The coarse step of the scroller, unrolled: every line of the two
    rows moves one cell to the left."""
    out = ["; generated by xmasgen.py - do not edit",
           ".export scroll_shift, scroll_newcol",
           ".import glyph_lo, glyph_hi",
           ".importzp zg",
           '.segment "CODE"',
           "scroll_shift:"]
    for row, line in SCROLL_LINES:
        base = 0xE000 + row * 320 + line
        for c in range(39):
            out.append("        lda $%04X" % (base + (c + 1) * 8))
            out.append("        sta $%04X" % (base + c * 8))
    out.append("        rts")
    out.append("")
    out.append("; Y = 0 or 16: which half of the glyph at (zg) goes into column 39")
    out.append("scroll_newcol:")
    for k, (row, line) in enumerate(SCROLL_LINES):
        base = 0xE000 + row * 320 + 39 * 8 + line
        glyph_line = (row - 23) * 8 + line
        out.append("        lda (zg),y")
        out.append("        sta $%04X" % base)
        out.append("        iny")
    out.append("        rts")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------- compress
def rle(data):
    """$00-$7F: n+1 literal bytes follow; $80-$FF: the next byte, n-$80+2 times."""
    out = bytearray()
    i = 0
    lit = bytearray()

    def flush():
        nonlocal lit
        while lit:
            chunk = lit[:128]
            out.append(len(chunk) - 1)
            out.extend(chunk)
            lit = lit[128:]
    while i < len(data):
        j = i
        while j < len(data) and data[j] == data[i] and j - i < 129:
            j += 1
        if j - i >= 3:
            flush()
            out.append(0x80 + (j - i) - 2)
            out.append(data[i])
            i = j
        else:
            lit.append(data[i])
            i += 1
    flush()
    return out


# ------------------------------------------------------------------ emit
def bytes_lines(data, per=16):
    return "".join("    .byte " + ",".join("$%02X" % b for b in data[o:o + per]) + "\n"
                   for o in range(0, len(data), per))


def main():
    random.seed(1)
    draw_sky()
    draw_moon()
    draw_hills()
    shapes = draw_tree()
    bulbs, taken = draw_lights(shapes)
    baubles = draw_baubles(shapes, taken)
    draw_ground()
    draw_presents()
    draw_star()
    draw_title()
    bitmap, screen, colour, cell_role, reduced = convert()

    groups = {}
    for idx, (r, c) in sorted(cell_role.items()):
        groups.setdefault(r, []).append((idx, c))
    # the bulbs in garland order (as drawn), the rest by position
    bulb_cells = [cy * 40 + cx for cx, cy in bulbs if cell_role.get(cy * 40 + cx, ("",))[0] == "bulb"]

    imgs = make_sprites()
    glyph_data = bytearray()
    for ch in GLYPHS:
        glyph_data += glyph_cells(ch)
    text = [GLYPHS.index(ch) for ch in TEXT] + [0xFF]

    packed = rle(bytes(bitmap))

    path = os.path.join(HERE, "xmas_assets.s")
    with open(path, "w") as f:
        f.write("; generated by xmasgen.py - do not edit\n")
        f.write(".export bitmap_rle, screen_src, colour_src, sprite_data, fade_tab, sway_tab\n")
        f.write(".export glyph_lo, glyph_hi, glyph_data, scroll_text, t0_bycol, t1_bycol\n")
        for r in ("bulb", "bauble", "star", "ray", "sky", "window", "t0", "t1"):
            f.write(".export %s_lo, %s_hi, %s_col\n" % (r, r, r))
        f.write('.segment "RODATA"\n')
        f.write("fade_tab:\n" + bytes_lines(fade_table()))
        sway = []
        for amp in (2, 5, 9):          # far, middle, near: pixels each way
            sway += [int(round(amp * math.sin(2 * math.pi * i / 64))) & 0xFF for i in range(64)]
        f.write("sway_tab:\n" + bytes_lines(sway))
        f.write("bitmap_rle:\n" + bytes_lines(packed))
        f.write("screen_src:\n" + bytes_lines(screen))
        f.write("colour_src:\n" + bytes_lines(colour))
        f.write("sprite_data:\n")
        for d, _ in imgs:
            f.write(bytes_lines(d))
        f.write("glyph_data:\n" + bytes_lines(glyph_data))
        f.write("glyph_lo:\n" + bytes_lines([(i * 32) & 0xFF for i in range(len(GLYPHS))]))
        f.write("glyph_hi:\n" + bytes_lines([(i * 32) >> 8 for i in range(len(GLYPHS))]))
        f.write("scroll_text:\n" + bytes_lines(text))
        for r in ("bulb", "bauble", "star", "ray", "sky", "window", "t0", "t1"):
            cells = groups.get(r, [])
            if r == "bulb":
                byidx = dict(cells)
                cells = [(i, byidx[i]) for i in bulb_cells] + [(i, c) for i, c in cells if i not in bulb_cells]
            addrs = [0xD800 + i for i, _ in cells]
            f.write("%s_lo:\n" % r + bytes_lines([a & 0xFF for a in addrs] or [0]))
            f.write("%s_hi:\n" % r + bytes_lines([a >> 8 for a in addrs] or [0]))
            f.write("%s_col:\n" % r + bytes_lines([c for _, c in cells] or [0]))
        # the title glint walks by column: for each screen column, the index
        # of its cell in t0 (row 0) and in t1 (row 1), $FF for none
        for r, row in (("t0", 0), ("t1", 1)):
            bycol = [0xFF] * 40
            for k, (i, _) in enumerate(groups.get(r, [])):
                assert i // 40 == row and bycol[i % 40] == 0xFF, (r, i)
                bycol[i % 40] = k
            f.write("%s_bycol:\n" % r + bytes_lines(bycol))
    with open(os.path.join(HERE, "xmas_assets.inc"), "w") as f:
        f.write("; generated by xmasgen.py - do not edit\n")
        for r in ("bulb", "bauble", "star", "ray", "sky", "window", "t0", "t1"):
            f.write("N_%s = %d\n" % (r.upper(), len(groups.get(r, []))))
        f.write("N_SPRITES = %d\n" % len(imgs))
        f.write(".import bitmap_rle, screen_src, colour_src, sprite_data, fade_tab, sway_tab\n")
        f.write(".import glyph_lo, glyph_hi, glyph_data, scroll_text, t0_bycol, t1_bycol\n")
        for r in ("bulb", "bauble", "star", "ray", "sky", "window", "t0", "t1"):
            f.write(".import %s_lo, %s_hi, %s_col\n" % (r, r, r))
    with open(os.path.join(HERE, "xmas_shift.s"), "w") as f:
        f.write(shift_code())

    print("scene: %d cells reduced to fit; bitmap %d bytes packed to %d" % (reduced, len(bitmap), len(packed)))
    print("animated cells:", {r: len(v) for r, v in groups.items()})
    print("sprites: %d, glyphs: %d, text: %d chars" % (len(imgs), len(GLYPHS), len(TEXT)))

    if "--preview" in sys.argv:
        d = sys.argv[sys.argv.index("--preview") + 1]
        os.makedirs(d, exist_ok=True)
        render(bitmap, screen, colour).save(os.path.join(d, "scene.png"))
        from PIL import Image
        sheet = Image.new("RGB", (len(imgs) * 26 * 4, 23 * 4), (20, 20, 60))
        p = sheet.load()
        for k, (_, g) in enumerate(imgs):
            for y in range(21):
                for x in range(24):
                    if g[y][x]:
                        for a in range(4):
                            for b in range(4):
                                p[(k * 26 + x + 1) * 4 + a, (y + 1) * 4 + b] = (255, 255, 255)
        sheet.save(os.path.join(d, "flakes.png"))
        print("preview in", d)


if __name__ == "__main__":
    main()
