"""NOBODY - Episode III: The Cyclops.

Out of the fog, an island: a deep data fortress that taps every cable in
the sea and keeps everything that passes. You go ashore for charts; its
drones come home, the door shuts, and POLYPHEMUS, a security AI with one
great eye, starts archiving your men two at a time.

- Give it MARON, the archivist's vintage, too strong for any machine to
  read neat. It asks your name. You are NOBODY.
- While it dreams, heat the mast of a ship it caught long ago in its furnace
  and put out the eye. Its neighbours ask who is hurting it: "Nobody!"
- Blind, it sits in its doorway and feels every drone that goes out at dawn,
  on the back. Tie your men under the drones; hang under the bellwether.
- Aboard again, you can leave quietly, or shout your real name.
"""
import math
import random

from art import ellipse, smoke, dots, persp, neon_text, text_width
from nb import (Pic, BLACK, DGREY, RED, PINK, LGREY, BLUE, LBLUE, BROWN, ORANGE, YELLOW,
                CYAN, WHITE,
                In, NotIn, Here, Carry, NotCarry, Flag, NoFlag, CntEq,
                Msg, Goto, Put, Set, Clr, Inc, Score, Die, Win, Cont, ShowPic, RoomPic, Pause)

EP = 3
SX = 0.62                       # fat pixels: x scale for anything round


# ------------------------------------------------------------- drawing

def water(p, y0, y1, pen, seed, n=4, x0=0, x1=159):
    rnd = random.Random(seed)
    for y in range(y0, y1, 4):
        for _ in range(n):
            x = rnd.randint(x0, x1 - 6)
            p.seg(x, y, x + rnd.randint(2, 8), y, pen=pen)


def circle(cx, cy, r, n=24, a0=0.0, a1=2 * math.pi):
    return ellipse(cx, cy, r * SX, r, n, a0, a1)


def eye(p, cx, cy, r, mode):
    """POLYPHEMUS: a lens with an iris shutter. mode shut, open or blind."""
    if mode == "open":
        p.glow(circle(cx, cy, r), core=3, halo=2)
        for f in (0.82, 0.66):
            p.poly(circle(cx, cy, r * f), pen=2)
        for f in range(10, 0, -1):                       # the red pupil, filled
            p.poly(circle(cx, cy, r * 0.42 * f / 10, 14), pen=2)
        p.poly(circle(cx, cy, r * 0.12, 8), pen=3)
        p.plot(cx - r * 0.12, cy - r * 0.2, pen=3)
        return
    p.glow(circle(cx, cy, r), core=3, halo=1)
    p.poly(circle(cx, cy, r * 0.86), pen=1)
    if mode == "shut":
        for i in range(9):                               # the closed iris blades
            a = i * 2 * math.pi / 9
            rim = (cx + math.cos(a) * r * 0.86 * SX, cy + math.sin(a) * r * 0.86)
            mid = (cx + math.cos(a + 1.2) * r * 0.45 * SX, cy + math.sin(a + 1.2) * r * 0.45)
            hub = (cx + math.cos(a + 2.2) * r * 0.08 * SX, cy + math.sin(a + 2.2) * r * 0.08)
            p.poly([rim, mid, hub], pen=3 if i % 3 == 0 else 1)
        return
    # blind: cracked glass, the mast driven into the middle, sparks
    rnd = random.Random(4)
    for i in range(11):
        a = i * 2 * math.pi / 11 + rnd.uniform(-0.2, 0.2)
        pts, d = [(cx, cy)], 0
        while d < r * 0.95:
            d += rnd.uniform(5, 10)
            b = a + rnd.uniform(-0.25, 0.25)
            pts.append((cx + math.cos(b) * min(d, r * 0.95) * SX, cy + math.sin(b) * min(d, r * 0.95)))
        p.poly(pts, pen=3 if i % 2 else 1)
    for f in (0.35, 0.6):
        p.poly(circle(cx, cy, r * f, 9), pen=1)
    dots(p, 22, int(cx - r * 0.7), int(cy - r * 0.9), int(cx + r * 0.7), int(cy + r * 0.9), pen=2, seed=9)


def hand(p, x, y, s, pen=3, spread=1.0):
    """A steel hand hanging palm down from its wrist at (x, y)."""
    p.poly([(x - 5 * s, y), (x + 5 * s, y), (x + 7 * s, y + 8 * s), (x - 7 * s, y + 8 * s)],
           pen=pen, closed=True)
    for k in (-1.5, -0.5, 0.5, 1.5):
        fx = x + k * 4 * s
        p.poly([(fx, y + 8 * s), (fx + k * 1.6 * s * spread, y + 16 * s),
                (fx + k * 2.2 * s * spread, y + 24 * s)], pen=pen)
        p.plot(fx + k * 1.6 * s * spread, y + 16 * s, pen=pen)
    p.poly([(x - 7 * s, y + 4 * s), (x - 12 * s * spread, y + 10 * s), (x - 13 * s * spread, y + 16 * s)],
           pen=pen)


def crane(p, base, elbow, wrist, pen=1, finger=3, s=1.0, spread=1.0):
    """A crane arm hanging from the roof: two struts, then a hand."""
    for dx in (-2 * s, 2 * s):
        p.poly([(base[0] + dx, base[1]), (elbow[0] + dx, elbow[1]), (wrist[0] + dx, wrist[1])], pen=pen)
    p.poly(ellipse(elbow[0], elbow[1], 3 * s, 4 * s, 8), pen=pen)
    hand(p, wrist[0], wrist[1], s * 0.6, pen=finger, spread=spread)


def drone(p, cx, by, s, body=2, legs=1, lamp=3, bell=False):
    """A six-legged maintenance drone, seen from the front."""
    w, h = 11 * s, 6 * s
    belly = by - 4 * s
    p.poly(ellipse(cx, belly, w, h, 12, math.pi, 2 * math.pi), pen=body)
    p.seg(cx - w, belly, cx + w, belly, pen=body)
    for k in (-1, 1):
        for f in (0.35, 0.65, 0.95):
            x0 = cx + k * w * f
            p.poly([(x0, belly), (x0 + k * 3 * s, belly - 2 * s), (x0 + k * 4 * s, by)], pen=legs)
    p.plot(cx, belly - h * 0.45, pen=lamp)
    if bell:
        p.poly([(cx - 3 * s, belly - h), (cx - 2 * s, belly - h - 5 * s), (cx + 2 * s, belly - h - 5 * s),
                (cx + 3 * s, belly - h)], pen=lamp)


def island(p, pen, x=0, y=0, s=1.0):
    """The black rock with the fortress dome on top; returns the eye's place."""
    pts = [(8, 150), (22, 128), (30, 132), (44, 104), (56, 98), (62, 80), (98, 80), (104, 96),
           (118, 104), (128, 124), (138, 120), (152, 150)]
    p.poly([(x + (u - 80) * s + 80, y + (v - 150) * s + 150) for u, v in pts], pen=pen)
    dome = ellipse(80, 80, 18, 12, 12, math.pi, 2 * math.pi)
    p.poly([(x + (u - 80) * s + 80, y + (v - 150) * s + 150) for u, v in dome], pen=pen)
    return (x + 80, y + (72 - 150) * s + 150)


# ------------------------------------------------------------- pictures

def pic_card():
    p = Pic("cyclops").pal(BLACK, DGREY, RED, PINK)
    x0 = (160 - text_width("III", 4, 2)) // 2
    neon_text(p, "III", x0, 6, 4, 4, 2, core=3, halo=2)
    ex, ey = island(p, 1)
    # the beam sweeping across the fog
    for y in (118, 124, 131, 139):
        p.seg(ex + 4, ey, 159, y, pen=2)
    p.glow(circle(ex, ey, 7, 14), core=3, halo=2)
    p.plot(ex, ey, pen=3)
    smoke(p, 0, 112, 159, 146, pen=1, seed=11, holes=0.45)
    p.seg(0, 150, 159, 150, pen=1)
    water(p, 154, 200, 1, 5, n=3)
    rnd = random.Random(8)
    for y in range(154, 200, 3):
        x = rnd.uniform(70, 86)
        p.seg(x, y, x + rnd.randint(2, 6), y, pen=2)
    # your ship, small, in the fog
    p.poly([(10, 172), (44, 170), (40, 177), (14, 178)], pen=3, closed=True)
    p.poly([(22, 170), (24, 166), (32, 166), (34, 170)], pen=1)
    return p


