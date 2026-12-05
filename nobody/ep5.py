"""NOBODY - Episode V: The Archive.

North, past the last of the cables, the sea goes dark, and the Archive keeps
the dead: every mind that was ever uploaded and then let go, asleep in cold
storage. Circe sent you here to ask Tiresias the way home.

- The intake only lets in the dead. It asks for a name: give it the one
  that is on no record.
- Elpenor came in with Circe's program inside him and was filed as a
  number. Give him his name back.
- Pour the warmth of Circe's two cells into the trench, and the dead come to
  drink it. Hold them back with a firewall: nobody drinks before Tiresias,
  not even your mother.
- Take nothing from the Archive, and don't stay too long.
- Then the Sirens: talk to your men while they can hear you, mute their
  implants, and lock your own hands to the console. Hands last.
"""
import math
import random

from art import ellipse, dots, neon_text, text_width, persp
from nb import (Pic, BLACK, BLUE, LBLUE, WHITE, CYAN, ORANGE, PURPLE, PINK, YELLOW, LGREY,
                W_DIR, In, Here, Carry, NotCarry, Flag, NoFlag, CntEq,
                Msg, Goto, Put, Set, Clr, Inc, Score, Die, Win, ShowPic, RoomPic)

EP = 5
SX = 0.62                       # fat pixels: x scale for anything round
COLD = (BLACK, BLUE, LBLUE, WHITE)


# ------------------------------------------------------------- drawing

def water(p, y0, y1, pen, seed, n=4, x0=0, x1=159, step=4):
    rnd = random.Random(seed)
    for y in range(y0, y1, step):
        for _ in range(n):
            x = rnd.randint(x0, x1 - 6)
            p.seg(x, y, x + rnd.randint(2, 10), y, pen=pen)


def figure(p, x, y, s, pen, arms=None, coat=True):
    """A standing figure, feet at (x, y), about 40*s tall, seen from the front.
    arms: None (at the sides), "up" (reaching forward and up), "out"."""
    hy = y - 36 * s
    p.poly(ellipse(x, hy, 2.6 * s, 4 * s, 10), pen=pen)
    sh = y - 30 * s
    p.poly([(x - 4 * s, y), (x - 4.5 * s, sh + 2 * s), (x - 1.5 * s, sh), (x + 1.5 * s, sh),
            (x + 4.5 * s, sh + 2 * s), (x + 4 * s, y)], pen=pen)
    if coat:
        p.seg(x, sh + 1 * s, x, y, pen=pen)
    if arms == "up":
        p.seg(x - 4.5 * s, sh + 2 * s, x - 7 * s, sh - 8 * s, pen=pen)
        p.seg(x + 4.5 * s, sh + 2 * s, x + 7 * s, sh - 8 * s, pen=pen)
    elif arms == "out":
        p.seg(x - 4.5 * s, sh + 2 * s, x - 9 * s, sh + 8 * s, pen=pen)
        p.seg(x + 4.5 * s, sh + 2 * s, x + 9 * s, sh + 8 * s, pen=pen)
    else:
        p.seg(x - 4.5 * s, sh + 2 * s, x - 5.5 * s, sh + 16 * s, pen=pen)
        p.seg(x + 4.5 * s, sh + 2 * s, x + 5.5 * s, sh + 16 * s, pen=pen)


def tower(p, cx, top, base, w, pen):
    """A cooling tower: a waisted hyperboloid outline."""
    l, r = [], []
    for i in range(9):
        t = i / 8
        y = top + (base - top) * t
        k = w * (0.7 + 0.5 * (2 * t - 0.8) ** 2)
        l.append((cx - k, y))
        r.append((cx + k, y))
    p.poly(l, pen=pen).poly(r, pen=pen)
    p.seg(l[0][0], top, r[0][0], top, pen=pen)


def wall_lights(p, x0, y0, x1, y1, pen, seed, n):
    rnd = random.Random(seed)
    for _ in range(n):
        p.plot(rnd.randint(x0, x1), rnd.randint(y0, y1), pen=pen)


