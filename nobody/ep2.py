"""NOBODY - Episode II: The Lotus Den.

Nine days of storm, then Lotos, a free port where nobody is in a hurry.
Three of your men went into the Den and stayed there. Get them out, one by
one, each a different way, without sitting down yourself:

- Elpenor drinks the lotus at the bar: something bitter brings him back.
- Polites dreams in a chair you must not unplug: the chair's wake cycle
  needs a staff card, and the hostess never leaves her desk unless a guest
  calls her.
- Perimedes floats in a deep tank: shut its feed in the engine room behind
  the staff door.

The Den's mist is the lotus too: breathe it long enough and you sit down
and stay. Your respirator from Troy still works. Every port in the building
dreams, so the deck that won Troy is a trap here.
"""
import math
import random

from art import ellipse, smoke, rain, dots, persp, neon_text, text_width
from nb import (Pic, BLACK, DGREY, PURPLE, PINK, WHITE, BLUE, LBLUE, LGREEN, ORANGE,
                YELLOW, RED, LGREY, CYAN,
                In, Here, Carry, NotCarry, At, Flag, NoFlag, CntEq, CntGt,
                Msg, Goto, Put, Set, Clr, Cnt, Inc, Dec, Score, Die, Episode)

EP = 2
SX = 0.62                       # fat pixels: x scale for anything round


# ------------------------------------------------------------- drawing

def petal_pts(tx, ty, w, n=5):
    """A petal from (0,0) to (tx,ty), w wide, in square pixels."""
    ln = math.hypot(tx, ty)
    nx, ny = -ty / ln, tx / ln
    left, right = [], []
    for i in range(n + 1):
        t = i / n
        b = w * math.sin(math.pi * t) ** 0.8 * (1 - 0.25 * t)
        left.append((tx * t + nx * b, ty * t + ny * b))
        right.append((tx * t - nx * b, ty * t - ny * b))
    return left + right[-2::-1]


LOTUS = [((-70, -28), 14), ((70, -28), 14), ((-38, -62), 18), ((38, -62), 18), ((0, -80), 20)]


def lotus(p, cx, by, s, core=3, halo=2, glow=True):
    """The Den's sign: five neon petals on a bowl."""
    for (tx, ty), w in LOTUS:
        pts = [(cx + x * SX, by + y) for x, y in petal_pts(tx * s, ty * s, w * s)]
        if glow:
            p.glow(pts, core=core, halo=halo, closed=True)
        else:
            p.poly(pts, pen=core, closed=True)
    bowl = [(cx + x * SX, by + y) for x, y in
            ellipse(0, -4 * s, 46 * s, 10 * s, 10, 0.15, math.pi - 0.15)]
    p.poly(bowl, pen=halo)


def head(p, x, y, r, pen):
    p.poly(ellipse(x, y, r * SX * 1.3, r, 10), pen=pen)


def rig(p, x, y, w, h, pen=1, light=3):
    """An oil platform on the horizon: deck, legs, derrick, a light."""
    p.seg(x, y - h, x + w, y - h, pen=pen)
    for lx in (x + 1, x + w - 1):
        p.seg(lx, y - h, lx, y, pen=pen)
    p.seg(x + 1, y - h // 2, x + w - 1, y - h // 2, pen=pen)
    m = x + w * 0.6
    p.poly([(m - 3, y - h), (m, y - h - h), (m + 3, y - h)], pen=pen)
    p.plot(m, y - h - h, pen=light)


def water(p, y0, y1, pen, seed, n=4, x0=0, x1=159):
    rnd = random.Random(seed)
    for y in range(y0, y1, 4):
        for _ in range(n):
            x = rnd.randint(x0, x1 - 6)
            p.seg(x, y, x + rnd.randint(2, 8), y, pen=pen)


# ------------------------------------------------------------- pictures

def pic_card():
    """The title card: Lotos on the horizon after the storm."""
    p = Pic("lotos").pal(BLACK, PURPLE, PINK, WHITE)
    dots(p, 30, 0, 0, 159, 100, pen=1, seed=3)
    dots(p, 8, 0, 0, 159, 90, pen=3, seed=8)
    x0 = (160 - text_width("II", 4, 2)) // 2
    neon_text(p, "II", x0, 6, 4, 4, 2, core=3, halo=1)
    # the ring of platforms
    for x, w, h in ((4, 16, 8), (26, 12, 6), (44, 14, 7), (104, 14, 7), (122, 12, 6), (140, 16, 8)):
        rig(p, x, 140, w, h)
    p.rect(58, 134, 102, 140, pen=1)
    p.seg(0, 140, 159, 140, pen=1)
    lotus(p, 80, 132, 1.12)
    # its reflection on the flat sea
    rnd = random.Random(5)
    for y in range(144, 200, 3):
        spread = 26 + (y - 144) * 0.5
        for _ in range(3):
            x = rnd.uniform(80 - spread, 80 + spread - 6)
            p.seg(x, y, x + rnd.randint(2, 7), y, pen=2)
    water(p, 144, 200, 1, 6, n=3)
    # your ship, small and dark, coming in
    p.poly([(10, 178), (58, 175), (52, 184), (16, 185)], pen=3, closed=True)
    p.poly([(26, 175), (28, 170), (40, 170), (42, 175)], pen=1)
    return p


def pic_aboard():
    p = Pic("aboard").pal(BLACK, BLUE, PINK, LGREEN)
    hz = 84
    # the port on the horizon, the lotus over it
    for x, w, h in ((2, 14, 6), (22, 10, 5), (40, 12, 6), (136, 10, 5), (148, 10, 6)):
        rig(p, x, hz, w, h, pen=1, light=2)
    p.seg(0, hz, 159, hz, pen=1)
    p.rect(94, hz - 6, 130, hz, pen=1)
    lotus(p, 112, hz - 6, 0.5, core=2, halo=1, glow=False)
    rnd = random.Random(2)
    for y in range(hz + 3, hz + 24, 3):
        x = rnd.randint(98, 122)
        p.seg(x, y, x + rnd.randint(2, 6), y, pen=2)
    water(p, hz + 4, 132, 1, 3, n=3)
    # the deck: a wedge from your feet to the bow; planks run to the horizon
    bow = (80, 106)
    def half(y):
        return 999 if y >= 146 else 80 * (y - bow[1]) / (146 - bow[1])
    for x0 in range(-40, 201, 20):
        y = 199
        while y > bow[1]:
            x = 80 + (x0 - 80) * (y - hz) / (199 - hz)
            if abs(x - 80) > half(y):
                break
            y -= 1
        x = 80 + (x0 - 80) * (y - hz) / (199 - hz)
        if y < 196:
            p.seg(x0, 199, x, y, pen=1)
    for side in (0, 159):
        p.glow([(side, 146), bow], core=3, halo=1)
        for t in (0.0, 0.3, 0.55, 0.75):
            a = persp(bow, (side, 146), t)
            p.seg(a[0], a[1], a[0], a[1] + 14 * (1 - t), pen=1)
        p.seg(side, 160, *persp(bow, (side, 160), 0.6), pen=1)
    # the hatch, and Eurylochus sitting on it, looking at the shore
    p.rect(50, 150, 110, 166, pen=0)
    p.poly([(50, 150), (110, 150), (104, 134), (56, 134)], pen=3, closed=True)
    p.poly([(50, 150), (50, 166), (110, 166), (110, 150)], pen=1)
    p.seg(80, 150, 80, 166, pen=1)
    head(p, 96, 106, 6, 3)
    p.poly([(96, 112), (97, 124), (95, 136)], pen=3)
    p.poly([(91, 116), (88, 122), (100, 123), (102, 117)], pen=3)
    p.poly([(95, 136), (84, 138), (84, 150)], pen=3)
    p.poly([(97, 136), (88, 141), (89, 150)], pen=3)
    rain(p, 34, 0, 0, 159, 199, pen=1, seed=4, length=3)
    return p


def pic_quay():
    p = Pic("quay").pal(BLACK, DGREY, PURPLE, PINK)
    lotus(p, 80, 94, 0.86)
    # the Den: a blank box with one round door breathing mist
    p.poly([(40, 140), (40, 98), (120, 98), (120, 140)], pen=1)
    door = [(70, 140)] + ellipse(80, 126, 10, 12, 10, math.pi, 2 * math.pi) + [(90, 140)]
    p.glow(door, core=3, halo=2)
    p.rect(71, 127, 89, 140, pen=2, dither=True)
    # the quay running up to it
    p.seg(8, 199, 66, 140, pen=1).seg(152, 199, 94, 140, pen=1)
    for y in (148, 158, 170, 185):
        t = (y - 140) / 59
        p.seg(66 - 58 * t, y, 94 + 58 * t, y, pen=1)
    for x0, x1, y0, y1 in ((66, 94, 140, 146), (60, 100, 146, 152), (54, 82, 152, 158),
                           (88, 110, 155, 160), (46, 70, 162, 168)):
        p.rect(x0, y0, x1, y1, pen=2, dither=True)
    rnd = random.Random(7)
    for _ in range(14):
        y = rnd.randint(170, 196)
        t = (y - 140) / 59
        x = rnd.uniform(66 - 50 * t, 94 + 50 * t - 6)
        p.seg(x, y, x + rnd.randint(2, 5), y, pen=3)
    # boats moored on either side, nobody aboard
    p.poly([(0, 152), (34, 148), (28, 158), (2, 160)], pen=1)
    p.seg(16, 150, 16, 120, pen=1).seg(16, 122, 30, 146, pen=1)
    p.poly([(159, 146), (126, 150), (130, 162), (159, 162)], pen=1)
    p.poly([(140, 149), (142, 140), (152, 140), (152, 148)], pen=1)
    p.seg(142, 143, 128, 141, pen=2)
    water(p, 150, 200, 1, 9, n=2, x0=0, x1=40)
    water(p, 156, 200, 1, 10, n=2, x0=120, x1=159)
    rain(p, 36, 0, 0, 159, 199, pen=1, seed=12, length=3)
    return p


def pic_market():
    p = Pic("market").pal(BLACK, DGREY, ORANGE, YELLOW)
    # strings of bulbs
    for (x0, y0), (x1, y1), sag in (((0, 20), (159, 30), 16), ((0, 44), (159, 38), 12)):
        pts = []
        for i in range(21):
            t = i / 20
            pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)))
        p.poly(pts, pen=1)
        for x, y in pts[1:-1:2]:
            p.plot(x, y + 2, pen=3)
    # shuttered stalls behind
    for x0, x1 in ((0, 34), (126, 159)):
        p.poly([(x0, 120), (x0, 72), (x1, 72), (x1, 120)], pen=1)
        for y in range(76, 120, 5):
            p.seg(x0 + 2, y, x1 - 2, y, pen=1)
    # the noodle stall: striped awning, counter, pots, steam
    p.poly([(30, 84), (40, 66), (120, 66), (130, 84)], pen=2, closed=True)
    for x in range(44, 120, 10):
        p.seg(x, 66, x - (80 - x) * 0.12 - 4, 84, pen=2)
    p.seg(36, 84, 36, 128, pen=1).seg(124, 84, 124, 128, pen=1)
    p.poly([(28, 128), (132, 128), (132, 156), (28, 156)], pen=2, closed=True)
    p.seg(28, 134, 132, 134, pen=2)
    for x in (50, 70):
        p.poly(ellipse(x, 122, 8 * SX * 1.4, 3, 10), pen=3)
        p.seg(x - 11 * SX, 122, x - 11 * SX, 128, pen=3).seg(x + 11 * SX, 122, x + 11 * SX, 128, pen=3)
        for k in (-4, 0, 4):
            p.poly([(x + k + 2 * math.sin(y / 5 + k), y) for y in range(116, 84, -4)], pen=1)
    # the cook
    head(p, 100, 100, 5, 3)
    p.poly([(88, 128), (90, 114), (100, 108), (110, 114), (112, 128)], pen=2)
    p.poly([(91, 117), (84, 124), (72, 116)], pen=2)
    p.plot(88, 121, pen=3)
    # the junk stall, and something beige on it
    p.seg(126, 150, 159, 150, pen=1).seg(130, 150, 130, 168, pen=1)
    p.poly([(136, 144), (154, 144), (157, 150), (133, 150)], pen=3, closed=True)
    for x in range(138, 154, 3):
        p.plot(x, 147, pen=1)
    # wet street
    rnd = random.Random(3)
    for _ in range(20):
        x, y = rnd.randint(0, 150), rnd.randint(162, 198)
        p.seg(x, y, x + rnd.randint(2, 7), y, pen=rnd.choice((1, 1, 3)))
    return p