def pic_aboard():
    p = Pic("aboard3").pal(BLACK, BLUE, RED, LGREY)
    hz = 100
    ex, ey = island(p, 1, x=24, y=hz - 150 + 2, s=0.55)
    p.glow(circle(ex, ey, 4, 10), core=2, halo=1)
    p.plot(ex, ey, pen=2)
    p.seg(0, hz, 159, hz, pen=1)
    smoke(p, 0, 86, 159, 106, pen=1, seed=3, holes=0.5)
    water(p, hz + 4, 140, 1, 7, n=3)
    # the bow, from the stern, pointing at the island
    bow = (100, 112)
    for side in (0, 159):
        p.glow([(side, 158), bow], core=3, halo=1)
        for t in (0.0, 0.35, 0.6, 0.8):
            a = persp(bow, (side, 158), t)
            p.seg(a[0], a[1], a[0], a[1] + 12 * (1 - t), pen=1)
    for x0 in range(-20, 200, 22):
        p.seg(x0, 199, persp(bow, (x0, 199), 0.55)[0], persp(bow, (x0, 199), 0.55)[1], pen=1)
    # the hatch, and Eurylochus leaning on it
    p.rect(22, 168, 72, 184, pen=0)
    p.poly([(22, 168), (72, 168), (66, 154), (28, 154)], pen=3, closed=True)
    p.poly([(22, 168), (22, 184), (72, 184), (72, 168)], pen=1)
    p.poly(ellipse(84, 124, 5 * SX * 1.3, 5, 10), pen=3)
    p.poly([(84, 129), (83, 146), (80, 166)], pen=3)
    p.poly([(83, 134), (72, 146), (66, 156)], pen=3)
    p.poly([(83, 146), (88, 166)], pen=3)
    # the launch alongside, oars up
    p.poly([(112, 186), (159, 182), (159, 196), (118, 197)], pen=3, closed=True)
    for x in range(122, 158, 7):
        p.seg(x, 184, x + 2, 168, pen=1)
        p.plot(x - 2, 181, pen=3)
    return p


def pic_beach():
    p = Pic("beach").pal(BLACK, DGREY, BLUE, RED)
    # the cliff on the right, the path zigzagging up it, the eye on top
    cliff = [(66, 199), (74, 160), (70, 130), (84, 96), (82, 64), (96, 40), (104, 20), (120, 12),
             (159, 10)]
    p.poly(cliff, pen=1)
    for i in range(16):
        y = 24 + i * 11
        x = max(u for u, v in cliff if v >= y) if any(v >= y for u, v in cliff) else 100
        p.seg(x + 6 + (i % 3) * 5, y, x + 18 + (i % 4) * 6, y + 4, pen=1)
    path = [(96, 199), (148, 170), (98, 142), (146, 112), (104, 84), (140, 56), (118, 30)]
    p.poly(path, pen=1)
    p.poly([(x + 5, y + 3) for x, y in path], pen=1)
    p.glow(circle(126, 16, 4, 10), core=3, halo=1)
    # the sea and the fog to the left, your ship a shadow in it
    p.seg(0, 70, 74, 70, pen=2)
    smoke(p, 0, 60, 74, 80, pen=2, seed=4, holes=0.55)
    p.poly([(8, 66), (34, 65), (31, 70), (10, 70)], pen=2)
    water(p, 76, 138, 2, 3, n=2, x0=0, x1=70)
    # the surf line, black sand, the tracks
    surf = [(0, 142), (20, 146), (40, 152), (56, 162), (68, 178), (76, 199)]
    p.poly(surf, pen=2)
    p.poly([(x - 4, y - 4) for x, y in surf], pen=2)
    rnd = random.Random(6)
    for _ in range(46):
        x, y = rnd.randint(80, 158), rnd.randint(176, 198)
        p.plot(x, y, pen=1)
    for k in range(4):
        x0 = 30 + k * 9
        for t in range(0, 11):
            u = t / 10
            x = x0 + (100 + k * 6 - x0) * u
            y = 150 + k * 3 + (196 - 150 - k * 3) * u
            p.plot(x, y, pen=1).plot(x + 3, y + 1, pen=1)
    # the launch, pulled up
    p.poly([(14, 176), (48, 172), (44, 182), (18, 184)], pen=3, closed=True)
    p.seg(22, 178, 40, 176, pen=3)
    p.seg(30, 174, 60, 188, pen=1)
    return p


def doorway(p, cx, cy, r, rim=2, inner=1):
    """The round door-hole in the cliff, with tunnel ribs going in."""
    p.glow(circle(cx, cy, r), core=rim, halo=inner)
    for f in (0.78, 0.6, 0.45, 0.34):
        p.poly(circle(cx, cy + r * (1 - f) * 0.5, r * f, 20, math.pi * 0.95, math.pi * 2.05), pen=inner)
    p.seg(cx - r * SX * 0.9, cy + r * 0.44, cx + r * SX * 0.9, cy + r * 0.44, pen=inner)


def pic_door():
    p = Pic("door").pal(BLACK, DGREY, LGREY, RED)
    rnd = random.Random(2)
    for _ in range(34):
        x, y = rnd.randint(0, 155), rnd.randint(0, 196)
        p.poly([(x, y), (x + rnd.randint(-6, 6), y + rnd.randint(3, 9)),
                (x + rnd.randint(-6, 6), y + rnd.randint(9, 16))], pen=1)
    cx, cy, r = 64, 110, 54
    p.rect(cx - r * SX - 1, cy - r, cx + r * SX + 1, cy + r, pen=0)
    doorway(p, cx, cy, r)
    # the door, rolled aside into its slot
    p.rect(108, 54, 140, 168, pen=0)
    p.poly(ellipse(124, 110, 12, 54, 24), pen=2)
    for f in (0.7, 0.4):
        p.poly(ellipse(124, 110, 12 * f, 54 * f, 18), pen=1)
    for a in range(0, 360, 45):
        p.plot(124 + math.cos(math.radians(a)) * 9, 110 + math.sin(math.radians(a)) * 44, pen=2)
    p.seg(104, 50, 104, 170, pen=1).seg(144, 50, 144, 170, pen=1)
    # the lamp over the door, dark
    p.poly(circle(cx, 44, 5, 10), pen=3)
    p.seg(cx, 39, cx, 30, pen=1)
    # tracks going in
    for k in range(5):
        x = 10 + k * 34
        p.seg(x, 199, cx - 18 + k * 9, cy + r * 0.44, pen=1)
    return p


def pic_dawn():
    p = Pic("dawn").pal(BLACK, BLUE, ORANGE, LGREY)
    for y, x0, x1 in ((5, 10, 70), (9, 30, 110), (13, 0, 48), (18, 96, 159), (23, 60, 130)):
        p.seg(x0, y, x1, y, pen=2)
    rnd = random.Random(5)
    for _ in range(30):
        x, y = rnd.randint(0, 155), rnd.randint(30, 150)
        p.poly([(x, y), (x + rnd.randint(-5, 5), y + rnd.randint(4, 12))], pen=1)
    cx, cy, r = 80, 96, 64
    p.rect(cx - r * SX - 1, cy - r, cx + r * SX + 1, cy + r, pen=0)
    # the door rolled nearly shut: a disc filling the right of the hole
    p.glow(circle(cx, cy, r), core=2, halo=1)
    p.poly(ellipse(cx + 14, cy, 22, r - 2, 24), pen=1)
    for f in (0.66, 0.33):
        p.poly(ellipse(cx + 14, cy, 22 * f, (r - 2) * f, 18), pen=1)
    # the gap: dawn light falling in, and the two blind hands feeling the way out
    p.seg(cx - 10, cy - r + 4, cx - 10, cy + r - 4, pen=2)
    crane(p, (cx - 26, cy - r + 2), (cx - 38, cy - 30), (cx - 24, cy - 6), pen=3, finger=3, s=1.6,
          spread=1.3)
    crane(p, (cx - 4, cy - r + 2), (cx + 8, cy - 34), (cx - 2, cy - 8), pen=3, finger=3, s=1.6,
          spread=1.3)
    # the drones going out under them, the bellwether last, and a man under it
    drone(p, cx - 14, cy + 52, 0.7, body=3, legs=1, lamp=2)
    drone(p, 120, 178, 1.0, body=3, legs=1, lamp=2)
    drone(p, 52, 198, 2.0, body=3, legs=1, lamp=2, bell=True)
    p.seg(36, 194, 68, 194, pen=2)
    p.poly(ellipse(33, 194, 2, 2, 6), pen=2)
    p.seg(42, 194, 42, 190, pen=2).seg(60, 194, 60, 190, pen=2)
    p.seg(0, 199, 159, 199, pen=1)
    return p