def racks(p, vp, pen, light, seed, near=36, top=6, bot=176, n_lights=90, depth=0.9):
    """Two rows of storage racks either side of an aisle, going away to vp."""
    rnd = random.Random(seed)
    for side in (-1, 1):
        nx = 80 + side * (80 - near)
        # the near ends of the racks: shelves running off the edge of the picture
        edge = 0 if side < 0 else 159
        for k in range(9):
            y = top + 8 + k * (bot - top - 8) / 8
            p.seg(edge, y, nx, y, pen=pen)
        # uprights going back
        for t in (0.0, 0.28, 0.48, 0.62, 0.72, 0.79, 0.84, 0.87):
            a = persp(vp, (nx, top), t)
            b = persp(vp, (nx, bot), t)
            p.seg(a[0], a[1], b[0], b[1], pen=pen)
        # shelves going back
        for k in range(9):
            y = top + 8 + k * (bot - top - 8) / 8
            a = persp(vp, (nx, y), 0.0)
            b = persp(vp, (nx, y), depth)
            p.seg(a[0], a[1], b[0], b[1], pen=pen)
        # one light per mind
        for _ in range(n_lights // 2):
            t = rnd.random() ** 0.7 * depth
            k = rnd.randint(0, 7) + 0.5
            y = top + 8 + k * (bot - top - 8) / 8
            q = persp(vp, (nx, y), t)
            p.plot(q[0], q[1], pen=light)
        for _ in range(14):
            q = (rnd.randint(0, int(nx)) if side < 0 else rnd.randint(int(nx), 159),
                 rnd.randint(top + 4, bot))
            p.plot(q[0], q[1], pen=light)


def trench(p, vp, pen, glow=None):
    """The cable trench down the aisle, and the old socket at its near end."""
    for x0 in (70, 90):
        a = persp(vp, (x0, 199), 0.0)
        b = persp(vp, (x0, 199), 0.85)
        p.seg(a[0], a[1], b[0], b[1], pen=pen)
    if glow is not None:
        for t in (0.05, 0.15, 0.27, 0.4, 0.55, 0.7):
            a = persp(vp, (72, 199), t)
            b = persp(vp, (88, 199), t)
            p.seg(a[0], a[1], b[0], b[1], pen=glow)
        p.rect(72, 186, 88, 199, pen=glow, dither=True)


def socket(p, pen, ice):
    p.rect(68, 178, 92, 192, pen=0)
    p.poly([(68, 178), (92, 178), (92, 192), (68, 192)], pen=pen, closed=True)
    p.seg(74, 183, 74, 187, pen=pen).seg(86, 183, 86, 187, pen=pen)
    for x in range(69, 92, 3):
        p.seg(x, 178, x, 179 + (x * 7) % 4, pen=ice)


# ------------------------------------------------------------- pictures

def pic_card():
    p = Pic("archive").pal(*COLD)
    dots(p, 14, 0, 0, 159, 60, pen=1, seed=2)
    x0 = (160 - text_width("V", 4, 2)) // 2
    neon_text(p, "V", x0, 6, 4, 4, 2, core=3, halo=1)
    # the Archive: a black wall in the ice, towers breathing fog
    hz = 132
    for cx, top in ((34, 40), (56, 48), (104, 46), (126, 38)):
        tower(p, cx, top, 72, 6, 2)
        for k in range(4):
            y = top - 6 - k * 7
            p.rect(cx - 6 + k * 3, y - 4, cx + 6 + k * 4, y, pen=1, dither=True)
    p.rect(14, 70, 146, hz, pen=0)
    p.poly([(14, hz), (14, 70), (146, 70), (146, hz)], pen=2)
    for x in range(30, 146, 16):
        p.seg(x, 72, x, hz - 2, pen=1)
    wall_lights(p, 16, 74, 144, hz - 4, 2, 7, 60)
    p.rect(76, 118, 84, hz, pen=3)
    # ice and black water
    p.seg(0, hz, 159, hz, pen=2)
    for x0, y0, w in ((4, 140, 26), (60, 146, 18), (110, 138, 30), (24, 166, 34), (96, 172, 40)):
        p.poly([(x0, y0), (x0 + w * 0.3, y0 - 3), (x0 + w, y0 - 2), (x0 + w * 0.8, y0 + 3),
                (x0 + 2, y0 + 2)], pen=3, closed=True)
    water(p, 136, 200, 1, 4, n=2, step=5)
    # the ship, small, coming in
    p.poly([(56, 186), (60, 192), (98, 192), (106, 184), (56, 186)], pen=3)
    p.seg(78, 186, 78, 166, pen=3).seg(78, 168, 92, 184, pen=1)
    return p


def pic_arrival():
    p = Pic("arrival").pal(*COLD)
    hz = 120
    # the wall: no top you can see
    p.rect(8, 0, 152, hz, pen=0)
    for x in range(8, 153, 12):
        p.seg(x, 0, x, hz, pen=1)
    for y in range(10, hz, 22):
        p.seg(8, y, 152, y, pen=1)
    wall_lights(p, 10, 2, 150, hz - 6, 2, 3, 70)
    # fog from the vents, the lit door
    p.rect(0, 34, 159, 46, pen=1, dither=True)
    p.rect(74, 96, 86, hz, pen=3)
    p.poly([(72, hz), (72, 94), (88, 94), (88, hz)], pen=2)
    # the ice quay
    p.seg(0, hz, 159, hz, pen=2)
    p.poly([(0, 128), (40, 124), (120, 124), (159, 128)], pen=2)
    water(p, 132, 150, 1, 9, n=3)
    # the bow, from the stern
    bow = (80, 128)
    for side in (0, 159):
        p.glow([(side, 170), bow], core=3, halo=1)
    for x0 in range(-30, 200, 22):
        q = persp(bow, (x0, 199), 0.62)
        p.seg(x0, 199, q[0], q[1], pen=1)
    # the cells under a tarpaulin
    for cx in (66, 94):
        p.rect(cx - 9, 156, cx + 9, 176, pen=0)
        p.poly([(cx - 9, 176), (cx - 9, 160), (cx - 6, 156), (cx + 6, 156), (cx + 9, 160),
                (cx + 9, 176)], pen=3)
        p.seg(cx - 4, 162, cx + 4, 162, pen=2)
    p.poly([(52, 178), (58, 152), (80, 148), (104, 152), (108, 178)], pen=1)
    # men at the oars, not looking
    for x, y in ((20, 176), (34, 186), (128, 178), (142, 188)):
        p.poly(ellipse(x, y, 2.5, 4, 8), pen=2)
        p.poly([(x - 4, y + 12), (x, y + 4), (x + 4, y + 12)], pen=2)
    return p


def pic_door():
    p = Pic("door").pal(BLACK, BLUE, CYAN, WHITE)
    # the wall, close up
    for x in range(0, 160, 20):
        p.seg(x, 0, x, 150, pen=1)
    for y in range(12, 150, 26):
        p.seg(0, y, 159, y, pen=1)
    p.rect(0, 0, 159, 10, pen=1, dither=True)
    # the door: frosted steel
    p.rect(40, 40, 104, 150, pen=0)
    p.poly([(40, 150), (40, 40), (104, 40), (104, 150)], pen=3)
    p.poly([(44, 150), (44, 44), (100, 44), (100, 150)], pen=1)
    p.seg(72, 44, 72, 150, pen=1)
    rnd = random.Random(5)
    for _ in range(40):
        x, y = rnd.randint(46, 98), rnd.randint(46, 148)
        p.seg(x, y, x + rnd.randint(1, 3), y + rnd.randint(-2, 2), pen=2)
    for x in range(41, 104, 3):
        p.seg(x, 40, x, 42 + (x * 5) % 7, pen=3)
    # the screen beside it
    p.rect(114, 70, 140, 96, pen=0)
    p.poly([(114, 70), (140, 70), (140, 96), (114, 96)], pen=3, closed=True)
    p.seg(118, 76, 136, 76, pen=2).seg(118, 81, 132, 81, pen=2).seg(118, 86, 128, 86, pen=2)
    p.rect(130, 85, 132, 89, pen=3)
    # the quay
    p.seg(0, 150, 159, 150, pen=2)
    for x0 in range(-80, 260, 24):
        p.seg(80 + (x0 - 80) * 0.25, 150, x0, 199, pen=1)
    for y in (158, 170, 188):
        p.seg(0, y, 159, y, pen=1)
    # you, small, in front of it
    figure(p, 72, 186, 0.85, 3)
    return p


def intake(name, clear):
    p = Pic(name).pal(*COLD)
    vp = (96, 74)
    t_back = 0.78
    # ceiling and floor edges, the back wall, the arch in it
    for pt in ((0, 0), (159, 0), (0, 199), (159, 199)):
        q = persp(vp, pt, t_back)
        p.seg(pt[0], pt[1], q[0], q[1], pen=1)
    a, b = persp(vp, (0, 0), t_back), persp(vp, (159, 199), t_back)
    p.poly([(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])], pen=1, closed=True)
    ax, ay = vp[0], b[1]
    p.poly([(ax - 9, ay)] + ellipse(ax, ay - 18, 9, 10, 10, math.pi, 2 * math.pi) +
           [(ax + 9, ay)], pen=2)
    # the index: drawers on the right wall, floor to ceiling
    for t in (0.0, 0.12, 0.24, 0.35, 0.45, 0.54, 0.62, 0.69, 0.75):
        q0, q1 = persp(vp, (159, 6), t), persp(vp, (159, 178), t)
        p.seg(q0[0], q0[1], q1[0], q1[1], pen=1)
    for k in range(9):
        y = 6 + k * 21.5
        q0, q1 = persp(vp, (159, y), 0.0), persp(vp, (159, y), 0.75)
        p.seg(q0[0], q0[1], q1[0], q1[1], pen=1)
    for t, y in ((0.06, 60), (0.18, 120), (0.3, 30), (0.4, 150), (0.5, 90)):
        q = persp(vp, (159, y), t)
        p.plot(q[0] - 1, q[1], pen=3)
    # the counter along the left wall: its top and its front
    tc = 0.7
    ft0, ft1 = (46, 130), persp(vp, (46, 130), tc)
    fb0, fb1 = (46, 199), persp(vp, (46, 199), tc)
    wt1 = persp(vp, (0, 130), tc)
    p.poly([(0, 130), ft0, ft1, wt1], pen=2)
    p.poly([ft0, fb0], pen=2).poly([ft1, fb1], pen=2).poly([fb0, fb1], pen=1)
    for t in (0.2, 0.4, 0.55):
        q0, q1 = persp(vp, (46, 130), t), persp(vp, (46, 199), t)
        p.seg(q0[0], q0[1] + 3, q1[0], q1[1] - 3, pen=1)
    # the terminal on it, glowing
    p.rect(10, 100, 34, 122, pen=0)
    p.poly([(10, 100), (34, 100), (34, 122), (10, 122)], pen=3, closed=True)
    p.rect(13, 103, 31, 119, pen=2, dither=True)
    p.poly([(18, 122), (14, 129), (32, 129), (28, 122)], pen=2)
    # frost
    dots(p, 50, 0, 0, 159, 199, pen=3, seed=17)
    # Elpenor, in front of the counter
    x, y, s = 72, 190, 1.5
    p.rect(int(x - 7 * s), int(y - 41 * s), int(x + 7 * s), y, pen=0)
    if clear:
        figure(p, x, y, s, 3)
        p.plot(x - 1, int(y - 37 * s), pen=3).plot(x + 1, int(y - 37 * s), pen=3)
    else:
        p.rect(int(x - 4 * s), int(y - 30 * s), int(x + 4 * s), y, pen=2, dither=True)
        p.rect(int(x - 2 * s), int(y - 40 * s), int(x + 2 * s), int(y - 32 * s), pen=2, dither=True)
        figure(p, x, y, s, 2)
    return p


def stacks(name, dead):
    p = Pic(name).pal(BLACK, BLUE, LBLUE, ORANGE if dead else WHITE)
    vp = (80, 70)
    racks(p, vp, 1, 2 if not dead else 1, 23)
    # ceiling and floor
    for pt in ((44, 6), (116, 6)):
        q = persp(vp, pt, 0.87)
        p.seg(pt[0], pt[1], q[0], q[1], pen=1)
    trench(p, vp, 1 if dead else 2, glow=3 if dead else None)
    if not dead:
        dots(p, 40, 0, 0, 159, 199, pen=3, seed=31)
        socket(p, 2, 3)
        # the open drawer, glinting
        q0, q1 = persp(vp, (36, 120), 0.0), persp(vp, (36, 120), 0.12)
        p.rect(q1[0] - 8, q1[1] - 4, q1[0] + 2, q1[1] + 2, pen=0)
        p.poly([(q1[0] - 8, q1[1] + 2), (q1[0] - 8, q1[1] - 4), (q1[0] + 2, q1[1] - 4),
                (q1[0] + 2, q1[1] + 2)], pen=2, closed=True)
        p.plot(q1[0] - 4, q1[1] - 1, pen=3).plot(q1[0] - 2, q1[1] - 2, pen=3)
        return p
    # the dead, crowding down the aisle to the warmth: back rows first
    rnd = random.Random(7)
    rows = [(0.72, 7, 0.32, 104), (0.55, 6, 0.48, 118), (0.36, 5, 0.72, 138), (0.12, 4, 1.05, 164)]
    for t, n, s, y in rows:
        half = (persp(vp, (124, 199), t)[0] - 80) * 0.95
        for i in range(n):
            x = 80 - half + (2 * half) * (i + 0.5) / n + rnd.uniform(-2, 2)
            yy = y + rnd.uniform(-2, 2)
            p.rect(x - 5 * s, yy - 41 * s, x + 5 * s, yy, pen=0)
            figure(p, x, yy, s, 2, arms="up" if (i + n) % 3 == 0 else None)
            if s > 0.6:
                p.plot(x - 1, yy - 37 * s, pen=3).plot(x + 1, yy - 37 * s, pen=3)
    # the cells in the trench, glowing
    p.rect(62, 176, 98, 199, pen=0)
    for cx in (70, 90):
        p.poly([(cx - 6, 199), (cx - 6, 182), (cx - 4, 178), (cx + 4, 178), (cx + 6, 182),
                (cx + 6, 199)], pen=3)
        p.rect(cx - 3, 186, cx + 3, 196, pen=3, dither=True)
    p.seg(76, 186, 84, 186, pen=3)
    # the firewall: a line of light across the aisle
    p.glow([(24, 170), (136, 170)], core=3, halo=1)
    return p