def pic_foyer():
    p = Pic("foyer").pal(BLACK, PURPLE, PINK, WHITE)
    # back wall, arches north and east
    p.seg(0, 140, 159, 140, pen=1)
    p.seg(60, 76, 60, 140, pen=1).seg(100, 76, 100, 140, pen=1)
    p.glow(ellipse(80, 76, 20, 22, 14, math.pi, 2 * math.pi), core=2, halo=1)
    east = [(122, 140)] + ellipse(136, 98, 14, 16, 10, math.pi, 2 * math.pi) + [(150, 140)]
    p.glow(east, core=2, halo=1)
    for y in (104, 112, 120):
        p.seg(126, y, 146, y, pen=1)
    # the glass stair spiralling up on the left
    p.seg(22, 24, 22, 172, pen=1)
    pts = []
    for i in range(30):
        a = i * 0.55
        y = 170 - i * 5
        x = 22 + 18 * SX * 1.4 * math.cos(a)
        pts.append((x, y))
        p.seg(22, y, x, y, pen=3 if math.sin(a) > 0 else 1)
    p.poly(pts, pen=3)
    # the hostess
    head(p, 80, 92, 6, 3)
    p.poly(ellipse(80, 90, 9 * SX * 1.3, 9, 12, math.pi, 2 * math.pi), pen=2)
    p.poly([(77, 98), (76, 104), (66, 110), (64, 140)], pen=3)
    p.poly([(83, 98), (84, 104), (94, 110), (96, 140)], pen=3)
    p.poly([(70, 112), (74, 140)], pen=2).poly([(90, 112), (86, 140)], pen=2)
    p.plot(84, 106, pen=2)
    # the curved white desk
    p.poly(ellipse(80, 140, 46, 7, 20), pen=3)
    p.seg(34, 140, 37, 168, pen=3).seg(126, 140, 123, 168, pen=3)
    p.poly(ellipse(80, 168, 43, 9, 12, 0, math.pi), pen=3)
    p.seg(70, 158, 90, 158, pen=1)
    p.plot(80, 156, pen=2)
    # the mist along the floor
    smoke(p, 0, 176, 159, 199, pen=1, seed=6, holes=0.15)
    smoke(p, 0, 150, 30, 176, pen=1, seed=9, holes=0.4)
    rnd = random.Random(1)
    for _ in range(8):
        x = rnd.randint(4, 150)
        p.seg(x, 196, x + 5, 196, pen=2)
    dots(p, 12, 104, 40, 158, 90, pen=2, seed=4)
    return p


def recliner(p, x, y, f, screen=True):
    """A dream recliner in profile, feet to the right, with its sleeper."""
    def P(u, v):
        return (x + u * f * SX * 1.3, y + v * f)
    p.poly([P(0, -36), P(8, -12), P(26, -14), P(40, -8)], pen=1)
    p.poly([P(17, -13), P(17, 0)], pen=1).poly([P(9, 0), P(25, 0)], pen=1)
    p.poly([P(6, -30), P(12, -17), P(27, -19), P(40, -13)], pen=2)
    hx, hy = P(3, -37)
    p.poly(ellipse(hx, hy, 4 * f * SX * 1.3, 4 * f, 8), pen=2)
    p.seg(hx, hy - 4 * f, hx, 0, pen=1)
    if screen:
        a, b = P(-6, -64), P(12, -52)
        p.poly([a, (b[0], a[1]), b, (a[0], b[1])], pen=3, closed=True)