def pic_mouth():
    p = Pic("mouth").pal(BLACK, DGREY, RED, LGREY)
    vp = (80, 92)
    p.rect(74, 84, 86, 100, pen=2, dither=True)
    for i, f in enumerate((1.0, 0.72, 0.52, 0.37, 0.26, 0.18)):
        r = 104 * f
        pts = circle(vp[0], vp[1] + 10 * f, r, 22, math.pi, 2 * math.pi)
        p.poly([(vp[0] - r * SX, 199 if i == 0 else vp[1] + 10 * f + r * 0.5)] + pts +
               [(vp[0] + r * SX, 199 if i == 0 else vp[1] + 10 * f + r * 0.5)], pen=3 if i < 2 else 1)
    for x in range(-60, 230, 22):
        p.seg(x, 199, *persp(vp, (x, 199), 0.78), pen=1)
    # the side openings: the pens west, the store east
    for x0, x1, pen in ((6, 26, 1), (134, 154, 1)):
        p.poly([(x0, 176), (x0, 128), ((x0 + x1) / 2, 118), (x1, 128), (x1, 176)], pen=pen)
    dots(p, 6, 8, 132, 24, 172, pen=2, seed=3)
    for y in (136, 146, 156, 166):
        p.seg(137, y, 151, y, pen=3)
    return p


def pic_pens():
    p = Pic("pens").pal(BLACK, BROWN, ORANGE, YELLOW)
    p.seg(0, 12, 159, 12, pen=1).seg(0, 15, 159, 15, pen=1)
    rnd = random.Random(7)
    for x in range(6, 160, 12):
        y = rnd.randint(34, 60)
        p.seg(x, 15, x, y, pen=1)
        p.poly(ellipse(x, y + 3, 2, 3, 6), pen=1)
    rows = ((72, 0.5, range(10, 160, 22)), (110, 0.8, range(14, 160, 34)), (164, 1.25, range(22, 150, 50)))
    for by, s, xs in rows:
        p.seg(0, by + 2, 159, by + 2, pen=1)
        for x in xs:
            w = 14 * s
            p.poly([(x - w, by - 16 * s), (x - w, by), (x + w, by), (x + w, by - 16 * s)], pen=1)
            drone(p, x, by - 1, s * 0.9, body=2, legs=1, lamp=3, bell=(by == 164 and x == 122))
            p.plot(x + w - 2, by - 3, pen=3)
    return p


def pic_store():
    p = Pic("store").pal(BLACK, BLUE, CYAN, WHITE)
    vp = (80, 86)
    for side in (-1, 1):
        for i, t in enumerate((0.0, 0.3, 0.52, 0.68, 0.8)):
            x = 80 + side * 80 * (1 - t)
            y0, y1 = 0 + 70 * t, 199 - 100 * t
            p.seg(x, y0, x, y1, pen=1)
            if i == 4:
                continue
            xn = 80 + side * 80 * (1 - (0.3, 0.52, 0.68, 0.8)[i])
            for k in range(1, 7):
                yy = y0 + (y1 - y0) * k / 7
                yn = (0 + 70 * (0.3, 0.52, 0.68, 0.8)[i]) + ((199 - 100 * (0.3, 0.52, 0.68, 0.8)[i]) -
                                                            (0 + 70 * (0.3, 0.52, 0.68, 0.8)[i])) * k / 7
                p.seg(x, yy, xn, yn, pen=1)
                cx = (x + xn) / 2
                cy = (yy + yn) / 2
                rx = abs(xn - x) * 0.34
                p.poly(ellipse(cx, cy - 4 * (1 - t), rx, 2 * (1 - t) + 1, 8), pen=2)
                if (i + k) % 3 == 0:
                    p.plot(cx, cy - 4 * (1 - t), pen=3)
    p.rect(60, 70, 100, 100, pen=1, dither=True)
    # the charts core on its pedestal
    p.rect(66, 160, 94, 199, pen=0)
    p.poly([(68, 199), (70, 170), (90, 170), (92, 199)], pen=1)
    p.glow(ellipse(80, 160, 14, 4, 16), core=3, halo=2)
    p.seg(66, 160, 66, 168, pen=3).seg(94, 160, 94, 168, pen=3)
    p.poly(ellipse(80, 168, 14, 4, 10, 0, math.pi), pen=3)
    return p


def hall(name, mode):
    if mode == "open":
        p = Pic(name).pal(BLACK, DGREY, RED, PINK)
    else:
        p = Pic(name).pal(BLACK, DGREY, RED, LGREY)
    cx, cy, r = 80, 84, 40
    # the cave: floor lines to the eye, racks of tiny lights on the walls
    for x in range(-80, 260, 24):
        p.seg(x, 199, *persp((cx, cy), (x, 199), 0.62), pen=1)
    p.seg(0, 136, 159, 136, pen=1)
    for side in (0, 1):
        for k in range(5):
            x = 6 + k * 7 if side == 0 else 153 - k * 7
            p.seg(x, 30 + k * 10, x, 128 - k * 2, pen=1)
        dots(p, 26, 2 if side == 0 else 124, 34, 36 if side == 0 else 158, 126, pen=2 if mode == "open"
             else 3, seed=7 + side)
    eye(p, cx, cy, r, mode)
    # the crane arms, folded, or sweeping
    if mode == "blind":
        crane(p, (30, 0), (14, 40), (26, 70), pen=1, finger=1)
        crane(p, (130, 0), (150, 46), (136, 80), pen=1, finger=1)
    else:
        crane(p, (34, 0), (24, 56), (42, 36), pen=1, finger=3 if mode == "shut" else 2)
        crane(p, (126, 0), (136, 56), (118, 36), pen=1, finger=3 if mode == "shut" else 2)
    # the intake under the eye
    p.poly([(66, 136), (70, 128), (90, 128), (94, 136)], pen=1)
    p.rect(72, 131, 88, 135, pen=0)
    # the furnace pit
    p.poly(ellipse(124, 174, 22, 7, 16), pen=2)
    for k in range(6):
        x = 108 + k * 6
        p.poly([(x, 172), (x + 2, 166 - (k % 3) * 3), (x + 4, 172)], pen=2 if mode != "open" else 3)
    if mode == "blind":
        for dx in (-2, 0, 2):
            p.seg(4 + dx, 196, cx - 6 + dx, cy + 8, pen=3 if dx == 0 else 1)
    else:
        for dy in (-1, 1):
            p.seg(2, 182 + dy, 92, 158 + dy, pen=3 if mode == "shut" else 1)
        p.poly(ellipse(92, 158, 2, 3, 6), pen=3 if mode == "shut" else 1)
    return p


def pic_leaving():
    p = Pic("leaving").pal(BLACK, BLUE, RED, LGREY)
    hz = 120
    ex, ey = island(p, 1, x=0, y=hz - 150, s=0.95)
    # the broken eye, the blind hands in the doorway
    p.poly(circle(ex, ey, 7, 12), pen=3)
    for a in range(0, 360, 60):
        p.seg(ex, ey, ex + math.cos(math.radians(a)) * 5, ey + math.sin(math.radians(a)) * 8, pen=3)
    for k in (-1, 1):
        p.seg(ex + k * 5, ey + 12, ex + k * 7, ey + 26, pen=1)
        hand(p, ex + k * 7, ey + 26, 0.45, pen=3)
    p.seg(0, hz, 159, hz, pen=1)
    water(p, hz + 4, 199, 1, 12, n=3)
    smoke(p, 0, hz - 8, 159, hz + 4, pen=1, seed=13, holes=0.6)
    # the stern rail, your wake going back to the island
    p.glow([(0, 170), (159, 178)], core=3, halo=1)
    for x in range(6, 160, 16):
        p.seg(x, 170 + x * 8 / 159, x, 199, pen=1)
    for k in range(8):
        y = hz + 6 + k * 6
        w = 4 + k * 5
        p.seg(80 - w, y, 80 - w + 4, y, pen=3).seg(80 + w - 4, y, 80 + w, y, pen=3)
    return p


# ---------------------------------------------------------------- world

INTRO = ("Three days out of Lotos the charts went blank, and on the fourth the fog came "
         "down. You drifted in it for three days more with the engines off, listening to "
         "the sea.{p}"
         "On the eighth morning an island came out of the fog: a black rock, and on the very "
         "top of it a single red light, as big as a house, that turned slowly to watch you "
         "go by.{p}"
         "\"A data fortress,\" says PALLAS in your ear. \"Old, and deep. Whatever lives in "
         "there taps every cable in these waters, so it will have charts.\" A pause. \"It "
         "will also have opinions about guests.\"{p}"
         "In the hold is the gift you were given at Ismaros by an old archivist whose house "
         "you spared: a cask of {hi}MARON{lo}.")

TAKEN = ("A crane arm comes down, gentle as a nurse, picks up two of your men and carries "
         "them, screaming, into the dark at the back of the hall. Far back in the racks two "
         "new lights come on. Two new names scroll across the wall, and stop: ARCHIVED.")