def pic_tiresias():
    p = Pic("tiresias").pal(BLACK, BLUE, WHITE, ORANGE)
    # racks behind him, dim
    for x in (6, 22, 138, 154):
        p.seg(x, 0, x, 150, pen=1)
    for y in range(10, 150, 18):
        p.seg(0, y, 26, y, pen=1).seg(134, y, 159, y, pen=1)
    # the hood and the coat of manuals
    cx, cy = 72, 62
    p.poly(ellipse(cx, cy - 2, 26 * SX, 30, 18, math.pi * 0.95, math.pi * 2.05), pen=1)
    p.poly([(cx - 16, cy + 10), (cx - 34, 112), (cx - 44, 199)], pen=2)
    p.poly([(cx + 16, cy + 10), (cx + 34, 112), (cx + 44, 199)], pen=2)
    rnd = random.Random(4)
    for _ in range(16):
        x = rnd.randint(cx - 40, cx + 34)
        y = rnd.randint(118, 186)
        w, h = rnd.randint(6, 10), rnd.randint(8, 12)
        p.poly([(x, y), (x + w, y - 2), (x + w + 1, y + h - 2), (x + 1, y + h)], pen=1, closed=True)
        p.seg(x + 2, y + 3, x + w - 1, y + 2, pen=1)
    # the face: old, blind, eyes shut, lit from below
    p.poly(ellipse(cx, cy, 13 * SX * 1.3, 17, 16), pen=2)
    for k in (-1, 1):
        ex = cx + k * 5
        p.poly([(ex - 3, cy - 4), (ex, cy - 3), (ex + 3, cy - 4)], pen=2)
        p.seg(ex - 3, cy - 8, ex + 3, cy - 9 + (k > 0) * 1, pen=2)
    p.poly([(cx, cy - 4), (cx - 1, cy + 4), (cx + 2, cy + 5)], pen=2)
    p.seg(cx - 4, cy + 9, cx + 4, cy + 9, pen=3)
    # the long beard
    for k in range(-4, 5):
        x0 = cx + k * 2.2
        p.poly([(x0, cy + 11 + abs(k)), (x0 + math.sin(k) * 2, cy + 30),
                (x0 + k * 0.8, cy + 50 - abs(k) * 2)], pen=2)
    # his hands on the cane, the cane lit at the tip
    hx = 116
    p.seg(hx, 30, hx - 3, 199, pen=2)
    p.glow([(hx - 1, 20), (hx + 1, 30)], core=3, halo=1)
    p.poly(ellipse(hx - 1, 104, 4, 5, 8), pen=2)
    p.poly([(cx + 30, 110), (hx - 4, 104)], pen=2)
    # the warmth of the trench under him
    for y, w in ((186, 70), (192, 80), (198, 90)):
        p.seg(cx - w * 0.6, y, cx + w * 0.6, y, pen=3)
    p.rect(cx - 30, 178, cx + 30, 184, pen=3, dither=True)
    return p


def pic_mother():
    p = Pic("anticlea").pal(*COLD)
    for x in (8, 24, 136, 152):
        p.seg(x, 0, x, 199, pen=1)
    for y in range(8, 200, 16):
        p.seg(0, y, 30, y, pen=1).seg(130, y, 159, y, pen=1)
    # three times you reach for her: two afterimages, fading
    for dx, pen in ((-26, 1), (26, 1), (0, 3)):
        x, top = 80 + dx, 40
        if pen == 3:
            p.rect(x - 22, top - 6, x + 22, 199, pen=0)
        p.poly(ellipse(x, top + 14, 10 * SX * 1.3, 13, 14), pen=pen)
        p.poly(ellipse(x + 1, top, 5 * SX * 1.3, 5, 10), pen=pen)           # the grey bun
        p.poly([(x - 18, top + 44), (x - 8, top + 30), (x + 8, top + 30), (x + 18, top + 44)],
               pen=pen)
        if pen != 3:
            continue
        p.poly([(x - 18, top + 44), (x - 20, 199)], pen=pen).poly([(x + 18, top + 44), (x + 20, 199)],
                                                                   pen=pen)
        p.poly([(x - 8, top + 30), (x, top + 50), (x + 8, top + 30)], pen=pen)  # the collar
        p.seg(x, top + 50, x, 199, pen=pen)
        p.plot(x - 4, top + 13, pen=3).plot(x + 4, top + 13, pen=3)
        p.seg(x - 2, top + 20, x + 2, top + 20, pen=3)
        # her hands, held out to you
        for k in (-1, 1):
            p.poly([(x + k * 18, top + 46), (x + k * 26, top + 72), (x + k * 30, top + 84)], pen=3)
            p.poly(ellipse(x + k * 31, top + 88, 3, 5, 8), pen=3)
            for f in range(3):
                p.seg(x + k * (30 + f), top + 92, x + k * (30 + f * 2), top + 97, pen=3)
    # the buttons on the blue coat
    for y in (110, 126, 142):
        p.plot(83, y, pen=2)
    return p


def pic_bridge():
    p = Pic("bridge").pal(BLACK, BLUE, PURPLE, LGREY)
    # the windows: stars, and the sea flat as glass
    hz = 70
    dots(p, 26, 0, 4, 159, hz - 6, pen=3, seed=12)
    p.seg(0, hz, 159, hz, pen=1)
    for y in range(hz + 4, 108, 5):
        p.seg(0, y, 159, y, pen=1)
    for x in (0, 52, 108, 159):
        p.seg(x, 0, x, 108, pen=3)
    p.seg(0, 0, 159, 0, pen=3).seg(0, 108, 159, 108, pen=3)
    p.seg(80, 108, 80, 30, pen=2).seg(68, 44, 92, 44, pen=2)       # the mast, ahead
    # the console
    p.rect(0, 110, 159, 199, pen=0)
    p.poly([(0, 132), (24, 116), (136, 116), (159, 132)], pen=3)
    p.seg(0, 132, 159, 132, pen=3)
    for x0 in (30, 108):
        p.rect(x0, 119, x0 + 22, 129, pen=2, dither=True)
    # the wheel
    w = ellipse(80, 160, 18 * SX * 1.3, 18, 18)
    p.poly(w, pen=3)
    p.poly(ellipse(80, 160, 4 * SX * 1.3, 4, 10), pen=3)
    for a in range(0, 360, 60):
        r = math.radians(a)
        p.seg(80 + 4 * SX * 1.3 * math.cos(r), 160 + 4 * math.sin(r),
              80 + 22 * SX * 1.3 * math.cos(r), 160 + 22 * math.sin(r), pen=3)
    p.seg(80, 178, 80, 199, pen=1)
    # the grips, either side of the wheel, open
    for gx in (40, 120):
        p.poly(ellipse(gx, 150, 6 * SX * 1.3, 6, 12, math.pi * 0.15, math.pi * 1.85), pen=3)
        p.rect(gx - 3, 156, gx + 3, 170, pen=1)
        p.seg(gx, 170, gx, 199, pen=1)
    # the comms rack on the right, its lights
    p.poly([(144, 199), (144, 140), (159, 140)], pen=2)
    for y in range(146, 196, 8):
        p.plot(150, y, pen=2).plot(154, y, pen=3)
    # Eurylochus and Perimedes at the windows
    for x in (18, 140):
        p.rect(x - 6, 62, x + 6, 108, pen=0)
        p.poly(ellipse(x, 70, 3, 5, 8), pen=2)
        p.poly([(x - 6, 108), (x - 5, 80), (x, 76), (x + 5, 80), (x + 6, 108)], pen=2)
    return p