def pic_lounge():
    p = Pic("lounge").pal(BLACK, PURPLE, PINK, CYAN)
    # rows of sleepers going back into the pink
    for y, f, xs in ((96, 0.45, range(4, 160, 26)), (128, 0.7, range(-6, 160, 38))):
        for x in xs:
            recliner(p, x, y, f)
        p.seg(0, y + 1, 159, y + 1, pen=1)
    # Polites, in the nearest chair, his dream on the screen
    recliner(p, 34, 196, 1.75, screen=False)
    p.rect(14, 78, 60, 106, pen=0)
    p.glow([(14, 78), (60, 78), (60, 106), (14, 106)], core=3, halo=1, closed=True)
    p.poly([(40, 82), (54, 82), (54, 96), (40, 96)], pen=2, closed=True)
    p.seg(47, 82, 47, 96, pen=2).seg(40, 89, 54, 89, pen=2)
    p.poly([(20, 106), (20, 92), (25, 87), (30, 92), (30, 106)], pen=3)
    p.seg(16, 100, 36, 100, pen=1)
    p.rect(74, 176, 76, 178, pen=2)
    smoke(p, 80, 186, 159, 199, pen=1, seed=3, holes=0.35)
    return p


def pic_bar():
    p = Pic("bar").pal(BLACK, PURPLE, PINK, LGREY)
    # bottles on the back wall
    rnd = random.Random(9)
    for y in (58, 84):
        x = 4
        while x < 156:
            h = rnd.randint(7, 14)
            p.seg(x, y, x, y - h, pen=rnd.choice((1, 1, 2)))
            p.plot(x, y - h - 2, pen=1)
            x += rnd.randint(4, 8)
        p.seg(0, y + 1, 159, y + 1, pen=1)
    # the ceiling rail and the chrome arm, pouring
    p.glow([(0, 14), (159, 14)], core=3, halo=1)
    p.rect(54, 12, 62, 18, pen=3)
    p.poly([(58, 18), (50, 46), (66, 70), (70, 96)], pen=3)
    p.plot(50, 46, pen=3).plot(66, 70, pen=3)
    p.poly([(68, 96), (72, 96), (74, 100), (68, 104)], pen=3)
    p.seg(73, 104, 73, 124, pen=2)
    # the bar: pink glass lit from inside
    p.glow([(0, 132), (159, 132)], core=2, halo=1)
    p.seg(0, 168, 159, 168, pen=2)
    for x in range(8, 160, 16):
        p.seg(x, 136, x, 166, pen=1)
    for x in (34, 72, 104):
        p.poly([(x - 3, 116), (x + 3, 116), (x + 2, 130), (x - 2, 130), (x - 3, 116)], pen=2)
        p.seg(x - 2, 121, x + 2, 121, pen=2)
    # stools
    for x in (20, 56, 92):
        p.poly(ellipse(x, 176, 7, 2, 10), pen=1)
        p.seg(x, 178, x, 196, pen=1).seg(x - 5, 196, x + 5, 196, pen=1)
    # Elpenor at the end of the bar, laughing, glass up
    head(p, 132, 96, 7, 3)
    p.seg(129, 93, 130, 93, pen=3).seg(134, 93, 135, 93, pen=3)
    p.poly([(129, 100), (132, 102), (135, 100)], pen=3)
    p.poly([(130, 103), (126, 130), (128, 150)], pen=3)
    p.poly([(136, 103), (142, 128), (140, 150)], pen=3)
    p.poly([(128, 108), (116, 112), (112, 96)], pen=3)
    p.poly([(108, 82), (116, 82), (115, 94), (109, 94), (108, 82)], pen=2)
    p.plot(112, 86, pen=2)
    p.poly([(128, 150), (122, 172), (126, 196)], pen=3)
    p.poly([(140, 150), (144, 172), (142, 196)], pen=3)
    p.poly(ellipse(134, 152, 9, 2, 10), pen=1)
    return p


def tank(p, cx, rx, top, bot, seed, who):
    """A deep-dive tank: glass, pink gel, a sleeper curled inside."""
    p.rect(cx - rx + 2, top + 4, cx + rx - 2, bot - 2, pen=2, dither=True)
    p.poly(ellipse(cx, top, rx, 4, 14), pen=3)
    p.seg(cx - rx, top, cx - rx, bot, pen=3).seg(cx + rx, top, cx + rx, bot, pen=3)
    p.poly(ellipse(cx, bot, rx, 4, 10, 0, math.pi), pen=3)
    p.rect(cx - rx - 2, bot + 2, cx + rx + 2, bot + 14, pen=1)
    p.rect(cx - 5, bot + 6, cx + 5, bot + 9, pen=3)
    if who:
        y = (top + bot) // 2
        p.glow(ellipse(cx - 2, y - 8, 5 * SX * 1.3, 5, 10), core=3, halo=0)
        p.glow(ellipse(cx + 2, y + 4, 7, 12, 12, -1.9, 1.9), core=3, halo=0)
        p.glow([(cx + 3, y + 14), (cx - 4, y + 16), (cx - 6, y + 8)], core=3, halo=0)
        p.glow([(cx - 2, y - 13), (cx - 2, top + 2)], core=3, halo=0)
    dots(p, 6, cx - rx + 3, top + 6, cx + rx - 3, bot - 4, pen=3, seed=seed)


def pic_suites():
    p = Pic("suites").pal(BLACK, BLUE, PINK, LBLUE)
    p.seg(0, 186, 159, 186, pen=1)
    for i, cx in enumerate((22, 62, 102)):
        tank(p, cx, 16, 36, 166, i + 3, True)
    # the staff door
    p.poly([(128, 186), (128, 76), (156, 76), (156, 186)], pen=1)
    p.poly([(131, 186), (131, 79), (153, 79), (153, 186)], pen=1)
    p.rect(124, 118, 126, 124, pen=2)
    # pipes from the tank bases into the wall
    p.seg(0, 192, 159, 192, pen=1).seg(0, 196, 159, 196, pen=1)
    for cx in (22, 62, 102):
        p.seg(cx + 8, 180, cx + 8, 192, pen=1)
    return p


def pic_engine():
    p = Pic("engine_room").pal(BLACK, DGREY, PINK, RED)
    # the vats
    for cx, rx in ((24, 22), (66, 18)):
        p.rect(cx - rx + 2, 44, cx + rx - 2, 60, pen=2, dither=True)
        p.poly(ellipse(cx, 40, rx, 5, 16), pen=2)
        p.seg(cx - rx, 40, cx - rx, 160, pen=1).seg(cx + rx, 40, cx + rx, 160, pen=1)
        p.poly(ellipse(cx, 160, rx, 5, 10, 0, math.pi), pen=1)
        for y in (80, 120):
            p.poly(ellipse(cx, y, rx, 4, 10, 0, math.pi), pen=1)
        p.seg(cx, 35, cx, 20, pen=1).seg(cx, 20, 159, 20, pen=1)
    p.seg(0, 24, 159, 24, pen=1)
    # the manifold and its three valves
    p.seg(96, 30, 96, 94, pen=1).seg(100, 30, 100, 94, pen=1)
    p.seg(92, 94, 159, 94, pen=1).seg(92, 98, 159, 98, pen=1)
    for vx in (110, 128, 146):
        p.seg(vx, 98, vx, 106, pen=1)
        r = 7
        p.poly(ellipse(vx, 114, r * SX * 1.3, r, 14), pen=3)
        for a in (0, math.pi / 2):
            p.seg(vx + math.cos(a) * r * SX * 1.3, 114 + math.sin(a) * r,
                  vx - math.cos(a) * r * SX * 1.3, 114 - math.sin(a) * r, pen=3)
        p.rect(vx - 5, 126, vx + 5, 129, pen=1)
    # the master lever
    p.rect(110, 178, 134, 184, pen=1)
    p.glow([(122, 178), (134, 146)], core=3, halo=1)
    p.poly(ellipse(134, 144, 3, 4, 8), pen=3)
    # floor grating and the pink heat
    for x in range(0, 160, 8):
        p.seg(x, 186, x + 4, 199, pen=1)
    p.seg(0, 186, 159, 186, pen=1)
    smoke(p, 0, 162, 90, 184, pen=2, seed=8, holes=0.5)
    return p