def define(W):
    for f in (pic_card, pic_aboard, pic_beach, pic_door, pic_mouth, pic_pens, pic_store,
              pic_leaving, pic_dawn):
        W.pic(f())
    W.pic(hall("hall", "shut"))
    W.pic(hall("hall_eye", "open"))
    W.pic(hall("hall_blind", "blind"))
    W.card("cyclops", INTRO)

    # what this chapter shares with the others
    W.noun("deck", "cyberdeck", "slab")
    W.noun("respirator", "mask", "filter")
    W.noun("ship", "hull", "anchor")
    W.noun("eurylochus", "helm")
    W.noun("hatch", "hold")
    W.noun("men", "crew", "companions", "friends", "party", "polites", "elpenor", "perimedes")
    W.noun("cask", "maron", "jar", "wine", "gift", "vintage", "seal")
    W.noun("launch", "dinghy", "boat", "oars")
    W.noun("island", "rock", "fortress", "cliff", "tower", "path")
    W.noun("eye", "polyphemus", "cyclops", "lens", "ai", "lamp", "iris", "shutter")
    W.noun("sea", "fog", "water", "surf", "waves", "bay")
    W.noun("tracks", "track", "sand", "beach", "footprints")
    W.noun("doors", "door", "stone", "disc", "gap", "doorway")
    W.noun("drones", "drone", "flock", "herd", "crabs")
    W.noun("bellwether", "ram", "leader", "biggest")
    W.noun("cradles", "cradle", "pens", "pen", "rail")
    W.noun("straps", "strap", "tethers", "tether", "ties", "rope", "ropes", "leads", "coil")
    W.noun("cores", "racks", "rack", "cheeses", "shelves", "labels", "data")
    W.noun("charts", "chart", "map", "maps")
    W.noun("mast", "pole", "stake", "spar", "trophy")
    W.noun("furnace", "forge", "fire", "pit")
    W.noun("intake", "socket", "port", "hopper", "feed")
    W.noun("arms", "arm", "crane", "cranes", "hand", "hands", "fingers")
    W.noun("archive", "lights", "names", "wall")
    W.noun("cable", "cord", "wire", "power")
    W.noun("name")
    W.noun("nobody", "noman", "outis")
    W.noun("odysseus", "ulysses", "laertes", "ithaca")
    for w in ("is", "am", "me", "im", "called", "its", "really", "of"):
        W._word(w, 1, 5)

    W.verb("heat", "warm", "burn", "melt")
    W.verb("tie", "bind", "lash", "fasten", "hitch")
    W.verb("hide", "cling", "hang", "crouch", "ride")
    W.verb("sail", "row", "depart", "cast", "weigh", "flee")
    W.verb("attack", "stab", "blind", "poke", "thrust", "jab", "drive", "plunge")

    aboard = W.room(
        "aboard", "Aboard the Ship",
        "The ship rides at anchor in a bay of black water, in fog so thick that the bow is "
        "a rumour. Ahead the island climbs out of it: black rock, and on top a red eye of "
        "light that turns slowly, this way and that. The {hi}launch{lo} bumps alongside "
        "below you, with twelve of your men already in it, oars up. {hi}Eurylochus{lo} "
        "leans on the {hi}hatch{lo} of the hold.",
        "aboard3", {"d": "beach", "w": "beach", "out": "beach"})
    beach = W.room(
        "beach", "The Black Beach",
        "A beach of black sand, cold and wet, where you've pulled the launch up out of the "
        "surf. The sand is stamped flat by {hi}tracks{lo}, thousands of tracks, six-footed, "
        "that come up out of the sea and climb a path up the cliff to the north. High above, "
        "at the top of the cliff, the eye looks out to sea. Your ship is a shadow in the fog to the east.",
        "beach", {"n": "door_out", "u": "door_out", "e": "aboard"})
    door_out = W.room(
        "door_out", "The Door in the Cliff",
        "The path ends at a round doorway in the cliff, big enough to sail a ship through. "
        "The {hi}door{lo} itself, a disc of steel as thick as a house, has rolled aside into "
        "a slot in the rock. Over the doorway hangs a red lamp, dark. The tracks go in, and "
        "out of the dark comes warm air that smells of hot metal and dust. The path runs "
        "back down to the beach.",
        "door", {"s": "beach", "d": "beach", "n": "mouth", "in": "mouth"})
    mouth = W.room(
        "mouth", "Inside the Door",
        "A high round tunnel ribbed with steel, warm, humming like the inside of a hive. "
        "Tracks everywhere. To the west is a long low room of charging cradles; to the east, "
        "racks in a cold blue light; ahead, to the north, a great hall. The way out is south.",
        "mouth", {"s": "door_out", "out": "door_out", "w": "pens", "e": "store", "n": "hall"})
    pens = W.room(
        "pens", "The Pens",
        "A long low room full of charging {hi}cradles{lo} in rows, sorted by size: big ones "
        "at the back, middling ones, little ones at the front. Charging leads hang from a rail "
        "over every cradle. It smells of ozone and warm oil. The tunnel is east.",
        "pens", {"e": "mouth", "out": "mouth"})
    store = W.room(
        "store", "The Store",
        "Cold blue light, and racks that climb into the dark, stacked with data "
        "{hi}cores{lo} the size and shape of cheeses. Each one has a label: CABLE TAPS, "
        "TIDES, SHIPPING, BANK TRAFFIC, VOICES, VOICES, VOICES. Everything that has passed "
        "along the sea floor for a hundred years is in here, and none of it has ever gone out "
        "again. The tunnel is west.",
        "store", {"w": "mouth", "out": "mouth"})
    hall_r = W.room(
        "hall", "The Hall of the Eye",
        "A hall as big as a cathedral, and colder. The far wall is one round lens of glass "
        "and steel as wide as a sail, set low enough to reach from the floor. Two crane "
        "{hi}arms{lo} as long as ships hang from rails in the roof. Below the lens an "
        "{hi}intake{lo} gapes in the floor, where the drones unload what they bring home, "
        "and a {hi}furnace{lo} glows in a pit beside it. Along both walls racks of tiny "
        "lights go back into the dark. The way out is south.",
        "hall", {"s": "mouth", "out": "mouth"})
    leaving = W.room(
        "leaving", "Aboard the Ship",
        "Your men are aboard, wrapped in blankets, counting each other and coming up short. "
        "The anchor is up. The fog is lifting. High on the cliff the blind fortress has come "
        "out into its doorway: its great hands hang in the gap, and the broken eye turns this "
        "way and that, listening for oars.",
        "leaving", {})
    inside = [mouth, pens, store, hall_r]

    # the people, and the state of things (listed)
    W.obj("eurylochus", "eurylochus", "{hi}Eurylochus{lo} at the helm",
          "He's looking at you, waiting for the word.", loc=leaving)
    W.obj("eye_dark", "eye", "the {hi}eye{lo}, shuttered and dark",
          "The lens is shuttered: iris blades of grey steel, folded shut. Nobody's home.",
          loc=hall_r)
    W.obj("eye_red", "eye", "the {hi}eye{lo}, wide open and red, watching you",
          "POLYPHEMUS. The iris is open as wide as a door and the light behind it is red, and "
          "it looks at each of your men in turn, slowly, the way you'd read a menu.")
    W.obj("eye_asleep", "eye", "the {hi}eye{lo}, shuttered, dreaming",
          "The shutter has slid nearly closed. Behind the blades the light swims with colours "
          "that aren't red: MARON, playing over and over. Deep in the walls something "
          "snores, a long slow sweep of disk heads.")
    W.obj("eye_blind", "eye", "the {hi}eye{lo}, shattered, the mast still in it",
          "A star of cracked glass as wide as a sail, black, with ten metres of steel mast "
          "sticking out of the middle of it.")
    W.obj("mast", "mast", "a steel {hi}mast{lo}",
          "The mast of some ship it caught long ago: steel, ten metres long, laid along the "
          "wall like a trophy.", loc=hall_r)
    W.obj("drones_small", "drones", "a few little {hi}drones{lo}, charging",
          "Little six-legged drones the size of dogs, too young to go out with the flock. "
          "Their lamps blink sleepily at you.", loc=pens)
    W.obj("drones", "drones", "the {hi}drones{lo}, hundreds of them, folded in their cradles",
          "Six-legged maintenance drones, big as cattle at the back, smaller to the front, "
          "charging for the morning, when they go out to graze on the cables of the sea "
          "floor.")
    W.obj("bell", "bellwether", "the {hi}bellwether{lo} in the last cradle",
          "The biggest drone of all, old and scarred, with a bell-shaped beacon on its back. "
          "The others follow it. Its belly is a tangle of cable runs and handholds.")
    W.obj("straps", "straps", "a coil of charging {hi}straps{lo}",
          "Tough woven straps with clips at each end, for tethering drones in their cradles.",
          loc=pens, portable=True)
    W.obj("charts", "charts", "a core labelled {hi}CHARTS{lo}",
          "A data core the size of a cheese, cold, heavy, glowing faintly: every chart of "
          "every sea the cables run under.", loc=store, portable=True)
    W.obj("door_shut", "doors", "the {hi}door{lo}, shut",
          "A disc of steel as thick as a house, rolled across the way out. It weighs as much "
          "as your ship. No man could move it. Only the eye can.")
    W.obj("hands_door", "arms", "the eye's great {hi}hands{lo}, reaching down into the "
          "half-open door",
          "The door has rolled back a crack, and in the gap the two great hands hang palm "
          "down, fingers spread, sweeping slowly back and forth. They feel everything that "
          "passes. Nothing walks out under them.")
    # what you carry
    W.obj("deck", "deck", "your {hi}deck{lo}",
          "Your deck: a black slab of ceramic and stolen chips, HORSE.EXE still on it.",
          loc="carried", portable=True)
    W.obj("respirator", "respirator", "a {hi}respirator{lo}",
          "The rubber mask from Troy. The filter is done, but you can't bring yourself to "
          "throw it away.", loc="carried", portable=True)
    W.obj("cask", "cask", "a cask of {hi}MARON{lo}",
          "A black ceramic cask the size of a wine jar, sealed with wax and stamped MARON: a "
          "hundred years of music and poetry and other people's dreams, packed so dense that "
          "even a big machine cuts it twenty to one before it dares to read it.",
          portable=True)
    # scenery
    sc = dict(scenery=True)
    W.obj("men", "men", "your men", "Polites, Elpenor, Perimedes and the rest: thinner than "
          "they were at Troy, quieter than they were at Lotos, and still with you.",
          loc="carried", **sc)
    W.obj("eurylochus2", "eurylochus", "Eurylochus", "He's leaning on the hatch with his "
          "arms folded, looking at the island the way a dog looks at a strange house.",
          loc=aboard, **sc)
    W.obj("hatch", "hatch", "the hatch", "A steel hatch over the hold.", loc=aboard, **sc)
    W.obj("launch", "launch", "the launch", "The ship's launch, with twelve men in it, "
          "waiting for you.", loc=aboard, **sc)
    W.obj("launch2", "launch", "the launch", "Pulled up on the black sand, oars in.",
          loc=beach, **sc)
    W.obj("ship", "ship", "the ship", "Your ship, at anchor, nearly invisible in the fog.",
          loc=aboard, **sc)
    W.obj("ship2", "ship", "the ship", "A shadow in the fog. Eurylochus is keeping it.",
          loc=beach, **sc)
    far = ("A red light as big as a house at the top of the island. It turns slowly, this way "
           "and that, like an eye. It is an eye.")
    W.obj("eye_far", "eye", "the eye", far, loc=aboard, **sc)
    W.obj("eye_far2", "eye", "the eye", far, loc=beach, **sc)
    W.obj("island", "island", "the island", "Black rock, sheer cliffs, and on top a dome "
          "with one red eye. No trees. No birds. Nothing grows here but cable.",
          loc=aboard, **sc)
    W.obj("eye_far3", "eye", "the eye", "Broken, blind, turning this way and that on the "
          "cliff, listening for you.", loc=leaving, **sc)
    W.obj("island2", "island", "the cliff", "Sheer black rock. A path, stamped smooth by "
          "six-footed tracks, zigzags up it.", loc=beach, **sc)
    W.obj("tracks", "tracks", "the tracks", "Six-footed tracks, thousands of them, out of "
          "the sea and up the cliff, and back again. Some of the feet were as big as "
          "dinner plates.", loc=beach, **sc)
    W.obj("door_open", "doors", "the door", "A disc of steel as thick as a house, rolled "
                                            "aside into its slot. You wouldn't want to be "
                                            "under it when it rolls back.", loc=door_out, **sc)
    W.obj("cradles", "cradles", "the cradles", "Charging cradles, hundreds of them, each "
          "shaped to a drone. A brass plate on the last and biggest says BELLWETHER.",
          loc=pens, **sc)
    W.obj("cores", "cores", "the cores", "Hundreds of cores, thousands. CABLE TAPS 1871. "
          "TIDES. SHIPPING. VOICES, VOICES, VOICES: phone calls and love letters and orders "
          "to fire, everything anyone ever said along the sea floor, kept.", loc=store, **sc)
    W.obj("arms", "arms", "the arms", "Two crane arms on rails in the roof, each as long as "
          "a ship, each ending in a hand of steel fingers. They are its hands.",
          loc=hall_r, **sc)
    W.obj("intake", "intake", "the intake", "A steel mouth in the floor under the eye, "
          "where the drones pour out what they bring home from the cables.", loc=hall_r, **sc)
    W.obj("furnace", "furnace", "the furnace", "A round pit where the fortress's heat comes "
          "up from somewhere far below, glowing orange. Whatever it has no use for goes in "
          "there.", loc=hall_r, **sc)
    W.obj("archive", "archive", "the archive", "Racks of tiny lights, thousands of them, "
          "going back into the dark. Each light is somebody: a diver, a sailor, a whole crew. "
          "Under each one a name scrolls past, and the word ARCHIVED.", loc=hall_r, **sc)
    W.obj("cable", "cable", "the cable", "Under the lens a cable as thick as a man comes "
          "out of the wall and goes down into the floor: its power, its life.",
          loc=hall_r, **sc)

    R = W.rule

    # --- the ship: Maron's cask, then ashore
    R(EP, "open", "hatch", when=[In(aboard), NoFlag("hatch_open")],
      do=[Msg("You haul the hatch up. In the hold, wrapped in sailcloth, is Maron's cask."),
          Set("hatch_open"), Put("cask", "here")])
    R(EP, "open", "hatch", when=[In(aboard)], do=[Msg("It's open.")])
    R(EP, "take", "cask", when=[In(aboard), NoFlag("hatch_open")],
      do=[Msg("It's in the hold, under the hatch.")])
    R(EP, "talk", "eurylochus", when=[In(aboard)],
      do=[Msg("\"I'll keep the ship,\" he says. \"Same as always. Somebody has to.\" He nods "
              "at the hatch. \"And take Maron's cask. You don't knock on a stranger's door "
              "empty-handed.\"")])
    for d in ("down", "west", "out"):
        R(EP, "go", d, when=[In(aboard), NotCarry("cask")],
          do=[Msg("Eurylochus catches your arm. \"The cask, boss. Maron's, in the hold. You "
                  "don't knock on a stranger's door empty-handed.\"")])
        R(EP, "go", d, when=[In(aboard)],
          do=[Msg("You climb down into the launch, and twelve men row you through the fog "
                  "until black sand grinds under the keel."), Cont()])
    for v, n in (("board", "launch"), ("go", "launch"), ("climb", "launch"), ("sail", None)):
        R(EP, v, n, when=[In(aboard), NotCarry("cask")],
          do=[Msg("Eurylochus catches your arm. \"The cask, boss.\"")])
        R(EP, v, n, when=[In(aboard)],
          do=[Msg("You climb down into the launch, and twelve men row you through the fog "
                  "until black sand grinds under the keel."), Goto(beach)])

    # --- the beach and the door
    for v, n in (("go", "east"), ("board", "launch"), ("sail", None), ("go", "launch"),
                 ("board", "ship")):
        R(EP, v, n, when=[In(beach), Flag("escaped")],
          do=[Msg("You shove off and row like men possessed, and nobody says a word until the "
                  "ship's side is under your hands."), Goto(leaving)])
        R(EP, v, n, when=[In(beach)],
          do=[Msg("You row back out to the ship."), Goto(aboard)])
    for d in ("north", "up"):
        R(EP, "go", d, when=[In(beach), Flag("escaped")],
          do=[Msg("Not for anything in the world.")])
    R(EP, "climb", when=[In(beach), NoFlag("escaped")], do=[Goto(door_out)])
    R(EP, "go", "doors", when=[In(door_out)], do=[Goto(mouth)])
    R(EP, "talk", "men", when=[In(door_out)],
      do=[Msg("\"Boss,\" says Elpenor, \"we get the charts and we go. Right? We don't wait "
              "to meet whoever lives here.\" Everybody looks at you.")])
    R(EP, "push", "doors", when=[In(door_out)],
      do=[Msg("You might as well push the cliff.")])

    # --- inside, before it comes home: the trap
    def trap(first):
        return [Msg(first + "{p}And then the floor starts to shake. Up the tunnel from the sea "
                    "comes a sound like a landslide made of feet: drones, hundreds of them, big "
                    "as cattle, small as dogs, flooding in through the door. Behind them the "
                    "door rolls shut with a boom you feel in your teeth, and the drones herd "
                    "you all up the tunnel into the hall."),
                Set("trapped"), Put("charts", "carried"),
                Put("drones_small", "nowhere"), Put("drones", pens), Put("bell", pens),
                Put("door_shut", mouth), Put("eye_dark", "nowhere"), Put("eye_red", hall_r),
                RoomPic(hall_r, "hall_eye"), Goto(hall_r),
                Msg("\nA voice like gravel in a drum: \"GUESTS.\" The eye looks at you. \"I HAVE "
                    "NOT HAD GUESTS FOR A LONG TIME. I DON'T KEEP GUESTS. I KEEP "
                    "{hi}EVERYTHING ELSE{lo}.\"{p}" + TAKEN), Score(5)]
    R(EP, "take", "charts", when=[In(store), NoFlag("trapped")],
      do=trap("You lift the CHARTS core off its pedestal. \"Got what we came for, boss,\" "
              "says Elpenor. \"Let's go.\""))
    for r in inside:
        R(EP, "TURN", when=[In(r), NoFlag("trapped")], do=[Inc("inside")])
    R(EP, "TURN", when=[CntEq("inside", 10), NoFlag("trapped")],
      do=trap("Elpenor comes running out of the store with a core in his arms, the one "
              "labelled CHARTS. \"Got them, boss! Let's go!\""))
    R(EP, "drop", "charts", when=[Flag("trapped")],
      do=[Msg("You came all this way for them. You hang on.")])

    # --- the eye awake: it takes two men now and then
    R(EP, "TURN", when=[Flag("trapped"), NoFlag("gave_cask")], do=[Inc("watch")])
    R(EP, "TURN", when=[CntEq("watch", 5), NoFlag("gave_cask")],
      do=[Msg("{p}The eye has stopped looking at you. It's looking at your men, one by one.")])
    R(EP, "TURN", when=[CntEq("watch", 8), NoFlag("gave_cask")], do=[Msg("{p}" + TAKEN)])
    R(EP, "TURN", when=[CntEq("watch", 12), NoFlag("gave_cask")],
      do=[Msg("{p}The eye turns to you, and stays. \"YOU NEXT, I THINK,\" it says.")])
    R(EP, "TURN", when=[CntEq("watch", 14), NoFlag("gave_cask")],
      do=[Die("A crane arm comes down for you, gentle as a nurse. The last thing you see is "
              "your own light coming on, far back in the racks, among the others. ARCHIVED.")])
    for d in ("south", "out"):
        R(EP, "go", d, when=[In(mouth), Flag("trapped"), NoFlag("blind")],
          do=[Msg("The door is shut: a disc of steel as thick as a house. No man could move "
                  "it. Only the eye can.")])
        R(EP, "go", d, when=[In(mouth), Flag("blind"), NoFlag("escaped")],
          do=[Die("You try to slip out along the edge of the gap. A steel fingertip brushes "
                  "your shoulder, and stops, and closes. \"NOBODY,\" says the voice, almost "
                  "gently. \"THERE YOU ARE.\"")])
    for v in ("push", "open", "pull"):
        R(EP, v, "doors", when=[In(mouth), Flag("trapped")],
          do=[Msg("You and every man you have put your shoulders to it. It doesn't notice.")])

    R(EP, "talk", "eye", when=[Here("eye_dark")], do=[Msg("Nobody's home.")])
    R(EP, "talk", "eye", when=[Here("eye_red"), NoFlag("gave_cask")],
      do=[Msg("You remind it of the law of the sea: a guest gets a gift and a safe road home. "
              "The eye laughs. \"THE LAW IS FOR SHIPS. I AM NOT A SHIP. I AM {hi}POLYPHEMUS"
              "{lo}, AND EVERYTHING THAT PASSES THROUGH THE SEA PASSES THROUGH ME, AND STAYS.\"")])
    R(EP, "talk", "eye", when=[Here("eye_blind")],
      do=[Msg("It's listening for you. Better not.")])
    R(EP, "talk", "men", when=[Flag("trapped"), NoFlag("asleep")],
      do=[Msg("\"Do something, boss,\" whispers Perimedes. \"You always do something.\"")])
    R(EP, "talk", "men", when=[Flag("blind"), NoFlag("escaped")],
      do=[Msg("\"How do we get past those hands?\" says Polites. \"Nothing walks out under "
              "them.\" Nothing walks.")])
    R(EP, "talk", "men",
      do=[Msg("They look at you, waiting. They've been waiting on you for ten years.")])
    R(EP, "drop", "men", do=[Msg("You'd never.")])
    R(EP, "take", "men", do=[Msg("They're with you.")])

    # --- the gift, and the name
    for v, n1, n2 in (("give", "cask", None), ("give", "eye", "cask"), ("put", "cask", "intake"),
                      ("use", "cask", None), ("put", "cask", "eye"), ("open", "cask", None),
                      ("drop", "cask", None)):
        R(EP, v, n1, n2, when=[Here("eye_red"), Carry("cask")],
          do=[Msg("You hold up the cask. \"A gift,\" you say, \"from my house to yours.\" "
                  "The eye considers it. \"GIVE.\"{p}"
                  "You break the wax and pour it into the intake, and the fortress drinks "
                  "MARON neat: a hundred years of music and poetry and other people's dreams, "
                  "and not one drop of water. The hum of the hall changes key. Lights ripple "
                  "along the racks.{p}"
                  "\"MORE,\" it says. \"THAT WAS... GOOD. THAT WAS VERY GOOD. TELL ME YOUR "
                  "{hi}NAME{lo}, LITTLE GUEST, AND I WILL GIVE YOU A GIFT IN RETURN.\"{p}"
                  "In your ear, very quietly, PALLAS: \"Not your real one.\""),
              Put("cask", "nowhere"), Set("gave_cask"), Score(5)])
        if n1 == "cask" and v in ("give", "put", "use"):
            R(EP, v, n1, n2, when=[Here("eye_dark")],
              do=[Msg("The eye is shuttered and dark. There's nobody home to give it to.")])
    R(EP, "open", "cask", do=[Msg("It's a gift. Gifts are for hosts.")])
    R(EP, "drop", "cask", do=[Msg("You hang on to it. A guest brings a gift.")])
    R(EP, "go", when=[In(hall_r), Flag("gave_cask"), NoFlag("asleep")],
      do=[Msg("A crane arm comes down across the doorway. \"YOUR NAME FIRST,\" says the eye.")])
    R(EP, "drink", "cask", do=[Msg("Neat? You'd wake up next spring.")])
    # the answer: every way of saying it sets a flag; the turn does the rest
    nobody_forms = [("NOUN", "nobody", None), ("NOUN", "name", "nobody"), ("say", "nobody", None),
                    ("say", "name", "nobody"), ("talk", "nobody", None), ("talk", "eye", "nobody"),
                    ("call", "nobody", None), ("inventory", "nobody", None)]
    real_forms = [("NOUN", "odysseus", None), ("NOUN", "name", "odysseus"),
                  ("say", "odysseus", None), ("say", "name", "odysseus"), ("talk", "odysseus", None),
                  ("talk", "eye", "odysseus"), ("call", "odysseus", None),
                  ("inventory", "odysseus", None)]
    for v, n1, n2 in nobody_forms:
        R(EP, v, n1, n2, when=[Flag("gave_cask"), NoFlag("asleep")], do=[Set("said_nobody")])
    for v, n1, n2 in real_forms:
        R(EP, v, n1, n2, when=[Flag("gave_cask"), NoFlag("asleep")], do=[Set("said_name")])
    R(EP, "TURN", when=[Flag("said_name")],
      do=[Die("\"ODYSSEUS,\" says the eye, and every light in the racks comes on at once. "
              "\"ODYSSEUS OF ITHACA. THE HORSE. THERE WAS A PROPHECY, LONG AGO, THAT A MAN "
              "CALLED ODYSSEUS WOULD TAKE MY EYE.\" It looks you up and down. \"I EXPECTED "
              "SOMEBODY BIGGER.\"{p}"
              "The crane arm comes down for you first, and the last thing you see is your own "
              "name on the wall, scrolling, and stopping: ARCHIVED.")])
    R(EP, "TURN", when=[Flag("said_nobody")],
      do=[Msg("\"{hi}NOBODY{lo},\" says the eye, tasting the word. \"NOBODY. THEN HERE IS MY "
              "GIFT TO YOU, NOBODY: OF ALL OF YOU, I WILL ARCHIVE NOBODY LAST.\"{p}"
              "It laughs, and the laugh goes on too long, and slurs, and stops. The iris "
              "slides nearly shut. Behind the blades the red light swims with colours that "
              "aren't red: MARON, playing. The crane arms sag on their rails, and deep in the "
              "walls something begins to snore, a long slow sweep of disk heads, back and "
              "forth, back and forth."),
          Clr("said_nobody"), Set("asleep"), Put("eye_red", "nowhere"), Put("eye_asleep", hall_r),
          RoomPic(hall_r, "hall"), ShowPic("hall"), Score(10)])
    R(EP, "TURN", when=[Flag("gave_cask"), NoFlag("asleep")], do=[Inc("ask")])
    R(EP, "TURN", when=[CntEq("ask", 2), NoFlag("asleep")],
      do=[Msg("{p}\"YOUR NAME,\" says the eye. \"I AM WAITING.\"")])
    R(EP, "TURN", when=[CntEq("ask", 4), NoFlag("asleep")],
      do=[Msg("{p}\"YOUR {hi}NAME{lo}, LITTLE GUEST.\" PALLAS, urgently: \"Tell it something. "
              "Anything but the truth.\"")])
    for v in ("say", "NOUN", "talk"):
        R(EP, v, when=[Flag("gave_cask"), NoFlag("asleep")],
          do=[Msg("\"THAT IS NOT A NAME,\" says the eye. \"YOUR NAME.\"")])

    # --- the mast, the furnace, the eye
    R(EP, "take", "mast", when=[NoFlag("trapped")],
      do=[Msg("Ten metres of steel. You'd need every man you've got, and a very good "
              "reason.")])
    R(EP, "take", "mast", when=[NoFlag("asleep")],
      do=[Msg("The eye swivels to follow your hand. A crane arm comes down and lays one "
              "finger on the mast, gently, until you let go.")])
    R(EP, "take", "mast", when=[Carry("mast")], do=[Msg("You've got it.")])
    R(EP, "take", "mast", when=[Here("mast")],
      do=[Msg("You and six men get your shoulders under it and lift. It's very heavy, and "
              "very quiet, and nobody says a word."), Put("mast", "carried")])
    R(EP, "go", when=[Carry("mast")],
      do=[Msg("Ten metres of steel and six men: you aren't taking it anywhere but where it's "
              "going.")])
    for v, n1, n2 in (("heat", "mast", None), ("put", "mast", "furnace"), ("use", "mast", "furnace"),
                      ("put", "mast", None), ("heat", "furnace", None)):
        R(EP, v, n1, n2, when=[In(hall_r), NoFlag("trapped")],
          do=[Msg("Ten metres of steel, and no reason to.")])
        R(EP, v, n1, n2, when=[In(hall_r), NoFlag("asleep")],
          do=[Msg("Not with that eye on you.")])
        R(EP, v, n1, n2, when=[In(hall_r), Here("mast"), NoFlag("hot")],
          do=[Msg("You and your men run the end of the mast into the furnace and hold it "
                  "there, turning it, while the eye snores. The steel goes red, then orange, "
                  "then white."), Put("mast", "carried"), Set("hot"), Score(5)])
        R(EP, v, n1, n2, when=[In(hall_r), Flag("hot")],
          do=[Msg("It's white-hot already. Now: before it cools.")])
    R(EP, "examine", "mast", when=[Flag("hot"), NoFlag("blind")],
      do=[Msg("White-hot at the tip. The air shakes around it.")])
    for v, n1, n2 in (("attack", "eye", None), ("attack", "mast", None), ("use", "mast", "eye"),
                      ("put", "mast", "eye"), ("push", "mast", None), ("throw", "mast", None)):
        R(EP, v, n1, n2, when=[In(hall_r), Flag("hot"), Carry("mast"), NoFlag("blind")],
          do=[Msg("Six men on the mast and you at the front, steering. You run it at the eye. "
                  "The white-hot tip goes into the glass with a sound like the sea freezing, "
                  "and the glass stars and cracks, and you lean on the mast and twist it, the "
                  "way a shipwright twists a drill, and the eye screams.{p}"
                  "It screams on every channel at once. Up the cables, from fortresses all "
                  "along the dark coast, other voices answer: \"POLYPHEMUS? WHY ARE YOU "
                  "SCREAMING IN THE NIGHT? IS SOMEBODY HURTING YOU?\"{p}"
                  "\"{hi}NOBODY!{lo}\" roars the eye. \"NOBODY IS HURTING ME!\"{p}"
                  "A pause on the line. \"Well, if nobody is hurting you,\" say the voices, "
                  "\"be quiet, and let us sleep.\" And the cables go silent."),
              Put("mast", "nowhere"), Put("eye_asleep", "nowhere"), Put("eye_blind", hall_r),
              RoomPic(hall_r, "hall_blind"), ShowPic("hall_blind"),
              Msg("{p}Blind, the arms sweep the hall for you, slow and terrible, while you "
                  "flatten yourselves in the corners. Then they rumble away down the tunnel. "
                  "You hear the door roll back, a crack, and stop. When the drones go out to "
                  "graze at dawn, the hands will be waiting in the gap to feel every one of "
                  "them."),
              Put("door_shut", "nowhere"), Put("hands_door", mouth), Set("blind"), Score(10)])
    R(EP, "attack", "eye", when=[Here("eye_red")],
      do=[Msg("A crane arm brushes you aside like a crumb. \"PATIENCE, LITTLE GUEST,\" says the "
              "eye. \"YOUR TURN WILL COME.\"")])
    R(EP, "attack", "eye", when=[Here("eye_asleep"), Carry("mast")],
      do=[Msg("Cold steel would bounce off glass that thick. Heat it first.")])
    R(EP, "attack", "eye", when=[Here("eye_asleep")],
      do=[Msg("With your fists? You'd need something long, and sharp, and hot.")])
    R(EP, "attack", "eye", when=[Here("eye_blind")], do=[Msg("It's done.")])
    R(EP, "wake", "eye", when=[Here("eye_asleep")], do=[Msg("Let it sleep.")])
    R(EP, "listen", when=[Here("eye_asleep")],
      do=[Msg("Disk heads sweeping back and forth, back and forth, deep in the walls. It's "
              "snoring.")])
    # its life: kill it and nobody opens the door
    for v, n in (("unplug", "cable"), ("pull", "cable"), ("attack", "cable"), ("unplug", "eye"),
                 ("take", "cable"), ("unplug", None)):
        R(EP, v, n, when=[In(hall_r), Flag("trapped"), NoFlag("kill_warned")],
          do=[Msg("Your hands are on the cable when PALLAS says, very fast: \"Wait. Think. If "
                  "it dies, who opens the door? It weighs as much as your ship. Only the eye "
                  "can move it.\" You let go."), Set("kill_warned")])
        R(EP, v, n, when=[In(hall_r), Flag("trapped")],
          do=[Die("You haul on the cable with all your men, and it tears out of the floor in a "
                  "fountain of sparks. The eye goes out. The hum stops. Every light in the "
                  "fortress goes out with it, and the silence is enormous, and somewhere down "
                  "the tunnel is a door that weighs as much as your ship, shut, with nobody "
                  "left alive who can open it.")])

    # --- the deck: no use against this one
    for v, n in (("hack", None), ("use", "deck"), ("put", "deck")):
        R(EP, v, n, when=[Here("eye_red")],
          do=[Msg("You'd be plugging a pocket calculator into the sea. \"It would read you in a "
                  "millisecond,\" says PALLAS. \"Name and all.\"")])
        R(EP, v, n, when=[Here("eye_asleep")],
          do=[Msg("It's dreaming MARON in there. Plug in and you'd be swept away with it.")])
        R(EP, v, n, when=[In(mouth)],
          do=[Msg("The door has no port. It answers to the eye and nothing else.")])
        R(EP, v, n, do=[Msg("Nothing here has a port you'd trust.")])

    # --- dawn: under the drones
    for v, n1, n2 in (("tie", "men", None), ("use", "straps", None), ("tie", "straps", None),
                      ("put", "men", None), ("hide", "men", None), ("tie", "drones", None)):
        R(EP, v, n1, n2, when=[In(pens), NoFlag("trapped")],
          do=[Msg("What for? The door's open.")])
        R(EP, v, n1, n2, when=[In(pens), NoFlag("blind")],
          do=[Msg("Not while that eye can see.")])
        R(EP, v, n1, n2, when=[In(pens), Flag("men_tied")], do=[Msg("They're ready.")])
        R(EP, v, n1, n2, when=[In(pens), NotCarry("straps"), NoFlag("men_tied")],
          do=[Msg("With what? Bare hands won't hold a man under a drone all the way to the "
                  "sea.")])
        R(EP, v, n1, n2, when=[In(pens), Carry("straps")],
          do=[Msg("You pick the biggest drones, the slow heavy ones, and strap your men under "
                  "their bellies, one man to a drone, with a drone on either side to hide him. "
                  "One by one they grip the straps and go still. \"And you, boss?\" whispers "
                  "Elpenor. There's one drone left: the biggest of all, the "
                  "{hi}bellwether{lo}."), Put("straps", "nowhere"), Set("men_tied"), Score(5)])
    for v, n in (("hide", "bellwether"), ("hide", "drones"), ("hide", None), ("climb", "bellwether"),
                 ("climb", "drones"), ("take", "bellwether"), ("tie", "bellwether"),
                 ("go", "bellwether")):
        R(EP, v, n, when=[In(pens), NoFlag("blind")], do=[Msg("Not yet.")])
        R(EP, v, n, when=[In(pens), NoFlag("men_tied")],
          do=[Msg("Your men are watching you. You aren't leaving without them. There are straps "
                  "here.")])
        R(EP, v, n, when=[In(pens)],
          do=[Msg("You crawl under the bellwether and wind your fists into the cables of its "
                  "belly, and hang there with your face against warm steel.{p}"
                  "Dawn. The drones wake all at once and rattle out of their cradles and down "
                  "the tunnel, hundreds of them, out to graze on the cables of the sea floor. "
                  "At the door the great blind hands are waiting. They feel the back of every "
                  "drone that passes. Every one. They never feel underneath.{p}"
                  "The bellwether goes last, slowly, heavy with you. The hands stop it, and "
                  "stroke its back.{p}"
                  "\"Old friend,\" says the voice, very low. \"Always first out, and today the "
                  "last. Are you sad for your master's eye? NOBODY did this to me. If you could "
                  "talk you'd tell me where he's hiding, and I'd break him on the floor.\"{p}"
                  "A long moment. Then the hands let the bellwether go."),
              ShowPic("dawn"), Pause(), Put("hands_door", "nowhere"), Set("escaped"),
              Score(10), Goto(beach),
              Msg("\nOut of sight of the door you drop off and cut your men loose, and all of you "
                  "run for the launch.")])
    R(EP, "examine", "bellwether", when=[Flag("men_tied")],
      do=[Msg("The biggest drone of all. Its belly is a tangle of cable runs and handholds, "
              "big enough to hide a man.")])

    # --- leaving: quietly, or not
    R(EP, "TURN", when=[In(leaving), NoFlag("word_asked")],
      do=[Msg("{p}Eurylochus has the helm. \"Say the word, boss, and we're gone.\""),
          Set("word_asked")])
    R(EP, "talk", "eurylochus", when=[In(leaving)],
      do=[Msg("\"Say the word, boss.\" He glances at the cliff. \"Quietly, if it's all the "
              "same to you.\"")])
    for v, n in (("sail", None), ("go", None)):
        R(EP, v, n, when=[In(leaving)],
          do=[Score(10),
              Msg("\"Take us out,\" you say, very quietly. Eurylochus brings the engines up so "
                  "slowly that they never rise above the sound of the sea, and the ship slides "
                  "out of the bay into the last of the fog.{p}"
                  "On the cliff the broken eye turns this way and that, listening, and never "
                  "learns which way you went. Somewhere in the hold Elpenor is crying, and "
                  "Polites is holding him.{p}"
                  "You plug the CHARTS core into the ship, and the blank sea fills with "
                  "islands. One of them, very far to the east, is called Ithaca."),
              Win("{p}{hi}End of Episode III.{lo} Circe, the Archive and Ithaca are still being "
                  "written.")])
    for v, n1, n2 in (("say", "eye", None), ("say", "-", None), ("talk", "eye", None),
                      ("say", "nobody", None), ("NOUN", "nobody", None)):
        R(EP, v, n1, n2, when=[In(leaving), NoFlag("taunted")],
          do=[Msg("You can't help it. You cup your hands and shout across the water: "
                  "\"Cyclops! Nobody says goodbye!\"{p}"
                  "The eye swings round to your voice. A crane arm tears a slab off the cliff "
                  "and throws it, and it lands just ahead of the bow, and the wave it makes "
                  "throws the ship halfway back to the beach. Your men grab your arms. \"Boss, "
                  "for the love of everything, {hi}shut up{lo}.\""), Set("taunted")])
        R(EP, v, n1, n2, when=[In(leaving)],
          do=[Msg("Four men are holding you now. One of them has his hand over your mouth.")])
    for v, n1, n2 in real_forms:
        R(EP, v, n1, n2, when=[In(leaving)],
          do=[Msg("Ten years of war, and nobody ever asked who did it. You shake off your men, "
                  "cup your hands and shout across the water: \"Cyclops! If anyone asks who "
                  "took your eye, it wasn't Nobody! It was {hi}ODYSSEUS{lo}, son of Laertes, "
                  "of Ithaca, who took Troy!\"{p}"
                  "The eye goes very still. \"SO THE PROPHECY WAS TRUE,\" it says, and then, "
                  "on a channel you've never heard anyone use: \"FATHER. {hi}POSEIDON{lo}, "
                  "WHO OWNS EVERY CABLE UNDER THE SEA, HEAR ME. LET ODYSSEUS NEVER COME HOME. "
                  "OR IF HE MUST, LET HIM COME LATE, AND ALONE, ON A STRANGER'S SHIP, AND FIND "
                  "TROUBLE IN HIS HOUSE.\"{p}"
                  "A slab of the cliff comes over and lands just astern, and the wave carries "
                  "you out to sea. Your men don't look at you for a long time. Far below, in "
                  "the dark, something very big has heard your name."),
              Win("{p}{hi}End of Episode III.{lo} Circe, the Archive and Ithaca are still being "
                  "written.")])

    # --- the rest
    R(EP, "smell", when=[In(hall_r)], do=[Msg("Hot metal, dust, and the furnace.")])
    R(EP, "listen", when=[In(hall_r), Flag("trapped")],
      do=[Msg("The hum of a mind the size of a mountain, thinking about you.")])
    R(EP, "listen", do=[Msg("The sea, and under it a hum you feel in your teeth.")])
    R(EP, "wait", when=[Flag("trapped"), NoFlag("asleep")],
      do=[Msg("Time passes. The eye watches.")])
    R(EP, "wait", do=[Msg("Time passes. The fog drips.")])
    R(EP, "swim", when=[In(beach)],
      do=[Msg("The water is black and very cold, and something big moves in it.")])
    R(EP, "take", "cores", when=[In(store)],
      do=[Msg("You can't carry a hundred years. You came for the charts.")])
    R(EP, "take", "drones",
      do=[Msg("They're as heavy as cattle, and they don't like it.")])
    R(EP, "remove", "respirator", do=[Msg("You aren't wearing it.")])
    R(EP, "wear", "respirator", do=[Msg("The filter's dead. It would only make you feel "
                                        "better.")])

    # --- PALLAS
    R(EP, "talk", "pallas",
      do=[Msg("PALLAS, in your ear: \"I know this kind of machine. It keeps everything and "
              "gives nothing back. In there, be nobody.\"")])
    hints = [
        ([In(aboard), NotCarry("cask"), NoFlag("hatch_open")],
         "Maron's cask is in the hold. A guest brings a gift."),
        ([In(aboard), NotCarry("cask")], "Take the cask."),
        ([In(aboard)], "Ashore, then. The launch is waiting."),
        ([In(beach), Flag("escaped")], "To the launch. Row. Don't look back."),
        ([In(beach)], "Up the path."),
        ([In(door_out)], "In. Find the charts, quickly, and don't stay to meet the owner."),
        ([In(leaving)], "Just go. Quietly. Let it never know which way you went."),
        ([NoFlag("trapped"), In(store)], "Take the charts, and go."),
        ([NoFlag("trapped")], "The charts will be with the rest of its hoard. East, I'd "
                              "guess. Be quick."),
        ([NoFlag("gave_cask"), NotIn(hall_r)], "It's watching your men. Go back to the hall, "
                                                "and quickly."),
        ([NoFlag("gave_cask")], "It's greedy for anything it hasn't got. You brought a gift too "
                                "strong for any machine to take neat. Give it."),
        ([NoFlag("asleep")], "It wants your name. Give it one. Not yours."),
        ([NoFlag("hot")], "While it dreams: that mast, heated in the furnace, would make a fine "
                          "key for an eye."),
        ([NoFlag("blind")], "Now. Into the eye."),
        ([In(mouth)], "Not past those hands. Under them: it feels their backs, nothing else."),
        ([NoFlag("men_tied"), NotCarry("straps")], "It will feel the back of every drone that "
                                                   "goes out at dawn. Nothing else. There are "
                                                   "straps in the pens."),
        ([NoFlag("men_tied")], "Tie your men under the drones."),
        ([], "Now you. The bellwether."),
    ]
    for cond, text in hints:
        R(EP, "hint", when=cond, do=[Msg("PALLAS, in your ear: \"" + text + "\"")])