def pic_sirens():
    p = Pic("sirens").pal(BLACK, PURPLE, PINK, YELLOW)
    hz = 126
    dots(p, 20, 0, 0, 159, 60, pen=1, seed=6)
    # the broadcast, ring after ring
    tx, ty = 80, 26
    for r in (16, 28, 42, 58, 76):
        for a0, a1 in ((math.pi * 0.62, math.pi * 1.2), (math.pi * 1.8, math.pi * 2.38)):
            p.poly(ellipse(tx, ty, r * SX * 1.2, r, 10, a0, a1), pen=2 if r < 50 else 1)
    # the tower: a lattice mast on the reef
    p.seg(tx - 2, ty, tx - 12, hz - 8, pen=2).seg(tx + 2, ty, tx + 12, hz - 8, pen=2)
    for k in range(9):
        y0 = ty + 10 + k * 10
        w0 = 2 + (y0 - ty) * 10 / (hz - 8 - ty)
        w1 = 2 + (y0 + 10 - ty) * 10 / (hz - 8 - ty)
        p.seg(tx - w0, y0, tx + w1, y0 + 10, pen=1).seg(tx + w0, y0, tx - w1, y0 + 10, pen=1)
    p.seg(tx - 16, ty + 4, tx + 16, ty + 4, pen=2)
    # the Sirens on the crossbar: birds with women's faces, long hair
    for sx_, f in ((tx - 13, -1), (tx + 13, 1)):
        by = ty + 4
        p.poly(ellipse(sx_, by - 6, 3.5, 6, 10), pen=3)                      # body
        p.poly(ellipse(sx_, by - 15, 2.2, 3.5, 8), pen=3)                    # face
        p.poly([(sx_ - 2, by - 18), (sx_ - 3, by - 10), (sx_ - 2, by - 6)], pen=3)  # hair
        p.poly([(sx_, by - 8), (sx_ + f * 6, by - 18), (sx_ + f * 13, by - 22),
                (sx_ + f * 10, by - 12), (sx_ + f * 4, by - 4)], pen=3)      # a wing, half open
        p.seg(sx_ - 1, by, sx_ - 2, by + 2, pen=3).seg(sx_ + 1, by, sx_ + 2, by + 2, pen=3)
    # the reef, and the wrecks piled on it
    p.poly([(14, hz), (24, hz - 6), (36, hz - 4), (50, hz - 12), (66, hz - 8), (94, hz - 10),
            (110, hz - 6), (124, hz - 12), (138, hz - 4), (150, hz)], pen=1)
    for x0, y0, w, tilt, mast in ((20, hz - 4, 26, -6, 14), (44, hz - 10, 20, 5, 18),
                                  (98, hz - 8, 24, -5, 20), (122, hz - 6, 26, 7, 12)):
        p.poly([(x0, y0), (x0 + w, y0 + tilt), (x0 + w - 4, y0 + tilt + 6), (x0 + 3, y0 + 6),
                (x0, y0)], pen=2)
        mx = x0 + w // 2
        p.seg(mx, y0 + tilt // 2, mx + tilt, y0 + tilt // 2 - mast, pen=1)
    # the sea, flat as glass, and the tower in it
    p.seg(0, hz, 159, hz, pen=1)
    water(p, hz + 4, 200, 1, 21, n=2, step=6)
    for y in range(hz + 4, 196, 6):
        p.seg(tx - 2, y, tx + 2, y, pen=2)
    return p


# ---------------------------------------------------------------- world

INTRO = ("Circe told you the way. North, past the last of the cables, until the sea goes "
         "dark. For nine days you sail into the cold. The stars go out one by one; the "
         "water turns black and slow as oil; ice comes out of the fog and goes by, very "
         "close, without a sound. Nobody aboard says Elpenor's name.{p}"
         "Before you left, Circe had two power cells carried down to the ship: black, heavy "
         "as sheep, warm to the touch. \"The ram and the ewe,\" she said. \"The dead are "
         "cold. Pour that warmth into the trench, and they'll come to drink it. Hold them back "
         "with your deck, and let none of them drink before Tiresias.\" And Elpenor, she "
         "said, would ask you for something. Give it to him.{p}"
         "On the tenth day the Archive comes up out of the ice.")

DEAD_DRINK = ("They drink. All of them, all at once, with a sound like a tide going out, and "
              "in a breath the cells are cold and dark. Then they turn to the only warm thing "
              "left in the Archive, which is you.")


def define(W):
    W.pic(pic_card())
    W.pic(pic_arrival())
    W.pic(pic_door())
    W.pic(intake("intake", False))
    W.pic(intake("intake_named", True))
    W.pic(stacks("stacks", False))
    W.pic(stacks("stacks_dead", True))
    for f in (pic_tiresias, pic_mother, pic_bridge, pic_sirens):
        W.pic(f())
    W.card("archive", INTRO)

    # what this chapter shares with the others
    W.noun("deck", "cyberdeck", "slab")
    W.noun("respirator", "mask", "filter")
    W.noun("ship", "hull", "boat", "oars")
    W.noun("eurylochus")
    W.noun("men", "crew", "companions", "friends", "polites", "perimedes", "everyone",
           "everybody", "all", "sailors", "implants", "implant", "ears")
    W.noun("me", "myself", "self", "yourself", "odysseus", "ulysses")
    W.noun("nobody", "noman")
    W.noun("elpenor")
    W.noun("name", "names")
    W.noun("cells", "cell", "ram", "ewe", "battery", "batteries", "power", "tarpaulin", "tarp",
           "warmth")
    W.noun("archive", "wall", "towers", "fog", "ice", "quay")
    W.noun("door", "doors", "entrance", "gate")
    W.noun("screen", "panel", "display", "prompt", "cursor")
    W.noun("terminal", "keyboard", "counter", "index", "drawers", "catalogue", "records")
    W.noun("racks", "rack", "stacks", "storage", "frost", "minds")
    W.noun("trench", "pit", "cables", "cable", "floor", "channel")
    W.noun("socket", "port", "outlet")
    W.noun("keys", "key", "treasury", "treasure", "gold", "fortune", "accounts", "drawer",
           "priam")
    W.noun("dead", "ghosts", "ghost", "shades", "shade", "shapes", "shape", "crowd", "souls")
    W.noun("firewall", "barrier")
    W.noun("mother", "anticlea", "mum", "mom", "woman", "her", "she")
    W.noun("tiresias", "oracle", "prophet", "cane", "man")
    W.noun("agamemnon")
    W.noun("achilles")
    W.noun("ajax")
    W.noun("console", "wheel", "helm", "comms", "radio", "bridge")
    W.noun("grips", "grip", "cuffs", "hands", "hand", "wrists", "mast", "shackles")
    W.noun("sirens", "siren", "reef", "wrecks", "song", "broadcast", "signal", "voices",
           "tower", "birds")
    W.noun("home", "ithaca", "penelope", "way", "telemachus", "laertes", "father", "wife",
           "sun", "cattle", "herds")
    W.noun("sea", "water", "stars")
    W.noun("custodian", "sweeper")
    W._word("ashore", 12, W_DIR)
    for w in ("is", "am", "its", "of", "for", "out", "him", "them", "his", "their", "back",
              "up"):
        if w.upper() not in W.words:
            W._word(w, 1, 5)

    W.verb("let", "allow", "admit")
    W.verb("pour", "empty", "spill", "sacrifice", "feed")
    W.verb("guard", "hold", "block", "defend", "protect", "keep", "stop", "raise", "build")
    W.verb("write", "rename", "register", "label", "tag", "file")
    W.verb("mute", "silence", "deafen")
    W.verb("unmute")
    W.verb("tie", "chain", "strap", "fasten", "lash", "bind")
    W.verb("hug", "embrace", "kiss", "comfort")
    W.verb("sail", "depart", "row", "launch", "cast")
    W.verb("knock", "bang")

    aboard = W.room(
        "aboard", "Under the Archive",
        "Your ship lies against a quay of black ice. Ahead the {hi}Archive{lo} goes up into "
        "the dark further than you can see: a wall, black and frosted, its cooling towers "
        "breathing fog. Low down in it a single door is lit. Your men sit at the oars and "
        "don't look at it. The quay is ashore, north.",
        "arrival", {"n": "quay", "out": "quay"})
    quay = W.room(
        "quay", "The Door of the Archive",
        "A quay of black ice at the foot of the wall. Frost grows on everything, feathers of "
        "it a hand long, and fog rolls down from the towers far above and lies on the water. "
        "In the wall is a {hi}door{lo} of frosted steel, and beside it a lit {hi}screen{lo}. "
        "Your ship is south, down the quay.",
        "door", {"s": "aboard", "n": "intake", "in": "intake"})
    intake_r = W.room(
        "intake", "The Intake",
        "A long low hall, white with frost. A counter runs the length of it, and behind the "
        "counter is the index: drawers, thousands of them, floor to ceiling. On the counter a "
        "{hi}terminal{lo} glows. The cold makes your teeth ache. North, an arch opens on the "
        "dark of the stacks; the door to the quay is south.",
        "intake", {"n": "stacks", "s": "quay", "out": "quay"})
    stacks_r = W.room(
        "stacks", "The Stacks",
        "Racks of cold storage, row after row, go back into the dark further than you can see, "
        "white with frost. Each one shows a single blue light: a mind, asleep. Your breath "
        "hangs in the air and won't fall. Down the middle of the floor runs a {hi}trench{lo} "
        "where the great cables lie, and at its near end is an old power {hi}socket{lo}, furred "
        "with ice. One drawer in the nearest rack stands open, glinting. The intake is south.",
        "stacks", {"s": "intake", "out": "intake"})
    sea = W.room(
        "sea", "The Bridge",
        "Your ship runs south on a sea gone flat as glass, and the cold is behind you. Aft is the "
        "{hi}console{lo}: the wheel, the comms that talk to every implant aboard, and two "
        "steel {hi}grips{lo} where a helmsman locks his hands in a storm. Your {hi}men{lo} are "
        "at their stations. Eurylochus and Perimedes stand by the console, watching you.",
        "bridge", {})

    # things and people (listed)
    W.obj("cells", "cells", "two black power {hi}cells{lo} under a tarpaulin",
          "Two black power cells, each as heavy as a sheep, warm to the touch: the ram and the "
          "ewe, Circe called them. \"Pour their warmth into the trench,\" she said, \"and the "
          "dead will come to drink. Hold them back with your deck. Let none of them drink "
          "before Tiresias.\"", loc=aboard, portable=True)
    W.obj("elpenor_g", "elpenor", "a {hi}shape{lo} by the counter, faint as breath on glass",
          "Elpenor, or what the Archive kept of him: the shape of him in the frost, faint as "
          "breath on glass, still in the clothes he fell in.", loc=intake_r)
    W.obj("elpenor_n", "elpenor", "{hi}Elpenor{lo} of Ithaca, by the counter",
          "Elpenor of Ithaca. Clearer now, almost solid, grinning at nothing the way he used "
          "to.")
    W.obj("keys", "keys", "the {hi}keys{lo} to Troy's treasury",
          "Priam's keys: every account Troy ever had, cold-stored here when the city fell. "
          "Whoever carried them out of here would be richer than any king alive. PALLAS says "
          "nothing at all, which is how you know she's thinking it too.", loc=stacks_r,
          portable=True)
    W.obj("dead", "dead", "the {hi}dead{lo}, thousands of them, pressing towards the warmth",
          "Shapes of cold light, faces you almost know: sailors, soldiers, old women, "
          "children, every mind the Archive ever took in, crowding to the trench. They don't "
          "speak. The dead can't, until they've drunk.")
    W.obj("mother", "mother", "your {hi}mother{lo}, at the front of the crowd",
          "Small, grey-haired, in the blue coat she wore on the quay at Ithaca the day you "
          "sailed for Troy. You didn't know she was dead.")
    W.obj("tiresias", "tiresias", "{hi}Tiresias{lo}, leaning on his cane",
          "Old, and blind, in a coat stitched together out of manuals, leaning on a white cane "
          "that lights where it touches the floor: the oracle of Thebes, who ran every forecast "
          "the city ever paid for. They say he still sees.")
    W.obj("agamemnon", "agamemnon", "{hi}Agamemnon{lo}",
          "Agamemnon, who led you all to Troy. He holds out his hands to you, and there's no "
          "strength in them.")
    W.obj("achilles", "achilles", "{hi}Achilles{lo}",
          "Achilles, the best of all of you, still young, still angry.")
    W.obj("ajax", "ajax", "{hi}Ajax{lo}, standing apart",
          "Big Ajax, standing apart from the others, his back half turned to you.")
    W.obj("deck", "deck", "your {hi}deck{lo}",
          "Your deck: a black slab of ceramic and stolen chips. HORSE.EXE is still on it, and "
          "a firewall or two.", loc="carried", portable=True)
    W.obj("respirator", "respirator", "a {hi}respirator{lo}",
          "The rubber mask from Troy, filter long dead. You still can't throw it away.",
          loc="carried", portable=True)
    # scenery
    sc = dict(scenery=True)
    W.obj("men_a", "men", "your men", "Twenty men at the oars, hunched in their coats, "
          "looking at anything but the wall.", loc=aboard, **sc)
    W.obj("eury_a", "eurylochus", "Eurylochus", "Eurylochus, at the tiller, his collar up.",
          loc=aboard, **sc)
    W.obj("archive_a", "archive", "the Archive", "A wall in the ice, black, frosted, going up "
              "into the dark further than you can see. Lights in it, thousands, very small and "
              "blue. The cold coming off it reaches you even here.", loc=aboard, **sc)
    W.obj("archive_q", "archive", "the Archive", "From here it's just a wall, and the wall "
          "goes on for ever, up and to either side.", loc=quay, **sc)
    W.obj("ship", "ship", "the ship", "Your last ship, rimed with frost.", loc=quay, **sc)
    W.obj("door", "door", "the door", "Frosted steel, taller than three men, and no handle on "
          "this side.", loc=quay, **sc)
    W.obj("screen", "screen", "the screen", "A plain lit screen.", loc=quay, **sc)
    W.obj("terminal", "terminal", "the terminal", "An old terminal on the counter.",
          loc=intake_r, **sc)
    W.obj("racks", "racks", "the racks", "Rack after rack after rack, white with frost. Every "
          "blue light is somebody asleep. Every somebody has a name on a little tag beneath "
          "it.", loc=stacks_r, **sc)
    W.obj("trench", "trench", "the trench", "A channel in the floor where the great cables "
          "run, thick as a man and cold as stone.", loc=stacks_r, **sc)
    W.obj("socket", "socket", "the socket", "An old power socket at the end of the trench, "
          "dead, furred with ice: big enough for a pair of cells.", loc=stacks_r, **sc)
    W.obj("men_s", "men", "your men", "Back at their stations, talking again, about home.",
          loc=sea, **sc)
    W.obj("eury_s", "eurylochus", "Eurylochus", "Eurylochus, by the console, with the key of "
          "the grips on a cord round his neck.", loc=sea, **sc)
    W.obj("console", "console", "the console", "The wheel, the comms rack that talks to every "
          "implant aboard, and the two steel grips either side of the wheel.", loc=sea, **sc)
    W.obj("grips", "grips", "the grips", "Two steel grips either side of the wheel, for a "
          "helmsman's hands in a storm. They close by themselves; only the key opens them.",
          loc=sea, **sc)
    W.obj("sirens", "sirens", "the reef", "Flat sea, all the way to the edge.", loc=sea, **sc)

    R = W.rule

    # --- aboard, under the Archive
    R(EP, "talk", "men", when=[In(aboard)],
      do=[Msg("\"Nobody wants to go in there, boss,\" says Perimedes. \"We'll keep the "
              "ship.\"")])
    R(EP, "talk", "eurylochus", when=[In(aboard)],
      do=[Msg("\"We'll wait,\" he says. \"As long as it takes. Don't make it too long.\"")])
    R(EP, "go", "archive", when=[In(aboard)], do=[Goto(quay)])
    R(EP, "take", "cells", when=[In(aboard), Here("cells"), NotCarry("cells")],
      do=[Msg("You pull back the tarpaulin and heave them up, one under each arm. They're "
              "warm, like something alive."), Put("cells", "carried")])
    for v, n in (("sail", None), ("board", None), ("go", "ship")):
        R(EP, v, n, when=[In(quay)], do=[Goto(aboard)])
    for v, n in (("sail", None), ("board", None), ("push", "ship")):
        R(EP, v, n, when=[In(aboard), NoFlag("prophecy")],
          do=[Msg("Which way? Circe sent you here to ask Tiresias, and Tiresias is in there.")])
        R(EP, v, n, when=[In(aboard)],
          do=[Msg("You cast off. The Archive goes back into the fog behind you, and then it's "
                  "gone, and one by one the stars come back. For three days you run south, and "
                  "the sea gets warmer, and the men start talking again.{p}"
                  "On the fourth morning the wind drops, and the sea goes flat as glass."),
              Score(5), Goto(sea)])

    # --- the door: the living may not enter
    door_shut = "The door is shut. Beside it the screen waits: {hi}NAME OF THE DECEASED?{lo}"
    for v, n in (("go", "north"), ("go", "in"), ("open", "door"), ("go", "door"), ("knock", None),
                 ("go", "archive")):
        R(EP, v, n, when=[In(quay), NoFlag("admitted")], do=[Msg(door_shut)])
    R(EP, "go", "door", when=[In(quay)], do=[Goto(intake_r)])
    R(EP, "go", "archive", when=[In(quay)], do=[Goto(intake_r)])
    R(EP, "open", "door", when=[In(quay)], do=[Msg("It's open.")])
    R(EP, "examine", "screen", when=[NoFlag("admitted")],
      do=[Msg("{hi}INTAKE.{lo} And under it a cursor, blinking: {hi}NAME OF THE "
              "DECEASED?{lo}")])
    R(EP, "examine", "screen", do=[Msg("{hi}NOBODY: ADMITTED.{lo}")])
    R(EP, "examine", "door", when=[Flag("admitted")], do=[Msg("Open, breathing cold.")])
    for v, n1, n2 in (("hack", "screen", None), ("use", "deck", "screen"), ("hack", "door", None),
                      ("hack", None, None)):
        R(EP, v, n1, n2, when=[In(quay)],
          do=[Msg("There's no port anywhere. The intake asks one question, and it listens to "
                  "the answer.")])
    for v, n in (("say", "nobody"), ("NOUN", "nobody"), ("write", "nobody")):
        R(EP, v, n, when=[In(quay), NoFlag("admitted")], do=[Set("said_nobody")])
    for v, n in (("say", "me"), ("NOUN", "me"), ("write", "me")):
        R(EP, v, n, when=[In(quay), NoFlag("admitted")],
          do=[Msg("{hi}ODYSSEUS, SON OF LAERTES, OF ITHACA. STATUS: LIVING.{lo} The screen "
                  "thinks about it. {hi}THE LIVING MAY NOT ENTER.{lo}")])
    for v, n in (("say", "elpenor"), ("NOUN", "elpenor")):
        R(EP, v, n, when=[In(quay), NoFlag("admitted")], do=[Msg("{hi}ELPENOR: NO RECORD.{lo}")])
    for v in ("say", "write"):
        R(EP, v, when=[In(quay), NoFlag("admitted")],
          do=[Msg("{hi}NO RECORD.{lo} The cursor blinks, waiting for a name.")])
    R(EP, "TURN", when=[Flag("said_nobody"), NoFlag("admitted")],
      do=[Msg("You lean to the screen and say it: \"Nobody.\"{p}"
              "{hi}SEARCHING.{lo} The cursor blinks for a long time. {hi}NO RECORD FOR NOBODY. "
              "NOBODY IS ADMITTED.{lo}{p}"
              "The door slides open on a breath of cold that stops your heart for a beat. Circe "
              "knew what she was doing. Nobody is exactly who gets in."),
          Set("admitted"), Score(5)])
    for v, n in (("say", "nobody"), ("NOUN", "nobody")):
        R(EP, v, n, do=[Msg("Nobody hears you.")])

    # --- the intake: Elpenor's name
    R(EP, "TURN", when=[In(intake_r), NoFlag("asked")],
      do=[Msg("{p}Something moves by the counter: a shape in the frost, faint as breath on "
              "glass. It turns, and it's {hi}Elpenor{lo}, still in the clothes he fell in.{p}"
              "\"Boss!\" he says. \"You came. She said you would.\" He tries to grin. \"I'm "
              "stuck, boss. Circe's program came in here with me, and the intake filed me under "
              "its number: {hi}SWINE-0020{lo}. Not a name. A number. And every night something "
              "comes down the stacks and sweeps up whatever hasn't got a name.\"{p}"
              "He looks at the terminal on the counter. \"Give me my name back, boss. Write it "
              "in the index. I don't want to be swept up like a pig.\""),
          Set("asked")])
    for v, n1, n2 in (("say", "elpenor", None), ("NOUN", "elpenor", None),
                      ("write", "elpenor", None), ("write", "name", None), ("write", None, None),
                      ("give", "name", None), ("give", "elpenor", None), ("hack", "terminal", None),
                      ("use", "terminal", None), ("use", "deck", None), ("hack", None, None),
                      ("put", "name", None), ("say", "name", None), ("talk", "terminal", None)):
        R(EP, v, n1, n2, when=[In(intake_r), Flag("asked"), NoFlag("named")],
          do=[Set("name_it")])
    R(EP, "TURN", when=[Flag("name_it"), NoFlag("named")],
      do=[Msg("You lean over the counter and type it into the empty field, letter by letter: "
              "E, L, P, E, N, O, R. The terminal thinks about it for a long, cold moment. Then: "
              "{hi}RECORD 0020: ELPENOR, OF ITHACA. SAILOR.{lo}{p}"
              "The shape by the counter stands up a little straighter, and he's clearer now, "
              "almost solid. \"Elpenor of Ithaca,\" he says, trying it out. \"That's me.\" The "
              "old grin. \"Funny. In here a name's the only thing you get to keep. What do they "
              "file you under, boss?\"{p}"
              "You don't answer.{p}"
              "His grin goes. \"Boss. Your mum's in here. I saw her come in. I'm sorry.\""),
          Put("elpenor_g", "nowhere"), Put("elpenor_n", intake_r), RoomPic(intake_r, "intake_named"),
          ShowPic("intake_named"), Set("named"), Score(10)])
    R(EP, "examine", "terminal", when=[In(intake_r), Flag("named")],
      do=[Msg("{hi}RECORD 0020: ELPENOR, OF ITHACA. SAILOR.{lo}")])
    R(EP, "examine", "terminal", when=[In(intake_r), Flag("asked")],
      do=[Msg("{hi}RECORD SWINE-0020. NAME:{lo} and an empty field, and a cursor blinking in "
              "it, waiting for somebody to type.")])
    R(EP, "examine", "terminal", do=[Msg("An old terminal, glowing. Somebody's record is open "
                                         "on it.")])
    R(EP, "talk", "elpenor", when=[Flag("named")],
      do=[Msg("\"Go on, boss,\" he says. \"The old man's in the stacks somewhere. Everyone "
              "is.\"")])
    R(EP, "talk", "elpenor", when=[Here("elpenor_g")],
      do=[Msg("\"My name, boss,\" he says. \"In the index. Please.\"")])
    for v in ("touch", "hug"):
        R(EP, v, "elpenor", when=[In(intake_r)],
          do=[Msg("Your hand goes into him like into cold water, and comes out empty.")])
    R(EP, "examine", "dead", when=[In(intake_r), Here("elpenor_g")],
      do=[Msg("It's Elpenor, or what the Archive kept of him.")])
    for d in ("south", "out"):
        R(EP, "go", d, when=[In(intake_r), Carry("keys")],
          do=[Die("The door doesn't open. On the screen on this side of it: {hi}OUTBOUND: "
                  "ARCHIVE PROPERTY DETECTED.{lo} Behind you the cold comes down the stacks, "
                  "very polite and very patient, to file you with the rest. Circe told you: "
                  "take nothing from it.")])
        R(EP, "go", d, when=[In(intake_r), Flag("asked"), NoFlag("named")],
          do=[Msg("\"Boss!\" Elpenor's voice, thin as wire. \"Don't leave me a number. My "
                  "name. Please.\" You promised Circe you'd give him what he asked for.")])

    # --- the stacks: the warmth, the firewall, the dead
    for v, n1, n2 in (("pour", "cells", None), ("pour", None, None), ("put", "cells", None),
                      ("hack", "cells", None), ("use", "cells", None), ("drop", "cells", None),
                      ("attack", "cells", None), ("open", "cells", None), ("give", "cells", None),
                      ("put", "socket", None), ("use", "socket", None)):
        R(EP, v, n1, n2, when=[In(stacks_r), Carry("cells")], do=[Set("pour_it")])
    for v in ("pour", "use"):
        R(EP, v, "cells", when=[Carry("cells")],
          do=[Msg("Not here. The trench, Circe said, where the dead are.")])
    R(EP, "TURN", when=[Flag("pour_it"), NoFlag("poured")],
      do=[Msg("You set the two cells down in the trench and couple them to the dead socket, the "
              "ram and then the ewe, and the warmth goes out of them into the cables like blood "
              "into sand. The ice on the socket weeps.{p}"
              "For a moment, nothing. Then all down the stacks the blue lights flicker, and "
              "brighten, and turn towards you. Out of the racks, out of the frost, they come: "
              "the {hi}dead{lo}, thousands of them, shapes of cold light, crowding towards the "
              "warmth with a sound like the sea a long way off."),
          Put("cells", "nowhere"), Put("dead", stacks_r), ShowPic("stacks_dead"),
          RoomPic(stacks_r, "stacks_dead"), Set("poured"), Score(5)])
    for v, n1, n2 in (("hack", "trench", None), ("hack", "socket", None), ("hack", None, None),
                      ("use", "deck", None), ("guard", None, None), ("hack", "dead", None),
                      ("put", "deck", None), ("use", "firewall", None), ("hack", "firewall", None),
                      ("hack", "deck", None)):
        R(EP, v, n1, n2, when=[In(stacks_r), Flag("poured"), NoFlag("wall")], do=[Set("wall_it")])
        R(EP, v, n1, n2, when=[In(stacks_r), NoFlag("poured")],
          do=[Msg("Against what? Nothing in here is awake. Yet.")])
    R(EP, "attack", "dead", when=[NoFlag("wall")],
      do=[Msg("Your fists go through them like through fog. Your deck, though...")])
    R(EP, "TURN", when=[Flag("wall_it"), NoFlag("wall")],
      do=[Msg("You jack the deck into the socket beside the cells and throw up a wall, the "
              "oldest trick you know: a firewall with one rule in it. {hi}TIRESIAS ONLY.{lo}{p}"
              "The dead come up against it and stop. They press on it like moths on a lit "
              "window, a whole sea of them, and the wall holds."),
          Set("wall"), Score(5)])
    R(EP, "TURN", when=[Flag("poured"), NoFlag("wall")], do=[Inc("crowd")])
    R(EP, "TURN", when=[CntEq("crowd", 2), NoFlag("wall")],
      do=[Msg("{p}They're at the trench now, cold faces bending to the warmth, and the cells "
              "are already dimming. In your ear PALLAS: \"Your deck! Hold them back!\"")])
    R(EP, "TURN", when=[CntEq("crowd", 4), NoFlag("wall")], do=[Die(DEAD_DRINK)])
    R(EP, "TURN", when=[Flag("wall"), In(stacks_r)], do=[Inc("rite")])
    R(EP, "TURN", when=[CntEq("rite", 1), NoFlag("mother_in")],
      do=[Msg("{p}At the front of the crowd, pressed against your wall, is a woman you know: "
              "small, grey-haired, in the blue coat she wore on the quay at Ithaca the day you "
              "sailed. Your {hi}mother{lo}. You didn't know she was dead.{p}"
              "She's looking at the warmth, not at you. The dead don't know anyone until "
              "they've drunk."),
          Put("mother", stacks_r), Set("mother_in")])
    R(EP, "TURN", when=[CntEq("rite", 2), NoFlag("tir_in")],
      do=[Msg("{p}Then the crowd parts, the way a crowd parts for an old man, and he comes "
              "through it slowly, tapping a white cane that lights where it touches the floor: "
              "{hi}Tiresias{lo}, the oracle of Thebes, blind, in a coat stitched out of old "
              "manuals. He stops at your wall and turns his blind face to you.{p}"
              "\"Odysseus,\" he says. \"Man of many turns. Let me through to the warmth, and "
              "I'll tell you the truth.\""),
          Put("tiresias", stacks_r), ShowPic("tiresias"), Set("tir_in")])
    # Tiresias drinks first
    for v, n1, n2 in (("let", "tiresias", None), ("talk", "tiresias", None),
                      ("give", "tiresias", None), ("give", "cells", "tiresias"),
                      ("open", "firewall", None), ("guard", "tiresias", None)):
        R(EP, v, n1, n2, when=[Here("tiresias"), NoFlag("prophecy")],
          do=[Msg("You open the wall for him, just for him. He kneels at the trench and drinks "
                  "for a long time, and when he lifts his head his blind face is pink with the "
                  "warmth.{p}"
                  "\"You want to go home,\" he says. \"Poseidon makes it hard, because you put "
                  "out his son's eye, and the sea hears everything. But you'll get there. "
                  "Listen.{p}"
                  "First the {hi}Sirens{lo}: a broadcast off a reef of wrecks, south of here. "
                  "Whoever hears it steers for it. So: talk to your men while they can still "
                  "hear you, and tell them what to do when you beg. Then mute their implants, "
                  "from the ship's console. And if you want to hear it yourself, and you will, "
                  "lock your own hands in the grips. In that order. Hands last."),
              Msg("{p}\"Then an island where the Sun keeps his herds. Touch nothing of his. If "
                  "your men do, you'll get home alone, late, on a stranger's ship, and find "
                  "strangers in your house, eating your herds and bidding for your wife. You'll "
                  "deal with them.{p}"
                  "And afterwards take your deck and walk inland, until you meet a man who asks "
                  "you what that old box is. Make your peace with the sea there. Your death "
                  "will come out of the sea, gently, when you're old and your people are happy. "
                  "That's all. That's the truth.\"{p}"
                  "Behind him the others are waiting their turn: your mother, and faces from "
                  "Troy."),
              Put("agamemnon", stacks_r), Put("achilles", stacks_r), Put("ajax", stacks_r),
              Set("prophecy"), Score(10)])
    R(EP, "talk", "tiresias", when=[Flag("prophecy")],
      do=[Msg("\"The Sirens,\" he says. \"Talk to your men while they can hear you. Then shut "
              "their ears. Then lock your hands. Hands last. Go home, Odysseus.\"")])
    # your mother: not before Tiresias
    for v, n1, n2 in (("let", "mother", None), ("give", "mother", None),
                      ("give", "cells", "mother"), ("talk", "mother", None)):
        if v != "talk":
            R(EP, v, n1, n2, when=[Here("mother"), NoFlag("prophecy")],
              do=[Die("You can't bear it. You open the wall for her, a crack, just for her, and "
                      "the whole sea of them comes through the crack behind her. " + DEAD_DRINK)])
        R(EP, v, n1, n2, when=[Here("mother"), Flag("prophecy"), NoFlag("mother_t")],
          do=[Msg("You open the wall for her, a hand's width, and she bends to the warmth and "
                  "drinks. When she straightens up, she knows you.{p}"
                  "\"My son,\" she says. \"How did you come down here into the cold, alive? "
                  "Have you not been home yet? Not after all these years?\"{p}"
                  "You ask her how she died. \"Not of any sickness,\" she says. \"Of missing "
                  "you. Of wondering where you were, and whether you were cold.\"{p}"
                  "She tells you the rest. Penelope still waits for you, and the nights are "
                  "long for her. Telemachus keeps your lands, and he's a man now. Your father "
                  "won't come into town any more; he sleeps out in the vineyard on the hill, "
                  "among the dead leaves, in his old clothes, grieving for you."),
              ShowPic("anticlea"), Set("mother_t"), Score(5)])
    R(EP, "talk", "mother", when=[Flag("mother_t")],
      do=[Msg("\"Go back to the light, son,\" she says. \"Remember all this, to tell your "
              "wife.\"")])
    R(EP, "talk", "mother", when=[Here("mother")],
      do=[Msg("She doesn't hear you. Her eyes are on the warmth. The dead know nobody until "
              "they've drunk.")])
    for v in ("hug", "touch", "take"):
        R(EP, v, "mother", when=[Flag("mother_t"), Here("mother")],
          do=[Msg("Three times you go to her and put your arms round her, and three times she "
                  "goes through them like light through glass, and each time it hurts more.{p}"
                  "\"It's not cruelty, son,\" she says. \"It's what we are, once the body's "
                  "gone. Go back to the light.\"")])
        R(EP, v, "mother", when=[Here("mother")],
          do=[Msg("Your hand stops on the firewall. She doesn't even see it.")])
    R(EP, "let", when=[In(stacks_r), Flag("wall"), NoFlag("prophecy")],
      do=[Msg("Nobody before Tiresias, Circe said. Not one.")])
    R(EP, "let", when=[In(stacks_r), Flag("prophecy")],
      do=[Msg("They come and drink, one after another, and tell you their deaths.")])
    R(EP, "talk", "agamemnon", when=[Here("agamemnon")],
      do=[Msg("Agamemnon, who led you all to Troy, holds out his hands to you, and there's no "
              "strength in them. \"I got home,\" he says. \"My wife and her friend had a bath "
              "ready for me, and a net, and an axe. They cut my men down at the feast like "
              "cattle at a trough.\" He leans close. \"Go home in secret, Odysseus. Not by "
              "daylight, not under your own name. There's no trusting anyone any more.\"")])
    R(EP, "talk", "achilles", when=[Here("achilles")],
      do=[Msg("\"Achilles,\" you say, \"nobody was ever as lucky as you. Alive, we honoured "
              "you like a god, and here you're a prince of the dead.\"{p}"
              "\"Don't,\" he says. \"Don't talk to me about death as if it were a promotion. "
              "I'd rather be a junior admin for some farmer with no money, alive, than king of "
              "every dead mind in this cold.\" Then he asks after his son, and you tell him how "
              "the boy fought at Troy, and he goes away down the stacks with long strides, "
              "glad.")])
    R(EP, "talk", "ajax", when=[Here("ajax")],
      do=[Msg("At Troy you won Achilles's deck from him, in front of everyone, and he never "
              "forgave it; it killed him. You speak to him gently, and for a long time. He "
              "doesn't say a word. He turns and goes away into the dark, to the other dead.")])
    R(EP, "examine", "trench", when=[Flag("poured")],
      do=[Msg("The cells glow in the trench, and the cables carry their warmth away into the "
              "dark.")])
    R(EP, "examine", "firewall", when=[Flag("wall")],
      do=[Msg("A line of light across the aisle, and the dead pressed against it: {hi}TIRESIAS "
              "ONLY.{lo}")])
    R(EP, "examine", "sea", when=[In(sea)], do=[Msg("Flat as glass, all the way to the edge.")])
    R(EP, "examine", "sea", do=[Msg("Black and slow, like oil, with ice in it.")])
    R(EP, "take", "dead", do=[Msg("Your hand goes through them, cold.")])
    R(EP, "take", "cells", when=[Flag("poured")], do=[Msg("Their warmth is spoken for.")])
    # the custodian: don't stay too long
    R(EP, "TURN", when=[Flag("prophecy"), In(stacks_r)], do=[Inc("sweep")])
    R(EP, "TURN", when=[CntEq("sweep", 4), In(stacks_r)],
      do=[Msg("{p}Far down the stacks a light comes on, white, and starts towards you, slowly, "
              "rack by rack: the custodian, doing its rounds. In your ear PALLAS: \"Elpenor told "
              "you what that does. Time to go.\"")])
    R(EP, "TURN", when=[CntEq("sweep", 6), In(stacks_r)],
      do=[Msg("{p}The white light is close now. Where it passes, the blue lights go out one by "
              "one, and the racks go white.")])
    R(EP, "TURN", when=[CntEq("sweep", 8), In(stacks_r)],
      do=[Die("The light comes round the last rack and looks at you. It's very quick. In the "
              "morning there's one more blue light in the stacks, and under it no name at "
              "all.")])
    R(EP, "examine", "custodian", when=[Flag("prophecy")],
      do=[Msg("A white light, far off, coming nearer.")])

    # --- the Sirens
    R(EP, "mute", "me", when=[In(sea), Flag("locked")],
      do=[Msg("Your hands are locked in the grips.")])
    R(EP, "mute", "me", when=[In(sea)],
      do=[Msg("You send the mute to your own implant too, and the world goes quiet as snow. "
              "PALLAS, faintly, before she goes too: \"You'll never know what they sang. "
              "Probably wise.\""), Set("selfmute")])
    for v, n1, n2 in (("mute", "men", None), ("mute", None, None), ("hack", "console", None),
                      ("use", "console", None), ("hack", "men", None), ("use", "deck", None),
                      ("hack", None, None), ("mute", "console", None), ("use", "deck", "men")):
        R(EP, v, n1, n2, when=[In(sea)], do=[Set("mute_it")])
    R(EP, "unmute", "me", when=[In(sea), NoFlag("locked")],
      do=[Msg("Sound comes back."), Clr("selfmute")])
    R(EP, "unmute", when=[In(sea), NoFlag("locked"), Flag("muted")],
      do=[Msg("You take your men off mute. They wince at the noise."), Clr("muted")])
    R(EP, "TURN", when=[Flag("mute_it"), Flag("locked"), NoFlag("muted")],
      do=[Msg("Your hands are locked in the grips; you can't reach the deck. PALLAS: \"Hands "
              "last, he said. Eurylochus has the key.\""), Clr("mute_it")])
    R(EP, "TURN", when=[Flag("mute_it"), NoFlag("muted")],
      do=[Msg("You jack into the comms rack and send one line to every implant aboard but "
              "yours: {hi}MUTE, ALL CHANNELS, UNTIL I SAY.{lo} One by one your men put their "
              "hands to their ears and look surprised at the silence. Eurylochus gives you a "
              "thumbs-up."), Set("muted")])
    R(EP, "TURN", when=[Flag("mute_it")], do=[Clr("mute_it")])
    for v, n1, n2 in (("talk", "men", None), ("talk", "eurylochus", None)):
        R(EP, v, n1, n2, when=[In(sea), Flag("muted")],
          do=[Msg("They can't hear a word. They grin and tap their ears.")])
    R(EP, "talk", "eurylochus", when=[In(sea), Flag("locked")],
      do=[Msg("Eurylochus looks at the grips, and at you, puzzled, and unlocks them with the "
              "key from round his neck."), Clr("locked")])
    for v, n1, n2 in (("talk", "men", None), ("talk", "eurylochus", None)):
        R(EP, v, n1, n2, when=[In(sea), NoFlag("ordered"), NoFlag("muted")],
          do=[Msg("You gather them by the console and tell them everything Tiresias said. "
                  "\"When we pass the reef I'll beg you to let me go. I'll order it. I'll "
                  "curse you. Whatever I say, whatever I do, you make the grips tighter.\"{p}"
                  "Perimedes nods. Eurylochus touches the key on its cord. \"Tighter. Got it, "
                  "boss.\""), Set("ordered"), Score(5)])
        R(EP, v, n1, n2, when=[In(sea), NoFlag("muted")],
          do=[Msg("\"Tighter,\" says Eurylochus. \"We know, boss.\"")])
    for v, n1, n2 in (("close", "grips", None), ("close", None, None), ("put", "grips", None),
                      ("use", "grips", None), ("tie", None, None), ("tie", "me", None),
                      ("tie", "grips", None), ("guard", "grips", None), ("close", "me", None),
                      ("guard", "console", None)):
        R(EP, v, n1, n2, when=[In(sea), NoFlag("locked")],
          do=[Msg("You put your hands in the grips either side of the wheel and close them. "
                  "They lock with a sound like a cell door. Now only the key on Eurylochus's "
                  "cord can open them."), Set("locked")])
        R(EP, v, n1, n2, when=[In(sea)], do=[Msg("They're locked already.")])
    for v in ("open", "pull", "remove"):
        R(EP, v, "grips", when=[Flag("locked")],
          do=[Msg("They won't open. That was the idea.")])
    R(EP, "examine", "sirens", when=[In(sea), Flag("seen_reef")],
      do=[Msg("A reef, low on the glassy sea, with a tower on it, and wrecks piled round its "
              "foot like driftwood. Something perches on the tower.")])
    R(EP, "TURN", when=[In(sea)], do=[Inc("sea")])
    R(EP, "TURN", when=[CntEq("sea", 3)],
      do=[Msg("{p}Far ahead, low on the glassy sea, there's a reef, and on it something that "
              "glints: a tower. Round its foot, piled up like driftwood, are wrecks."),
          Set("seen_reef")])
    R(EP, "TURN", when=[CntEq("sea", 5)],
      do=[Msg("{p}The reef is close now. On top of the tower two shapes are perched, like big "
              "birds, very still. All the wrecks round its foot have their bows towards it.")])
    R(EP, "TURN", when=[CntEq("sea", 7), NoFlag("selfmute")],
      do=[Msg("{p}Your implant clicks, softly, the way it does when something tunes in. "
              "PALLAS, very fast: \"It's starting.\"")])
    R(EP, "TURN", when=[CntEq("sea", 8), NoFlag("muted")],
      do=[Die("The song comes over every implant aboard at once. Your men stand up from their "
              "stations, smiling, every one of them, and Eurylochus puts the wheel over, gently, "
              "and nobody stops him, because nobody wants to. The reef comes up to meet you. "
              "It's the most beautiful thing you've ever heard.")])
    R(EP, "TURN", when=[CntEq("sea", 8), Flag("selfmute")],
      do=[Msg("{p}The Sirens' broadcast goes by, and nobody aboard hears a note of it. Your men "
              "row on in silence. You watch the reef go past, and the tower, and two shapes on "
              "it that might be birds, and the wrecks piled round its foot; and you never know "
              "what it was they sang."), Set("deaf")])
    R(EP, "TURN", when=[CntEq("sea", 8), NoFlag("locked"), NoFlag("deaf")],
      do=[Die("Your men can't hear it. You can. And you're the one standing by the wheel. You "
              "put it over yourself, gently, smiling, and when Eurylochus grabs your arm you "
              "knock him down. The reef comes up to meet you, singing.")])
    R(EP, "TURN", when=[CntEq("sea", 8), NoFlag("ordered"), NoFlag("deaf")],
      do=[Die("You beg them to let you go. They can't hear you, but they can see you, and they "
              "don't know what you want; you never told them. Eurylochus looks at your face, "
              "and does what he's done for ten years when his captain looks like that: he takes "
              "the key from round his neck and unlocks you. You thank him. Then you take the "
              "wheel.")])
    R(EP, "TURN", when=[CntEq("sea", 8), NoFlag("deaf")],
      do=[Msg("{p}It starts as nothing: a hiss in your implant, a carrier wave. Then two "
              "voices, sweeter than anything you've ever heard, inside your head, where no "
              "voice should be able to get.{p}"
              "\"Come here, Odysseus,\" they sing, and they know your real name. \"Glory of "
              "the Achaeans. Stop your ship and listen. Nobody ever sailed past us without "
              "hearing our song and going home wiser. We know everything that was done at Troy. "
              "We know everything that happens, anywhere on the net.\"{p}"
              "And they do. They sing you Troy, all of it, the true version. They sing you "
              "Ithaca: your son's voice now it has broken, your father asleep in the vineyard, "
              "Penelope at her loom at three in the morning. They sing you everything there is. "
              "Everything but one thing, and that one is yours.{p}"
              "You want to go to them more than you have ever wanted anything."),
          ShowPic("sirens"), Score(20)])
    R(EP, "TURN", when=[CntEq("sea", 9), NoFlag("deaf")],
      do=[Msg("{p}You beg. You order. You shout your real name until your throat bleeds, and "
              "pull at the grips until your wrists bleed too. Your men row on, deaf, smiling at "
              "the sea; and Eurylochus and Perimedes come aft, as you told them, and turn the "
              "grips one notch tighter.")])
    R(EP, "TURN", when=[CntEq("sea", 10), Flag("deaf")],
      do=[Msg("{p}The reef goes down behind you into the dark. You take everyone off mute, and "
              "the men start talking again, about home."),
          Win("{p}{hi}End of Episode V.{lo} Ithaca is still being written.")])
    R(EP, "TURN", when=[CntEq("sea", 10)],
      do=[Msg("{p}Slowly the song goes thin, and then it's behind you, and then it's gone, and "
              "there's only the hiss of the sea. Eurylochus unlocks your hands. The men take "
              "their implants off mute one by one, and look at you, and don't ask.{p}"
              "Behind you the reef goes down into the dark, with the wrecks of everyone who ever "
              "listened. Nobody ever sailed past the Sirens, they say. Well: Nobody just did."),
          Score(5), Win("{p}{hi}End of Episode V.{lo} Ithaca is still being written.")])
    R(EP, "listen", when=[In(sea), Flag("selfmute")], do=[Msg("Nothing. Snow.")])
    R(EP, "listen", when=[In(sea), CntEq("sea", 8)], do=[Msg("You can't stop.")])
    R(EP, "listen", when=[In(sea), CntEq("sea", 9)], do=[Msg("You can't stop.")])
    R(EP, "listen", when=[In(sea)], do=[Msg("The hiss of the sea, and no wind at all.")])

    # --- the rest
    R(EP, "listen", when=[In(stacks_r)],
      do=[Msg("A hum, and under it, very faint, thousands of people breathing in their "
              "sleep.")])
    R(EP, "listen", do=[Msg("Ice, creaking. The fans in the towers, far above.")])
    R(EP, "smell", do=[Msg("Cold has no smell. Here it does.")])
    R(EP, "wait", when=[In(sea)], do=[Msg("The sea is flat as glass.")])
    R(EP, "wait", do=[Msg("Time passes, slow as ice.")])
    R(EP, "wear", "respirator", do=[Msg("It won't keep out this cold.")])
    R(EP, "remove", "respirator", do=[Msg("You aren't wearing it.")])
    R(EP, "sleep", do=[Msg("Not here. People who sleep here don't wake up.")])

    # --- PALLAS
    R(EP, "talk", "pallas",
      do=[Msg("PALLAS, in your ear, very quietly: \"I don't like the cold. It's where they put "
              "machines like me when they're finished with us.\"")])
    hints = [
        ([Carry("keys")], "Circe said: take nothing from it."),
        ([In(aboard), NoFlag("poured"), NotCarry("cells")], "Circe's cells. Take them with you."),
        ([In(aboard), NoFlag("prophecy")], "Ashore. The door."),
        ([In(aboard)], "Sail."),
        ([In(quay), NoFlag("admitted")], "It wants the name of somebody dead, with no record. "
                                         "Circe said she was sending Nobody."),
        ([In(quay), NoFlag("prophecy")], "In. Tiresias is in there."),
        ([In(quay)], "Back to the ship."),
        ([In(intake_r), Flag("asked"), NoFlag("named")], "He asked for his name. Type it into "
                                                          "the index."),
        ([In(intake_r), NoFlag("prophecy")], "North, into the stacks."),
        ([In(intake_r)], "Out, while you can."),
        ([In(stacks_r), NoFlag("poured"), NotCarry("cells")], "You left the cells on the ship."),
        ([In(stacks_r), NoFlag("poured")], "The cells. Pour their warmth into the trench."),
        ([In(stacks_r), NoFlag("wall")], "The deck! A firewall, between them and the warmth!"),
        ([In(stacks_r), Here("tiresias"), NoFlag("prophecy")], "Him. Let him drink."),
        ([In(stacks_r), NoFlag("prophecy")], "Not her. Not yet. Wait for Tiresias."),
        ([In(stacks_r), NoFlag("mother_t")], "Your mother. You can let her drink now."),
        ([In(stacks_r)], "You have what you came for. Go, before the custodian comes."),
        ([In(sea), Flag("locked"), NoFlag("muted")], "Hands last, he said. Ask Eurylochus for "
                                                     "the key."),
        ([In(sea), NoFlag("ordered"), NoFlag("muted")], "Talk to your men first, while they "
                                                         "can still hear you."),
        ([In(sea), NoFlag("ordered")], "They can't hear you now. Unmute them, and talk first."),
        ([In(sea), NoFlag("muted")], "Now their ears. Mute them, from the console."),
        ([In(sea), NoFlag("locked"), NoFlag("selfmute")], "Now your hands. Lock them in the "
                                                          "grips."),
        ([In(sea)], "Hold on."),
        ([], "Tiresias. Then home."),
    ]
    for cond, text in hints:
        R(EP, "hint", when=cond, do=[Msg("PALLAS, in your ear: \"" + text + "\"")])