# ---------------------------------------------------------------- world

INTRO = ("Nine days the storm drove you south, off the edge of every chart you trusted. "
         "On the tenth night the sea went flat as glass, and a light came up over the "
         "horizon: a pink lotus a hundred metres tall, burning above a ring of old oil "
         "platforms.{p}"
         "{hi}LOTOS FREE PORT{lo}, said the beacon on every channel. {hi}NO TARIFFS. NO "
         "QUESTIONS. NO HURRY.{lo}{p}"
         "You sent three men ashore for charts and coolant: Polites, Elpenor and "
         "Perimedes. That was yesterday.")

LOST = ("{p}The Den has a new guest. Nobody comes for him.")


def define(W):
    for f in (pic_card, pic_aboard, pic_quay, pic_market, pic_foyer, pic_lounge, pic_bar,
              pic_suites, pic_engine):
        W.pic(f())
    W.card("lotos", INTRO)

    # what this chapter shares with Troy
    W.noun("deck", "cyberdeck", "slab")
    W.noun("respirator", "mask", "filter")
    W.noun("terminal", "screen", "console")
    W.noun("doors", "door")
    W.noun("cable", "cord", "wire", "wires", "cables")
    W.noun("ship", "boat", "hull")
    W.noun("eurylochus", "crew", "man")
    W.noun("lotus", "flower", "beacon", "sign")
    W.noun("den", "building", "doorway", "club")
    W.noun("boats", "yachts", "cutter")
    W.noun("quay", "pier", "port", "platforms", "jetty")
    W.noun("market", "stalls")
    W.noun("hatch", "hold")
    W.noun("coffee", "cup")
    W.noun("cook", "chef", "sailor", "tattoo")
    W.noun("noodles", "noodle", "soup", "food", "pots", "pot")
    W.noun("junk", "stall")
    W.noun("computer", "keyboard", "beige")
    W.noun("hostess", "woman", "android", "host", "her")
    W.noun("desk")
    W.noun("drawer")
    W.noun("card", "keycard", "pass")
    W.noun("chair", "chairs", "recliner", "recliners", "seat")
    W.noun("button", "buzzer", "assistance")
    W.noun("plate", "warning", "notice")
    W.noun("slot", "reader", "scanner")
    W.noun("polites")
    W.noun("elpenor")
    W.noun("perimedes")
    W.noun("arm", "bartender", "barman", "robot", "waiter")
    W.noun("wine", "glass", "glasses", "cocktail", "honey")
    W.noun("tank", "tanks", "gel")
    W.noun("iris")
    W.noun("poppy")
    W.noun("orchid")
    W.noun("vats", "vat", "engine", "machine", "machinery")
    W.noun("valve", "valves", "manifold", "wheel", "wheels")
    W.noun("lever", "master")
    W.noun("mist", "haze", "vapour", "vapor", "vents", "vent", "perfume")
    W.noun("music")

    aboard = W.room(
        "aboard", "Aboard the Ship",
        "The ship rides at the end of a long concrete quay, its engines ticking as they "
        "cool. Rain beads on the deck. Over the port a neon {hi}lotus{lo} a hundred "
        "metres tall opens and closes, opens and closes, as slow as breathing. "
        "{hi}Eurylochus{lo} sits on the {hi}hatch{lo} of the hold with his arms folded, "
        "watching the shore. The quay is to the west.",
        "aboard", {"w": "quay", "out": "quay"})
    quay = W.room(
        "quay", "Quay of Lotos",
        "A long concrete quay on stilts, slick with rain and pink light. Boats of every "
        "flag are moored along it, and nobody is aboard any of them. To the north, under "
        "the great lotus, a round doorway breathes out warm pink mist: the {hi}Den{lo}. "
        "Steam and the smell of noodles drift from a night market to the west. Your "
        "ship is to the east.",
        "quay", {"e": "aboard", "n": "foyer", "in": "foyer", "w": "market"})
    market = W.room(
        "market", "Night Market",
        "Stalls under plastic sheeting, lit by strings of bulbs. Most are shut. A "
        "{hi}noodle{lo} stall is still steaming, and the {hi}cook{lo} behind it, an old man "
        "with a ship tattooed on his forearm, watches you the way sailors watch the "
        "weather. Next to it a {hi}junk{lo} stall sells broken things to nobody. The quay "
        "is to the east.",
        "market", {"e": "quay"})
    foyer = W.room(
        "foyer", "The Lotus Den",
        "Warm pink {hi}mist{lo} drifts up from vents in the floor, smelling of flowers and "
        "summer, and the music is as slow as honey. A white {hi}desk{lo} curves across the "
        "room. Arches lead north to the dream lounge and east to a bar; a glass stair "
        "spirals up to the private suites. The way out is south.",
        "foyer", {"s": "quay", "out": "quay", "n": "lounge", "e": "bar", "u": "suites"})
    lounge = W.room(
        "lounge", "The Dream Lounge",
        "White recliners in long rows, each one shaped like an open hand, and in every "
        "one a sleeper, smiling. Pink cables run from the headrests up into the dark. Over "
        "each chair a little screen shows what its sleeper is dreaming. Each chair has a "
        "brass call {hi}button{lo} on its arm. The foyer is south.",
        "lounge", {"s": "foyer", "out": "foyer"})
    bar = W.room(
        "bar", "The Pink Bar",
        "A long bar of pink glass, lit from inside. A chrome {hi}arm{lo} on a ceiling rail "
        "pours drinks with a dancer's flourish: tall glasses of something pink that smells "
        "of honey and rain. Nobody is paying, because nothing here costs anything. The "
        "foyer is west.",
        "bar", {"w": "foyer", "out": "foyer"})
    suites = W.room(
        "suites", "The Deep Suites",
        "Up here the music is so low you feel it more than hear it. Three glass "
        "{hi}tanks{lo} stand in a row, full of pink gel lit from below, each with a brass "
        "nameplate: IRIS, POPPY, ORCHID. Somebody floats in every one. A steel "
        "{hi}door{lo} to the north is marked STAFF. The stair spirals down.",
        "suites", {"d": "foyer", "n": "engine_room"})
    engine = W.room(
        "engine_room", "The Lotus Engine",
        "A hot, humming room where the lotus is brewed in steel {hi}vats{lo}, sweet enough "
        "to make your teeth ache. Pipes run from the vats through the walls to every chair "
        "and every tank in the building. Three of them pass through a brass manifold of "
        "{hi}valves{lo} labelled IRIS, POPPY and ORCHID. A red {hi}lever{lo} marked MASTER "
        "stands in the floor. The door is south.",
        "engine_room", {"s": "suites", "out": "suites"})
    den = [foyer, lounge, bar, suites, engine]
    outside = [aboard, quay, market]

    # people (listed, not portable)
    W.obj("hostess", "hostess", "the {hi}hostess{lo} at her desk",
          "An android in pink silk, built to welcome. Her smile is perfect and patient and "
          "never tired. A staff {hi}card{lo} is clipped at her collar.", loc=foyer)
    W.obj("hostess_l", "hostess", "the {hi}hostess{lo} bending over a sleeper",
          "She's checking a sleeper's cable, stroking his hair, murmuring to him. Her back "
          "is to the foyer.")
    W.obj("polites", "polites", "{hi}Polites{lo} asleep in the nearest chair",
          "Polites, first to laugh and last to complain, the best friend you have. He's "
          "smiling in his sleep. On the little {hi}screen{lo} above his chair you can watch "
          "his dream.", loc=lounge)
    W.obj("elpenor", "elpenor", "{hi}Elpenor{lo} laughing at the end of the bar",
          "Elpenor: the youngest of your crew, not the bravest and not the cleverest, the "
          "one everybody looks after. He's laughing at nothing, a full pink glass in his "
          "hand and two empty ones in front of him.", loc=bar)
    W.obj("perimedes", "perimedes", "{hi}Perimedes{lo} floating in the POPPY tank",
          "Perimedes, who never says much, curled like a child in the pink gel. A tube in "
          "his mouth breathes for him. His eyes move under the lids.", loc=suites)
    W.obj("perimedes_d", "perimedes", "{hi}Perimedes{lo} curled in the drained tank",
          "He lies at the bottom of the empty POPPY tank in a slick of pink, coughing, "
          "blinking at the light.")
    # things you can carry: two of them came from Troy
    W.obj("deck", "deck", "your {hi}deck{lo}",
          "Your deck: a black slab of ceramic and stolen chips. HORSE.EXE is still on it, "
          "the program that opened Troy.", loc="carried", portable=True)
    W.obj("respirator", "respirator", "a {hi}respirator{lo}",
          "A rubber mask with a fat filter, Trojan guard issue. It still smells of Troy's "
          "smoke.", loc="carried", portable=True)
    W.obj("coffee", "coffee", "a cup of black {hi}coffee{lo}",
          "Black, bitter and very hot, in a paper cup. It smells like a ship's galley at "
          "four in the morning.", portable=True)
    W.obj("card", "card", "a staff {hi}card{lo}",
          "A pink plastic card with a lotus on it: STAFF.", portable=True)
    # scenery
    sc = dict(scenery=True)
    W.obj("eurylochus2", "eurylochus", "Eurylochus",
          "He hasn't slept. He sits on the hatch as if it might float away without him.",
          loc=aboard, **sc)
    W.obj("hatch", "hatch", "the hatch", "A steel hatch over the hold. It bolts from "
          "the outside.", loc=aboard, **sc)
    W.obj("ship2", "ship", "the ship", "Your ship, salt-crusted and battered, still "
          "yours.", loc=aboard, **sc)
    W.obj("ship3", "ship", "the ship", "Your ship, at the end of the quay. Eurylochus is "
          "a dark shape on the deck.", loc=quay, **sc)
    lotus_txt = ("A hundred metres of pink neon, opening and closing over the port as slow "
                 "as breathing. You realise you've been watching it for a long time.")
    W.obj("lotus", "lotus", "the lotus", lotus_txt, loc=aboard, **sc)
    W.obj("lotus2", "lotus", "the lotus", lotus_txt, loc=quay, **sc)
    W.obj("den", "den", "the Den", "A blank concrete box under the lotus, with one round "
          "doorway breathing out warm pink mist. No sign, no price, no guard. It doesn't "
          "need any.", loc=quay, **sc)
    W.obj("boats", "boats", "boats", "Fishing boats, yachts, a navy cutter with its guns "
          "still uncovered. Their crews are all inside the Den. Some of these boats have "
          "been here for years: you can tell by the weed on their lines.", loc=quay, **sc)
    W.obj("quay", "quay", "the quay", "Concrete on rusty stilts, cracked and patched and "
          "cracked again.", loc=quay, **sc)
    W.obj("cook", "cook", "the cook", "Old and thin, with a ship tattooed on his forearm "
          "and a name under it, faded past reading. He has the look of a man who missed a "
          "boat once and never stopped missing it.", loc=market, **sc)
    W.obj("noodles", "noodles", "noodles", "Two big pots of broth, steaming in the rain. "
          "It smells like the best thing you've smelled in ten years.", loc=market, **sc)
    W.obj("junk", "junk", "the junk stall", "Dead phones, a saxophone with no keys, a box "
          "of chips, and an old beige {hi}computer{lo}.", loc=market, **sc)
    W.obj("computer", "computer", "a computer", "An old beige computer, its keys worn "
          "smooth by somebody's fingers years ago. A card on it says NOT FOR SALE. For some "
          "reason you can't stop looking at it.", loc=market, **sc)
    W.obj("desk", "desk", "the desk", "A curve of white plastic, bare except for a vase "
          "with one pink flower in it. It has a single {hi}drawer{lo}.", loc=foyer, **sc)
    W.obj("drawer", "drawer", "a drawer", "A shallow drawer in the desk, on the "
          "hostess's side.", loc=foyer, **sc)
    W.obj("chair", "chair", "a chair", "Polites's chair: a cable runs from its headrest "
          "into the back of his neck. Under the headrest are a brass {hi}plate{lo} and a "
          "card {hi}slot{lo}; on the arm, the call {hi}button{lo}.", loc=lounge, **sc)
    W.obj("dream", "terminal", "a screen", "In the dream Polites is in a white kitchen "
          "full of sea light. A woman stands at the stove with her back to him, and through "
          "the window behind her you can see Ithaca. He's home. He's been home since "
          "yesterday.", loc=lounge, **sc)
    W.obj("plate", "plate", "a plate", "NEVER DISCONNECT A DREAMING GUEST. DREAM SHOCK IS "
          "PERMANENT. WAKE CYCLE: STAFF CARD ONLY.", loc=lounge, **sc)
    W.obj("slot", "slot", "a card slot", "A card slot under the plate, with a small grey "
          "light.", loc=lounge, **sc)
    W.obj("button", "button", "a button", "Brass, polished by a great many fingers. PRESS "
          "FOR ASSISTANCE.", loc=lounge, **sc)
    W.obj("cables", "cable", "cables", "Pink cables, one from every headrest, running up "
          "into the dark like the strings of puppets.", loc=lounge, **sc)
    W.obj("arm", "arm", "the arm", "A chrome arm on a rail along the ceiling. It pours "
          "with a dancer's flourish. It has poured a great many drinks.", loc=bar, **sc)
    W.obj("wine", "wine", "the drinks", "Tall glasses of something pink that smells of "
          "honey and rain.", loc=bar, **sc)
    W.obj("tank", "tank", "the tanks", "Deep-dive tanks: no chair, no screen, nothing "
          "between the sleeper and the dream. A tube breathes for each sleeper. Feed pipes "
          "run from the base of every tank through the north wall.", loc=suites, **sc)
    W.obj("iris", "iris", "IRIS", "A woman in an old uniform, her hair grown long in the "
          "gel. She has been here a long time.", loc=suites, **sc)
    W.obj("poppy", "poppy", "POPPY", "Perimedes's tank.", loc=suites, **sc)
    W.obj("orchid", "orchid", "ORCHID", "An old man, smiling. The nameplate is older than "
          "the others.", loc=suites, **sc)
    W.obj("door2", "doors", "a door", "A steel door marked STAFF, with a card "
          "{hi}reader{lo} beside it.", loc=suites, **sc)
    W.obj("reader", "slot", "a card reader", "A card reader with a small red light.",
          loc=suites, **sc)
    W.obj("vats", "vats", "the vats", "Steel vats as big as rooms, lit pink from inside, "
          "where the lotus is brewed. The air is so sweet it hurts.", loc=engine, **sc)
    W.obj("valves", "valve", "the valves", "Three wheel valves on a brass manifold, where "
          "the feed pipes from the suites come in. Their labels say IRIS, POPPY and "
          "ORCHID.", loc=engine, **sc)
    W.obj("lever", "lever", "the lever", "A big red lever marked MASTER. Everything in "
          "the building runs through it.", loc=engine, **sc)

    R = W.rule
    by_eurylochus = ("You walk him to the door, where Eurylochus is waiting outside to "
                     "take him back to the ship.")

    # --- the respirator, still in your bag from Troy
    for v in ("wear", "put"):
        R(EP, v, "respirator", when=[Carry("respirator"), NoFlag("mask_on")],
          do=[Msg("You strap the respirator on. The filter still tastes of Troy."),
              Set("mask_on")])
        R(EP, v, "respirator", when=[Flag("mask_on")], do=[Msg("You're already wearing it.")])
    R(EP, "remove", "respirator", when=[Flag("mask_on")],
      do=[Msg("You pull it off. The air is sweet."), Clr("mask_on")])
    R(EP, "drop", "respirator", when=[Flag("mask_on")],
      do=[Msg("You'd have to {hi}remove{lo} it first.")])
    R(EP, "take", "respirator", when=[Flag("mask_on")],
      do=[Msg("You're wearing it. ({hi}remove{lo} takes it off.)")])

    # --- the mist: the lotus in the air
    for r in den:
        R(EP, "TURN", when=[In(r), NoFlag("mask_on")], do=[Inc("haze")])
    for r in outside:
        R(EP, "TURN", when=[In(r)], do=[Cnt("haze", 0)])
    R(EP, "TURN", when=[CntEq("haze", 3), NoFlag("mask_on")],
      do=[Msg("{p}The mist is warm and sweet. You notice you've stopped worrying about the "
              "ship. In your ear PALLAS says, sharply: \"You're breathing it. Cover your "
              "face.\"")])
    R(EP, "TURN", when=[CntEq("haze", 5), NoFlag("mask_on")],
      do=[Msg("{p}Why did you come in here? There was a reason. It'll come back to you. "
              "There are so many empty chairs, and you are so tired.")])
    R(EP, "TURN", when=[CntEq("haze", 7), NoFlag("mask_on")],
      do=[Die("You find a chair, just for a minute. It is warm and it knows your shape. "
              "Somewhere there's a ship, and men waiting on it. Or was that a different "
              "ship? It doesn't matter. You're home." + LOST)])
    for r in den:
        R(EP, "examine", "mist", when=[In(r)],
          do=[Msg("Pink, warm, drifting up from the vents. It isn't perfume.")])
        R(EP, "smell", when=[In(r), Flag("mask_on")],
          do=[Msg("Rubber, and the ghost of Troy's smoke in the filter.")])
        R(EP, "smell", when=[In(r)],
          do=[Msg("Flowers, honey, rain on hot stone: the first day of summer. It smells "
                  "like home. That's the trouble.")])
        R(EP, "listen", when=[In(r)],
          do=[Msg("Music as slow as honey, and under it the soft breathing of a great many "
                  "sleepers.")])
        R(EP, "wait", when=[In(r)], do=[Msg("Time passes, sweetly.")])
        # every port in the Den dreams
        for v, n in (("hack", None), ("use", "deck"), ("put", "deck")):
            R(EP, v, n, when=[In(r), NoFlag("hack_warned")],
              do=[Msg("You jack in. The deck's screen floods pink, and for a moment you smell "
                      "bread and sea and your own front door. Then PALLAS cuts the link so "
                      "hard your teeth click. \"Every port in this building dreams,\" she "
                      "says. \"Whatever you plug in, it plugs into you. Don't.\""),
                  Set("hack_warned")])
            R(EP, v, n, when=[In(r)],
              do=[Die("You plug in again. This time PALLAS is too slow, or you are too quick. "
                      "The pink comes up the cable like warm water, and it's so easy, and "
                      "you're so tired, and you're home." + LOST)])
        for v in ("sit", "sleep"):
            R(EP, v, when=[In(r)],
              do=[Die("You sit down, just for a minute. The chair is warm and it knows your "
                      "shape, and the dream is already waiting, the one where you're home." +
                      LOST)])
    R(EP, "wait", do=[Msg("Time passes. The rain doesn't.")])
    R(EP, "smell", do=[Msg("Rain, diesel, noodles, and under it all something sweet.")])

    # --- aboard: Eurylochus and the hatch
    R(EP, "talk", "eurylochus", when=[In(aboard), CntEq("rescued", 3)],
      do=[Msg("\"That's all three, boss. Now shut that {hi}hatch{lo} before they're over the "
              "side.\"")])
    R(EP, "talk", "eurylochus", when=[In(aboard), CntGt("rescued", 0)],
      do=[Msg("\"The ones you've brought back are in the hold, asking very politely to go "
              "ashore again. I keep saying no. I'm running out of ways to say it.\"")])
    R(EP, "talk", "eurylochus", when=[In(aboard)],
      do=[Msg("\"They went into the Den, boss. The pink place under the flower. Everybody "
              "here says the same thing: whoever goes into the Den stays in the Den.\" He "
              "spits over the rail. \"I'm not going in there. Somebody has to keep the "
              "ship.\"")])
    R(EP, "TURN", when=[In(aboard), CntEq("rescued", 3), NoFlag("hatch_warned")],
      do=[Msg("{p}Your three men have the hatch up and are halfway out of the hold, and "
              "Eurylochus is pushing them back down one-handed. \"Boss! The {hi}hatch{lo}!\""),
          Set("hatch_warned")])
    for v in ("close", "push", "sit"):
        R(EP, v, "hatch", when=[In(aboard), CntEq("rescued", 3)],
          do=[Score(10),
              Msg("You slam the hatch down on three pairs of hands, gently, and shoot the "
                  "bolt. For an hour they beat on it and beg: one more night, one more "
                  "minute, they were home, they were {hi}home{lo}. Then they sleep, the "
                  "ordinary kind, the kind you wake up from.{p}"
                  "Eurylochus takes the ship out between the platforms. Behind you the "
                  "great lotus opens and closes, opens and closes, and nobody else leaves "
                  "Lotos tonight.{p}"
                  "Ahead the charts are blank. Somewhere past the edge of them is an island "
                  "where nobody will ask your name. They will ask for it."),
              Msg("{p}{hi}End of Episode II.{lo}"), Episode(3)])
    R(EP, "close", "hatch", when=[In(aboard)],
      do=[Msg("It's shut, and Eurylochus is sitting on it.")])
    R(EP, "open", "hatch", when=[In(aboard), CntGt("rescued", 0)],
      do=[Msg("Not with your men down there. They'd be over the side like cats.")])
    R(EP, "open", "hatch", when=[In(aboard)],
      do=[Msg("The hold is empty: everything you brought from Troy, which is nothing.")])

    # --- the quay
    for v, n in (("go", "den"), ("go", "in")):
        R(EP, v, n, when=[In(quay)], do=[Goto(foyer)])
    for v, n in (("go", "ship"), ("board", "ship"), ("board", None)):
        R(EP, v, n, when=[In(quay)], do=[Goto(aboard)])
    R(EP, "go", "market", when=[In(quay)], do=[Goto(market)])

    # --- the market: the cook
    R(EP, "talk", "cook", when=[In(market), NoFlag("talked_cook")],
      do=[Msg("\"Your crew went in the Den,\" he says. It isn't a question. \"Forty years "
              "ago so did mine. I went in after them, and I came out alone, and my ship had "
              "gone without me.\"{p}"
              "He pours something black into a paper cup and puts it on the counter. "
              "\"Coffee. Bitter as the sea. The lotus can't stand bitter: put a cup of this "
              "in a man's mouth and he remembers what he's for. And listen. Don't breathe "
              "the pink. Don't drink the pink. And don't plug into anything in there. "
              "{hi}Anything.{lo}\""),
          Put("coffee", "here"), Set("talked_cook")])
    R(EP, "talk", "cook", when=[In(market), At("coffee", "nowhere"), NoFlag("elpenor_back")],
      do=[Msg("\"Drank it yourself? Here.\" Another cup. \"It's for him, not for you.\""),
          Put("coffee", "here")])
    R(EP, "talk", "cook", when=[In(market), CntEq("rescued", 3)],
      do=[Msg("\"All of them?\" He looks at you for a long time. \"Go on, then. Go home. "
              "Somebody should.\"")])
    R(EP, "talk", "cook", when=[In(market)],
      do=[Msg("\"Don't breathe the pink. Don't drink the pink. Don't plug in. That's all I "
              "know, and it took me forty years.\"")])
    R(EP, "give", when=[In(market)], do=[Msg("He shakes his head. \"Keep it.\"")])
    for v, n in (("eat", None), ("take", "noodles"), ("eat", "noodles")):
        R(EP, v, n, when=[In(market), Flag("mask_on")], do=[Msg("Not through a respirator.")])
        R(EP, v, n, when=[In(market)],
          do=[Msg("The cook slides a bowl across without a word. The noodles are hot and "
                  "salty and real, and you eat them standing up in the rain. Nothing in ten "
                  "years has tasted this good.")])
    for v in ("take", "use", "touch"):
        R(EP, v, "computer", when=[In(market)],
          do=[Msg("\"Not for sale,\" says the cook, without turning round. \"It's waiting for "
                  "somebody. Thirty years it's been waiting.\"")])

    # --- the foyer: the hostess, her desk, her card
    R(EP, "talk", "hostess", when=[Here("hostess_l")],
      do=[Msg("\"In a moment, sweetie,\" she says, without looking up from the sleeper.")])
    R(EP, "talk", "hostess", when=[In(foyer), Flag("mask_on")],
      do=[Msg("\"Welcome home,\" she says. \"Oh, take that silly mask off, sweetie. Every "
              "dream is free. Sit anywhere you like.\"")])
    R(EP, "talk", "hostess", when=[In(foyer)],
      do=[Msg("\"Welcome home,\" she says, and in her way she means it. \"Every dream is "
              "free. Sit anywhere you like. You look so tired.\"")])
    R(EP, "attack", "hostess",
      do=[Msg("You'd lose. She's built to lift sleepers, and she'd go on smiling.")])
    R(EP, "open", "drawer", when=[In(foyer), At("hostess", foyer)],
      do=[Msg("Her hand closes over yours, cool and very strong. \"Staff only, sweetie.\"")])
    R(EP, "open", "drawer", when=[In(foyer), NoFlag("drawer_open")],
      do=[Msg("You slide the drawer open: lipstick, a vase of dead flowers, a broken mouse, "
              "and a spare staff {hi}card{lo}."),
          Set("drawer_open"), Put("card", "here")])
    R(EP, "open", "drawer", when=[In(foyer)],
      do=[Msg("Lipstick, dead flowers, a broken mouse.")])
    R(EP, "close", "drawer", when=[In(foyer)], do=[Msg("You push it shut.")])
    R(EP, "take", "card", when=[In(foyer), At("hostess", foyer), Here("card"), NotCarry("card")],
      do=[Msg("Her hand is on yours before you touch it. \"Staff only, sweetie.\" She slides "
              "the card back into the drawer and shuts it."),
          Put("card", "nowhere"), Clr("drawer_open")])
    R(EP, "take", "card", when=[In(foyer), At("hostess", foyer), NotCarry("card")],
      do=[Msg("She catches your wrist, gently. \"Staff only, sweetie.\"")])

    # --- the lounge: calling her away
    for v, n in (("push", "button"), ("push", "-"), ("use", "button"), ("call", "hostess"),
                 ("call", "-")):
        R(EP, v, n, when=[In(lounge), At("hostess", foyer)],
          do=[Msg("Somewhere a soft chime. The hostess comes gliding in from the foyer, "
                  "smiling, and bends over the chair beside Polites to check its sleeper's "
                  "cable. She's in no hurry. Nobody here is."),
              Put("hostess", "nowhere"), Put("hostess_l", lounge), Cnt("away", 7)])
        R(EP, v, n, when=[In(lounge)], do=[Msg("\"I'm right here, sweetie.\"")])
    R(EP, "call", "hostess", when=[In(foyer)],
      do=[Msg("\"Yes, sweetie?\" She waits, smiling, for you to sit down.")])
    R(EP, "TURN", when=[CntGt("away", 0)], do=[Dec("away")])
    R(EP, "TURN", when=[CntEq("away", 0), At("hostess_l", lounge), In(lounge)],
      do=[Msg("{p}The hostess straightens up and glides back to her desk.")])
    R(EP, "TURN", when=[CntEq("away", 0), At("hostess_l", lounge), In(foyer)],
      do=[Msg("{p}The hostess glides back in and takes her place behind the desk.")])
    R(EP, "TURN", when=[CntEq("away", 0), At("hostess_l", lounge)],
      do=[Put("hostess_l", "nowhere"), Put("hostess", foyer)])

    # --- Polites: never unplug a dreamer; use the wake cycle
    for v, n in (("unplug", None), ("pull", "cable"), ("pull", "polites"), ("take", "polites"),
                 ("unplug", "polites"), ("unplug", "chair"), ("take", "cable")):
        R(EP, v, n, when=[In(lounge), Here("hostess_l"), NoFlag("polites_back")],
          do=[Msg("Her hand closes on your wrist, cool and very strong. \"Never, sweetie. "
                  "Never cold.\"")])
        R(EP, v, n, when=[In(lounge), NoFlag("polites_back")],
          do=[Msg("Your hand stops on the cable. NEVER DISCONNECT A DREAMING GUEST, says the "
                  "plate, and you've seen men after dream shock. You've seen their eyes. "
                  "There has to be a gentler way out: the plate talks about a wake cycle.")])
    for v, n1, n2 in (("use", "card", "chair"), ("use", "card", "slot"), ("put", "card", "slot"),
                      ("put", "card", "chair"), ("use", "card", None), ("wake", "polites", None),
                      ("hint", "polites", None), ("use", "card", "polites")):
        R(EP, v, n1, n2, when=[In(lounge), Carry("card"), NoFlag("polites_back")],
          do=[Msg("You slide the staff card into the slot. A chime like a small bell, and the "
                  "light over the chair fades from pink to grey. On the screen the kitchen "
                  "goes quiet; the woman at the stove turns round at last, and she has no "
                  "face, and Polites wakes up.{p}"
                  "\"Boss?\" He stares at you, at the chairs, at his own hands. \"I was home. "
                  "I was home, and Mum was making...\" He doesn't finish. " + by_eurylochus),
              Put("polites", "nowhere"), Set("polites_back"), Inc("rescued"), Score(10)])
    for v in ("wake", "talk"):
        R(EP, v, "polites", when=[In(lounge), NoFlag("polites_back")],
          do=[Msg("You shake him and say his name. He smiles and murmurs something about "
                  "breakfast. In his dream, you aren't there.")])

    # --- Elpenor: something bitter
    R(EP, "talk", "elpenor", when=[In(bar)],
      do=[Msg("\"Friend!\" He throws an arm round your neck. He doesn't know you. \"Have a "
              "drink. Have two. I had a ship once... no. No, I didn't. Did I?\"")])
    for v in ("take", "pull", "wake", "push"):
        R(EP, v, "elpenor", when=[In(bar)],
          do=[Msg("You haul him off his stool. He laughs, slides out of your hands like water "
                  "and climbs back onto it. \"Friend! You came back!\"")])
    for v, n1, n2 in (("give", "coffee", "elpenor"), ("give", "elpenor", "coffee"),
                      ("use", "coffee", "elpenor"), ("put", "coffee", "elpenor"),
                      ("throw", "coffee", "elpenor")):
        R(EP, v, n1, n2, when=[In(bar), Carry("coffee")],
          do=[Msg("Elpenor takes the cup to be polite and drinks it to be polite, and his face "
                  "folds up like a fist. \"Ugh! What... boss?\" He looks at the pink glass, "
                  "then at you, then at his hands, as if they belonged to somebody else. "
                  "\"How long have I been here?\" Long enough. " + by_eurylochus),
              Put("coffee", "nowhere"), Put("elpenor", "nowhere"), Set("elpenor_back"),
              Inc("rescued"), Score(10)])
    R(EP, "drink", "coffee", when=[NotCarry("coffee")], do=[Msg("You haven't got any.")])
    R(EP, "drink", "coffee", when=[Flag("mask_on")], do=[Msg("Not through a respirator.")])
    R(EP, "drink", "coffee",
      do=[Msg("You drink it. Bitter as the sea, and for a moment your head is very clear. "
              "Somebody else needed it more."), Put("coffee", "nowhere")])
    R(EP, "drink", when=[In(bar), Flag("mask_on")], do=[Msg("Not through a respirator.")])
    R(EP, "drink", when=[In(bar)],
      do=[Die("You raise a glass, just to see what the fuss is about. It tastes of honey and "
              "rain and the first day of summer, so you have another, and somebody asks your "
              "name, and you find you can't remember it. It doesn't matter. Nothing matters. "
              "You're home." + LOST)])
    R(EP, "take", "wine", when=[In(bar)],
      do=[Msg("Before your hand gets there the chrome arm has set a fresh glass in front of "
              "you. \"On the house,\" it says. Everything here is on the house.")])
    R(EP, "talk", "arm", when=[In(bar)],
      do=[Msg("\"What'll it be?\" it says, in a voice like a lift announcement, and pours you "
              "a pink before you can answer.")])

    # --- Perimedes: the tank, the staff door, the valve
    for v in ("take", "pull", "wake", "talk", "hint", "push"):
        R(EP, v, "perimedes", when=[In(suites), Flag("poppy_drained"), NoFlag("perimedes_back")],
          do=[Msg("You climb into the tank and haul him out by the armpits. He's lighter than "
                  "he should be. He coughs up pink and looks at you for a long time.{p}"
                  "\"Boss,\" he says at last. \"I was nobody in there. It was lovely.\" You "
                  "help him down the stair. " + by_eurylochus),
              Put("perimedes_d", "nowhere"), Set("perimedes_back"), Inc("rescued"), Score(10)])
        if v != "hint":
            R(EP, v, "perimedes", when=[In(suites), NoFlag("perimedes_back")],
              do=[Msg("He's under two metres of gel, behind glass as thick as your arm. You'd "
                      "have to empty the tank.")])
    for v in ("attack", "open"):
        R(EP, v, "tank", when=[In(suites)],
          do=[Msg("The glass is as thick as your arm, and if you did break it he'd drown in "
                  "the air before he woke.")])
        R(EP, v, "poppy", when=[In(suites)],
          do=[Msg("The glass is as thick as your arm, and if you did break it he'd drown in "
                  "the air before he woke.")])
    for n in ("tank", "poppy"):
        R(EP, "turn", n, when=[In(suites)],
          do=[Msg("There's no drain up here. The feed pipes run north, through the wall.")])
    R(EP, "examine", "poppy", when=[In(suites), Flag("poppy_drained")],
      do=[Msg("Drained. The gel has gone, and the glass is streaked pink.")])
    R(EP, "TURN", when=[In(suites), Flag("poppy_drained"), NoFlag("saw_drained")],
      do=[Msg("{p}The POPPY tank is empty. Perimedes lies at the bottom in a slick of pink, "
              "coughing."), Set("saw_drained")])
    for v, n1, n2 in (("open", "doors", None), ("use", "card", "doors"), ("use", "card", "slot"),
                      ("put", "card", "slot"), ("use", "card", None), ("open", "slot", None)):
        R(EP, v, n1, n2, when=[In(suites), Carry("card"), NoFlag("core_open")],
          do=[Msg("You touch the card to the reader. Its light goes green, and the steel door "
                  "slides aside on a hot, humming room."), Set("core_open"), Score(5)])
    R(EP, "open", "doors", when=[In(suites), Flag("core_open")], do=[Msg("It's open.")])
    R(EP, "open", "doors", when=[In(suites)],
      do=[Msg("Locked. There's a card reader beside it.")])
    R(EP, "go", "north", when=[In(suites), NoFlag("core_open")],
      do=[Msg("The steel door is shut. There's a card reader beside it.")])

    # --- the engine room
    for v in ("pull", "push", "turn", "use"):
        R(EP, v, "lever", when=[In(engine)],
          do=[Msg("You put your hand on it, and PALLAS says very quietly: \"There are two "
                  "hundred people dreaming in this building, some of them for years. Pull that "
                  "and they all wake at once, cold. Most of them won't remember how to be "
                  "awake.\" You take your hand away.")])
    for v in ("turn", "close", "open", "use", "pull", "push"):
        for n1, n2 in (("poppy", None), ("valve", "poppy")):
            R(EP, v, n1, n2, when=[In(engine), NoFlag("poppy_drained")],
              do=[Msg("You spin the POPPY wheel shut. Inside the wall the feed pipe gurgles, "
                      "knocks, and goes quiet. Somewhere above you a tank is emptying."),
                  Set("poppy_drained"), Put("perimedes", "nowhere"),
                  Put("perimedes_d", suites), Score(10)])
            R(EP, v, n1, n2, when=[In(engine)], do=[Msg("POPPY is shut. Its tank is empty.")])
        for n1, n2 in (("iris", None), ("orchid", None), ("valve", "iris"), ("valve", "orchid")):
            R(EP, v, n1, n2, when=[In(engine)],
              do=[Msg("You turn it, and somewhere above you a stranger begins to stir and moan, "
                      "and you spin it back. Not your crew. Not tonight.")])
        R(EP, v, "valve", when=[In(engine)],
          do=[Msg("Which one: IRIS, POPPY or ORCHID?")])
    for n in ("iris", "poppy", "orchid"):
        R(EP, "examine", n, when=[In(engine)],
          do=[Msg("A brass wheel valve on a feed pipe from the suites, labelled " +
                  n.upper() + ".")])

    # --- PALLAS
    R(EP, "talk", "pallas",
      do=[Msg("PALLAS, in your ear: \"I don't like this place. It's too kind.\"")])
    hints = [
        ([In(aboard), CntEq("rescued", 3)], "The hatch. Shut it."),
        ([In(aboard), CntGt("rescued", 0)], "Good. Now the others."),
        ([In(aboard)], "Your men are in the Den. Ask in the market first: somebody there "
                       "knows it."),
        ([In(quay), NoFlag("talked_cook")], "Before you go in there, ask around. The cook in "
                                            "the market has the look."),
        ([In(quay), NoFlag("mask_on"), CntGt("rescued", 0)],
         "Keep your respirator on in there."),
        ([In(quay), NoFlag("mask_on")], "That mist isn't perfume. You still have your "
                                        "respirator from Troy. Wear it."),
        ([In(quay)], "North, into the Den."),
        ([In(market), NoFlag("talked_cook")], "Talk to the cook."),
        ([In(market), At("coffee", market)], "Take the coffee. It's for one of your men."),
        ([In(market)], "He told you everything he knows. Believe him."),
        ([NoFlag("mask_on")], "Cover your face. Now."),
        ([In(foyer), NoFlag("elpenor_back")], "Your men: one at the bar, one in the lounge, "
                                              "one upstairs. The bar is easiest."),
        ([In(foyer), NotCarry("card"), At("hostess", foyer)],
         "That card would open a great many things. She never leaves her desk, unless a "
         "guest calls her."),
        ([In(foyer), NotCarry("card"), NoFlag("drawer_open")], "She's away. Her desk "
                                                                 "has a drawer."),
        ([In(foyer), NotCarry("card")], "Take the card."),
        ([In(foyer)], "The card works on Polites's chair and on the staff door upstairs."),
        ([In(bar), NoFlag("elpenor_back"), Carry("coffee")], "Give Elpenor the coffee."),
        ([In(bar), NoFlag("elpenor_back")], "He's drunk on lotus. Something bitter would cut "
                                            "through it. The cook had something."),
        ([In(bar)], "Don't drink anything."),
        ([In(lounge), NoFlag("polites_back"), Here("hostess_l"), NotCarry("card")],
         "She's away from her desk. Go and look in it, quickly."),
        ([In(lounge), NoFlag("polites_back"), NotCarry("card")],
         "Don't pull his cable. The wake cycle needs a staff card. That button calls her "
         "away from her desk."),
        ([In(lounge), NoFlag("polites_back")], "Use the card on his chair."),
        ([In(lounge)], "Polites is safe. Go."),
        ([In(suites), Flag("poppy_drained"), NoFlag("perimedes_back")], "Get him out."),
        ([In(suites), NoFlag("perimedes_back"), NoFlag("core_open"), NotCarry("card")],
         "You'll never get him out through the gel. The tanks are fed from behind that "
         "door, and the door wants a staff card."),
        ([In(suites), NoFlag("perimedes_back"), NoFlag("core_open")],
         "Use the card on the door."),
        ([In(suites), NoFlag("perimedes_back")], "Whatever feeds his tank is through that "
                                                 "door."),
        ([In(suites)], "Nothing more up here."),
        ([In(engine), NoFlag("poppy_drained")], "Shut his tank's valve. POPPY."),
        ([In(engine)], "Back upstairs. Leave that lever alone."),
    ]
    for cond, text in hints:
        R(EP, "hint", when=cond, do=[Msg("PALLAS, in your ear: \"" + text + "\"")])
