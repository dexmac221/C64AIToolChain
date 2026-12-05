"""NOBODY - Episode VI: Ithaca.

Home, alone, late, on a stranger's ship, as Tiresias said. A hundred and
eight suitors, the reps of every corporation that wants Ithaca's data haven,
are eating your herds and bidding for your wife. Penelope has kept them off
for years: she migrates the haven to the winner by day and undoes it by
night.

- PALLAS, in person for once, gives you a beggar's face.
- Eumaeus, the old sysadmin who keeps your backups, takes the beggar in, and
  keeps the power brick of your old machine on his shelf. Telemachus comes;
  tell him who you are, and he takes the suitors' drones out of the house
  network.
- Penelope talks to the beggar. Old Eurycleia washes his feet and knows the
  scar: stop her mouth.
- The contest: whoever boots the bow, an old 8-bit machine, and sends a
  signal through twelve axes in a row. String it with the brick, switch it
  on, shoot. Then Antinous.
- The last test is the bed: nobody can move it.
"""
import math
import random

from art import ellipse, dots, neon_text, text_width, persp
from nb import (Pic, BLACK, BLUE, LBLUE, WHITE, CYAN, ORANGE, YELLOW, RED, PURPLE, BROWN,
                GREEN, LGREY, In, Here, Carry, NotCarry, Flag, NoFlag, CntEq,
                Msg, Goto, Put, Set, Clr, Inc, Score, Die, Win, ShowPic, RoomPic)

EP = 6
SX = 0.62                       # fat pixels: x scale for anything round


# ------------------------------------------------------------- drawing

def water(p, y0, y1, pen, seed, n=4, x0=0, x1=159, step=4):
    rnd = random.Random(seed)
    for y in range(y0, y1, step):
        for _ in range(n):
            x = rnd.randint(x0, x1 - 6)
            p.seg(x, y, x + rnd.randint(2, 10), y, pen=pen)


def olive(p, x, y, h, trunk, leaves, seed, spread=14):
    """An olive tree: a twisted trunk and a ragged crown of small leaves."""
    rnd = random.Random(seed)
    p.poly([(x, y), (x + rnd.uniform(-2, 2), y - h * 0.35), (x - 1, y - h * 0.6),
            (x + 1, y - h * 0.75)], pen=trunk)
    for k in (-1, 1):
        p.seg(x, y - h * 0.6, x + k * spread * 0.4, y - h * 0.85, pen=trunk)
    for _ in range(int(spread * 4)):
        a = rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(0.15, 1.0) ** 0.5
        cx = x + math.cos(a) * spread * 0.9 * r
        cy = y - h * 0.88 + math.sin(a) * max(5, h * 0.3) * r
        p.seg(cx, cy, cx + rnd.choice((-2, 2)), cy + rnd.choice((-1, 1)), pen=leaves)


def person(p, x, y, s, pen, hair=False, stick=False):
    """A standing figure, feet at (x, y), about 40*s tall."""
    hy = y - 36 * s
    p.poly(ellipse(x, hy, 2.6 * s, 4 * s, 10), pen=pen)
    sh = y - 30 * s
    p.poly([(x - 4 * s, y), (x - 4.5 * s, sh + 2 * s), (x - 1.5 * s, sh), (x + 1.5 * s, sh),
            (x + 4.5 * s, sh + 2 * s), (x + 4 * s, y)], pen=pen)
    p.seg(x - 4.5 * s, sh + 2 * s, x - 5.5 * s, sh + 16 * s, pen=pen)
    p.seg(x + 4.5 * s, sh + 2 * s, x + 5.5 * s, sh + 16 * s, pen=pen)
    if hair:
        p.poly([(x - 2.6 * s, hy - 1 * s), (x - 3.5 * s, hy + 8 * s), (x - 3 * s, hy + 14 * s)],
               pen=pen)
        p.poly([(x + 2.6 * s, hy - 1 * s), (x + 3.5 * s, hy + 8 * s), (x + 3 * s, hy + 14 * s)],
               pen=pen)
    if stick:
        p.seg(x + 6 * s, sh + 14 * s, x + 7 * s, y, pen=pen)


# ------------------------------------------------------------- pictures

def pic_card():
    p = Pic("ithaca").pal(BLACK, BLUE, ORANGE, YELLOW)
    dots(p, 20, 0, 0, 159, 70, pen=1, seed=3)
    x0 = (160 - text_width("VI", 4, 2)) // 2
    neon_text(p, "VI", x0, 6, 4, 4, 2, core=3, halo=2)
    hz = 124
    # dawn on the horizon
    p.poly(ellipse(132, hz, 12, 10, 12, math.pi, 2 * math.pi), pen=3)
    for y, w in ((hz - 2, 40), (hz - 5, 30), (hz - 9, 18)):
        p.seg(132 - w, y, 132 + w, y, pen=2)
    # the island: a hill, olive trees, the house on top with every window lit
    p.poly([(0, hz), (14, 112), (34, 98), (52, 82), (68, 74), (88, 74), (104, 86), (118, 104),
            (126, hz)], pen=1)
    p.rect(58, 56, 98, 74, pen=0)
    p.poly([(58, 74), (58, 60), (78, 50), (98, 60), (98, 74)], pen=2)
    for x in range(62, 96, 6):
        p.rect(x, 64, x + 2, 68, pen=3)
    p.seg(66, 56, 66, 42, pen=2).plot(66, 41, pen=3)
    for x, y, h, sd in ((22, 114, 20, 1), (40, 102, 20, 2), (108, 98, 18, 3), (118, 114, 18, 4)):
        olive(p, x, y, h, 2, 1, sd, spread=8)
    # the sea, and the Phaeacian ship slipping away
    p.seg(0, hz, 159, hz, pen=1)
    water(p, hz + 4, 200, 1, 8, n=3, step=5)
    for y in range(hz + 4, 170, 5):
        p.seg(128, y, 136, y, pen=2)
    p.poly([(96, 178), (150, 176), (156, 172), (104, 174)], pen=3, closed=True)
    p.seg(70, 178, 96, 177, pen=2).seg(60, 180, 90, 179, pen=1)
    return p


def cove(name, pallas):
    p = Pic(name).pal(BLACK, BLUE, CYAN, WHITE)
    # fog
    rnd = random.Random(4)
    for _ in range(16):
        x, y = rnd.randint(-10, 150), rnd.randint(4, 96)
        w, h = rnd.randint(10, 40), rnd.randint(3, 9)
        p.rect(x, y, x + w, y + h, pen=1, dither=True)
    # the cliff and the cave in it
    p.poly([(0, 20), (22, 34), (30, 60), (44, 74), (48, 110), (60, 140)], pen=3)
    p.rect(8, 96, 34, 136, pen=0)
    p.poly([(8, 138)] + ellipse(21, 112, 13, 24, 12, math.pi, 2 * math.pi) + [(34, 138)], pen=2)
    # the path going up into the fog
    for k in range(8):
        x, y = 70 + k * 9, 132 - k * 12
        p.seg(x, y, x + 5, y - 3, pen=1)
    # the beach
    p.seg(0, 150, 159, 150, pen=1)
    water(p, 154, 200, 1, 6, n=2, step=6)
    for x, y, r in ((14, 146, 5), (40, 144, 4), (64, 146, 6), (148, 144, 5), (98, 148, 3)):
        p.poly(ellipse(x, y, r, r * 0.6, 10), pen=1)
    # the gifts: chests piled on the stones
    for x, y in ((74, 168), (92, 172), (82, 156)):
        p.rect(x - 8, y - 9, x + 8, y, pen=0)
        p.poly([(x - 8, y), (x - 8, y - 9), (x + 8, y - 9), (x + 8, y)], pen=3, closed=True)
        p.seg(x - 8, y - 6, x + 8, y - 6, pen=3).plot(x, y - 4, pen=2)
    # the rock, and PALLAS on it: a young herdsman made of light
    p.poly([(112, 150), (114, 138), (124, 134), (138, 136), (142, 150)], pen=1)
    if pallas:
        x, y = 126, 134
        p.glow(ellipse(x, y - 34, 3, 5, 10), core=3, halo=2)
        p.glow([(x, y - 29), (x - 1, y - 12), (x - 6, y - 10), (x - 8, y)], core=3, halo=2)
        p.glow([(x - 1, y - 12), (x + 6, y - 8), (x + 8, y + 2)], core=3, halo=2)
        p.glow([(x, y - 24), (x - 7, y - 16), (x - 10, y - 20)], core=3, halo=2)
        p.glow([(x + 1, y - 24), (x + 10, y - 20), (x + 12, y - 44), (x + 9, y - 48)],
               core=3, halo=2)
    return p


def pic_hut():
    p = Pic("hut").pal(BLACK, BROWN, GREEN, LGREY)
    p.poly([(0, 120), (40, 110), (90, 104), (159, 96)], pen=1)
    for x, y, h, sd in ((12, 120, 40, 1), (148, 100, 46, 2), (126, 104, 30, 3), (30, 116, 26, 4)):
        olive(p, x, y, h, 1, 2, sd, spread=16)
    # the shed of old servers behind, lights blinking
    p.rect(70, 70, 150, 100, pen=0)
    p.poly([(70, 100), (70, 74), (150, 70), (150, 100)], pen=1)
    for x in range(76, 148, 8):
        p.seg(x, 78, x, 96, pen=1)
        for y in range(80, 96, 5):
            p.plot(x + 2, y + (x % 3), pen=2)
    # the stone hut, its door, the smoke
    p.rect(20, 100, 76, 156, pen=0)
    p.poly([(20, 156), (20, 108), (48, 92), (76, 108), (76, 156)], pen=3)
    for y in range(114, 156, 8):
        p.seg(22, y, 74, y, pen=1)
    p.rect(42, 128, 54, 156, pen=0)
    p.poly([(42, 156), (42, 128), (54, 128), (54, 156)], pen=3)
    p.poly([(64, 100), (64, 90), (68, 90), (68, 104)], pen=3)
    p.poly([(66 + 3 * math.sin(y / 5.0), y) for y in range(88, 50, -3)], pen=1)
    # Eumaeus in the doorway with his stick, and the dogs
    person(p, 98, 176, 1.1, 3, stick=True)
    for x, f in ((122, -1), (142, -1)):
        p.poly(ellipse(x, 172, 6, 3, 10), pen=3)
        hx = x + f * 7
        p.poly([(x + f * 5, 171), (hx, 165), (hx + f * 4, 167), (hx + f * 2, 169), (hx, 169)],
               pen=3)
        p.seg(hx, 165, hx - f * 1, 162, pen=3)
        p.seg(x - f * 6, 171, x - f * 9, 166, pen=3)
        for lx in (x - 4, x - 2, x + 2, x + 4):
            p.seg(lx, 175, lx, 181, pen=3)
    p.seg(0, 184, 159, 184, pen=1)
    return p


def gate(name, lit):
    p = Pic(name).pal(BLACK, BLUE, ORANGE, YELLOW)
    # the house up the road, every window lit, music
    p.rect(30, 20, 130, 70, pen=0)
    p.poly([(30, 70), (30, 30), (80, 12), (130, 30), (130, 70)], pen=1)
    for x in range(38, 126, 12):
        p.rect(x, 40, x + 5, 50, pen=3, dither=True)
    p.rect(72, 54, 88, 70, pen=2)
    # the road in, between the gateposts
    p.seg(72, 70, 30, 199, pen=1).seg(88, 70, 130, 199, pen=1)
    for x0, x1 in ((6, 24), (136, 154)):
        p.poly([(x0, 199), (x0, 60), (x1, 60), (x1, 199)], pen=1)
        cx = (x0 + x1) // 2
        p.poly([(cx - 6, 60), (cx - 6, 50), (cx + 6, 50), (cx + 6, 60)], pen=2)
        p.plot(cx + (4 if x0 < 80 else -4), 55, pen=3)
    p.seg(24, 64, 136, 64, pen=1)
    # the heap by the gate, and Argos on it
    rnd = random.Random(9)
    for _ in range(18):
        x, y = rnd.randint(26, 70), rnd.randint(170, 196)
        p.seg(x, y, x + rnd.randint(-10, 10), y + rnd.randint(-4, 4), pen=1)
    x, y = 44, 170
    p.rect(x - 16, y - 16, x + 22, y + 2, pen=0)
    p.poly([(x - 12, y), (x - 13, y - 7), (x - 8, y - 9), (x + 6, y - 9), (x + 8, y)], pen=2,
           closed=True)
    for k in range(3):
        p.seg(x - 8 + k * 5, y - 9, x - 8 + k * 5, y - 1, pen=1)
    p.poly([(x + 8, y), (x + 9, y - 7), (x + 17, y - 7), (x + 19, y - 3), (x + 18, y),
            (x + 8, y)], pen=2)
    p.poly([(x + 10, y - 7), (x + 11, y - 13), (x + 13, y - 7)], pen=2)
    p.seg(x + 6, y + 1, x + 20, y + 1, pen=2)
    p.poly([(x - 12, y - 3), (x - 16, y), (x - 18, y + 1)], pen=2)
    p.plot(x + 15, y - 5, pen=3 if lit else 1)
    if lit:
        p.plot(x + 16, y - 5, pen=3)
    return p


def hall(name, full):
    p = Pic(name).pal(BLACK, RED, ORANGE, YELLOW)
    vp = (80, 56)
    # roof beams, walls, the fire at the far end
    for x in range(-40, 201, 30):
        q = persp(vp, (x, 0), 0.85)
        p.seg(x, 0, q[0], q[1], pen=1)
    for pt in ((0, 120), (159, 120)):
        q = persp(vp, pt, 0.85)
        p.seg(pt[0], pt[1], q[0], q[1], pen=1)
    p.glow([(74, 66), (77, 58), (80, 62), (83, 54), (86, 66)], core=3, halo=2)
    # the long table down the middle
    t0, t1 = (40, 150), (120, 150)
    a, b = persp(vp, t0, 0.8), persp(vp, t1, 0.8)
    p.poly([t0, a, b, t1], pen=2, closed=True)
    p.seg(40, 150, 40, 168, pen=2).seg(120, 150, 120, 168, pen=2)
    rnd = random.Random(2)
    if full:
        # suitors along both sides, smaller as they go back
        for side in (-1, 1):
            for t in (0.05, 0.22, 0.38, 0.52, 0.63, 0.72):
                q = persp(vp, (80 + side * 50, 150), t)
                s = 1 - t
                p.poly(ellipse(q[0], q[1] - 14 * s, 3 * s, 4.5 * s, 8), pen=2)
                p.poly([(q[0] - 6 * s, q[1]), (q[0] - 4 * s, q[1] - 9 * s),
                        (q[0] + 4 * s, q[1] - 9 * s), (q[0] + 6 * s, q[1])], pen=2)
        # drones over the tables, like flies
        for _ in range(16):
            t = rnd.uniform(0.05, 0.75)
            q = persp(vp, (rnd.randint(20, 140), rnd.randint(70, 110)), t)
            s = 1 - t
            p.poly([(q[0] - 3 * s, q[1]), (q[0], q[1] - 2 * s), (q[0] + 3 * s, q[1]),
                    (q[0], q[1] + 2 * s)], pen=3, closed=True)
        # Antinous in front, leaning back, his feet on your chair
        p.rect(96, 120, 159, 199, pen=0)
        # his chair, and yours under his feet
        p.poly([(150, 116), (148, 170), (124, 170), (122, 199)], pen=1)
        p.seg(148, 170, 150, 199, pen=1)
        p.poly([(98, 160), (114, 160), (114, 199)], pen=1).seg(100, 160, 100, 199, pen=1)
        p.seg(98, 160, 96, 136, pen=1)
        # Antinous
        x, y = 140, 128
        p.poly(ellipse(x, y, 4, 6, 10), pen=3)
        p.poly([(x, y + 6), (x + 2, y + 24), (x + 1, y + 40)], pen=3)
        p.poly([(x - 2, y + 9), (x + 3, y + 10)], pen=3)
        p.poly([(x + 1, y + 40), (x - 14, y + 34), (x - 30, y + 30)], pen=3)
        p.poly([(x - 2, y + 40), (x - 16, y + 38), (x - 30, y + 33)], pen=3)
        p.poly([(x - 30, y + 30), (x - 33, y + 27)], pen=3).poly([(x - 30, y + 33), (x - 34, y + 31)], pen=3)
        p.poly([(x + 1, y + 14), (x - 8, y + 20), (x - 12, y + 12)], pen=3)
        p.poly([(x - 14, y + 6), (x - 10, y + 6), (x - 11, y + 12), (x - 13, y + 12), (x - 14, y + 6)],
               pen=2)
    else:
        # chairs overturned, dead drones on the floor, the twelve axes still glowing
        for t in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.58, 0.65, 0.71, 0.76, 0.8, 0.83):
            q = persp(vp, (80, 136), t)
            s = 1 - t
            p.poly(ellipse(q[0], q[1], 4 * s, 6 * s, 10), pen=3)
            p.seg(q[0], q[1] + 6 * s, q[0], q[1] + 12 * s, pen=2)
        for _ in range(14):
            x, y = rnd.randint(4, 156), rnd.randint(170, 196)
            p.poly([(x - 3, y), (x, y - 1), (x + 3, y), (x, y + 1)], pen=1, closed=True)
        for x, y, a in ((20, 180, 0.4), (60, 190, -0.6), (110, 186, 0.9), (144, 176, -0.3)):
            p.seg(x, y, x + 12 * math.cos(a), y + 12 * math.sin(a), pen=2)
            p.seg(x, y, x - 6 * math.sin(a), y + 8, pen=2)
    return p


def pic_bow():
    p = Pic("bow").pal(BLACK, BLUE, LBLUE, LGREY)
    # the old monitor: light blue border, blue screen, READY.
    p.poly([(16, 106), (16, 6), (144, 6), (144, 106)], pen=3, closed=True)
    p.rect(22, 12, 138, 98, pen=2)
    p.rect(30, 20, 130, 90, pen=1)
    neon_text(p, "READY.", 36, 30, 3, 3, 1, core=2, halo=1)
    p.rect(36, 54, 40, 59, pen=2)
    p.seg(60, 106, 56, 116, pen=3).seg(100, 106, 104, 116, pen=3).seg(50, 116, 110, 116, pen=3)
    # the machine: a wedge with a keyboard, the switch on the side
    p.poly([(14, 186), (24, 150), (136, 150), (146, 186)], pen=3, closed=True)
    p.seg(16, 180, 144, 180, pen=3)
    for k, (y, x0, x1) in enumerate(((156, 30, 128), (162, 28, 130), (168, 26, 132), (174, 24, 134))):
        for x in range(int(x0), int(x1), 7):
            p.rect(x, y, x + 4, y + 3, pen=1 if k % 2 else 2, dither=False)
    p.rect(60, 175, 100, 178, pen=2)
    p.rect(146, 166, 150, 172, pen=3)
    # the brick and its cable
    p.poly([(4, 120), (4, 136), (22, 136), (22, 120), (4, 120)], pen=3)
    p.poly([(22, 128), (34, 132), (40, 144), (30, 152)], pen=3)
    p.poly([(4, 128), (0, 128)], pen=3)
    return p


def pic_upper():
    p = Pic("upper").pal(BLACK, PURPLE, LBLUE, WHITE)
    # the window: the sea at night, the moon
    p.poly([(104, 120)] + ellipse(130, 40, 26, 28, 12, math.pi, 2 * math.pi) +
           [(156, 120)], pen=1)
    p.seg(104, 120, 156, 120, pen=1)
    p.poly(ellipse(140, 32, 5, 7, 10), pen=3)
    p.seg(104, 80, 156, 80, pen=1)
    for y in range(84, 118, 5):
        p.seg(132, y, 148, y, pen=3 if y % 2 else 1)
    # the loom of light: the haven's encryption, knotted by day, unpicked by night
    p.seg(30, 20, 30, 150, pen=2).seg(92, 20, 92, 150, pen=2)
    p.seg(30, 24, 92, 24, pen=2).seg(30, 146, 92, 146, pen=2)
    for x in range(34, 90, 4):
        p.seg(x, 26, x, 144 - (x * 7) % 40, pen=2)
    for y in range(40, 110, 9):
        w = 8 + (y * 11) % 22
        p.seg(61 - w, y, 61 + w, y, pen=1)
    # Penelope at it, in profile, her long hair down
    x, y = 112, 100
    p.rect(96, 88, 128, 176, pen=0)
    p.poly(ellipse(x, y, 5, 7, 12), pen=3)
    p.poly([(x - 4, y - 1), (x - 8, y + 4), (x - 6, y + 4)], pen=3)
    for k in range(3):
        p.poly([(x + 2 + k * 2, y - 6), (x + 6 + k * 2, y + 14), (x + 6 + k * 2, y + 40)],
               pen=3 if k != 1 else 1)
    p.poly([(x, y + 7), (x + 2, y + 30), (x + 1, y + 50), (x + 6, y + 76)], pen=3)
    p.poly([(x, y + 14), (x - 10, y + 24), (x - 22, y + 20)], pen=3)
    p.poly([(x + 1, y + 50), (x - 12, y + 50), (x - 14, y + 76)], pen=3)
    p.seg(x - 4, y + 54, x + 10, y + 54, pen=1).seg(x - 2, y + 54, x - 2, y + 76, pen=1)
    p.seg(0, 176, 159, 176, pen=1)
    # the lamp, and the basin on the floor
    p.glow([(16, 60), (16, 54)], core=3, halo=2)
    p.seg(16, 62, 16, 176, pen=1)
    p.poly(ellipse(54, 172, 10, 3, 12), pen=2)
    return p


def bedroom(name, couple):
    p = Pic(name).pal(BLACK, BROWN, GREEN, WHITE)
    # the window and the moon
    p.poly([(8, 70), (8, 30), (40, 30), (40, 70)], pen=1, closed=True)
    p.poly(ellipse(28, 44, 3, 5, 10), pen=3)
    # the olive tree growing up through the floor, its branches across the ceiling
    x = 92
    for dx in (-8, 8):
        p.poly([(x + dx, 199), (x + dx * 0.7 + 3, 150), (x + dx * 0.9 - 2, 100),
                (x + dx * 0.6, 60)], pen=1)
    p.seg(x - 5, 60, x - 40, 20, pen=1).seg(x + 5, 60, x + 50, 14, pen=1).seg(x, 60, x + 6, 0, pen=1)
    rnd = random.Random(12)
    for _ in range(70):
        cx, cy = rnd.randint(40, 159), rnd.randint(0, 40)
        p.seg(cx, cy, cx + rnd.choice((-2, 2)), cy + 1, pen=2)
    # the bed, built on its stump: the trunk is one corner post
    p.poly([(x, 140), (150, 140), (156, 156), (x + 6, 156), (x, 140)], pen=3)
    p.poly([(x, 140), (44, 148), (48, 166), (x + 6, 156)], pen=3)
    p.seg(48, 166, 48, 186, pen=3).seg(156, 156, 156, 176, pen=3)
    for k in range(6):
        p.plot(56 + k * 8, 156 + k, pen=3)
    if couple:
        # the two of you, sitting close
        for bx, lean in ((112, 1), (126, -1)):
            p.rect(bx - 6, 98, bx + 6, 140, pen=0)
            p.poly(ellipse(bx + lean * 2, 106, 3, 5, 10), pen=3)
            p.poly([(bx - 5, 140), (bx - 4, 116), (bx + lean * 2, 112), (bx + 5, 118), (bx + 5, 140)],
                   pen=3)
        p.seg(116, 120, 124, 124, pen=3).seg(122, 120, 114, 124, pen=3)
    else:
        dots(p, 40, 44, 120, 159, 170, pen=1, seed=5)
    return p


# ---------------------------------------------------------------- world

INTRO = ("The Phaeacians are a people of the sea who ask no questions. Their ships sail "
         "themselves, faster than thought, and they took you home for nothing, for the story. "
         "You slept the whole way.{p}"
         "Everything else is behind you now. The island of the Sun, where your men broke into "
         "the herds while you slept, and the sea took every one of them for it. Seven years on "
         "Ogygia, with a woman who offered to upload you: no age, no death, for ever. You said "
         "no. You wanted to go home.{p}"
         "And you came home alone, late, on a stranger's ship, exactly as Tiresias said. You "
         "wake on a beach in the fog, with the Phaeacians' gifts piled round you, and you don't "
         "know where you are.")

APPEAR = ("{p}Somebody is sitting on the rock beside you: a young herdsman, slim as a reed, "
              "made of light. It takes you a moment.{p}"
              "\"PALLAS?\"{p}"
              "\"Twenty years in your ear,\" she says, \"and you never once asked what I looked "
              "like.\" She grins. \"This is Ithaca, man of many turns. You're home.\"{p}"
              "The fog thins, as if somebody had told it to, and there it is: the hill, the "
              "olive trees, and at the top of the hill your house, every window lit. You can "
              "hear the music from here.{p}"
              "\"Don't go up as yourself,\" says PALLAS. \"There are a hundred and eight of "
              "them in your house, eating your herds and bidding for your wife, and every "
              "camera on this island works for them. Let me give you another face. And hide "
              "those gifts in the cave.\"")

BURNT = ("{p}\"Odysseus!\" The cry goes through the whole house. Penelope turns from the window, "
         "too late to see; but down in the porch one of the suitors' men, sleeping off the "
         "wine, lifts his head and listens. By morning they all know who the beggar is. They "
         "don't wait for any bow.")


def define(W):
    W.pic(pic_card())
    W.pic(cove("cove_pallas", True))
    W.pic(cove("cove", False))
    W.pic(pic_hut())
    W.pic(gate("gate", True))
    W.pic(gate("gate_dark", False))
    W.pic(hall("hall", True))
    W.pic(hall("hall_empty", False))
    W.pic(pic_bow())
    W.pic(pic_upper())
    W.pic(bedroom("bedroom", False))
    W.pic(bedroom("home", True))
    W.card("ithaca", INTRO)

    W.noun("deck", "cyberdeck", "slab")
    W.noun("me", "myself", "self", "odysseus", "name", "face", "rags")
    W.noun("nobody")
    W.noun("gifts", "chests", "chest", "gold", "treasure")
    W.noun("cave", "cliff")
    W.noun("island", "ithaca", "fog", "beach", "sea", "path", "hill", "stones")
    W.noun("eumaeus", "swineherd", "sysadmin")
    W.noun("dogs")
    W.noun("shed", "servers", "backups", "hut")
    W.noun("stew", "bread", "food")
    W.noun("brick", "cable", "power", "supply", "shelf")
    W.noun("telemachus", "son", "boy")
    W.noun("argos", "dog", "robot", "heap")
    W.noun("cameras", "camera", "gateposts", "gate")
    W.noun("house", "windows", "music")
    W.noun("suitors", "suitor", "bidders", "reps", "corporations", "guests", "eurymachus")
    W.noun("antinous")
    W.noun("irus", "beggar")
    W.noun("drones", "drone", "flies")
    W.noun("penelope", "wife", "her", "she", "queen", "lady")
    W.noun("eurycleia", "nurse", "maid", "woman", "mouth", "throat")
    W.noun("scar", "knee", "leg", "feet", "foot", "basin")
    W.noun("loom", "weave", "encryption", "haven", "vault", "migration", "deal")
    W.noun("bow", "machine", "computer", "wedge", "keyboard", "monitor", "screen")
    W.noun("axes", "axe", "relays", "relay", "rings", "boxes", "twelve")
    W.noun("bed", "tree", "olive", "trunk", "stump", "secret", "post")
    W.noun("tables", "table", "chair", "hall", "wine", "herds")
    W.noun("laertes", "father", "mother", "home")
    for w in ("is", "am", "its", "of", "for", "out", "him", "them", "his", "their", "back",
              "who", "what", "are", "you", "i", "be", "quiet", "still", "up", "down", "can",
              "cannot", "cant", "can't", "moved", "built", "made", "new", "another", "how"):
        if w.upper() not in W.words:
            W._word(w, 1, 5)

    W.verb("disguise", "change")
    W.verb("reveal", "unmask", "confess")
    W.verb("hide", "bury", "stash", "conceal")
    W.verb("beg")
    W.verb("string")
    W.verb("boot", "start", "switch")
    W.verb("shoot", "fire", "aim", "loose")
    W.verb("hush", "silence", "gag", "seize", "hold", "cover", "choke", "stop")
    W.verb("move", "shift", "carry")
    W.verb("hug", "embrace", "kiss")
    W.verb("sail", "depart", "row", "launch")
    W.verb("yes", "ok", "okay", "sure")

    cove_r = W.room(
        "cove", "A Cove in the Fog",
        "A small cove of grey stones, and fog so thick you can't see the top of the cliff. At "
        "the back of the beach is the dark mouth of a {hi}cave{lo}. A path climbs into the fog. "
        "The ship that brought you has gone without a sound.",
        "cove_pallas", {"u": "hut", "n": "hut"})
    hut = W.room(
        "hut", "Eumaeus's Hut",
        "A stone hut among the olive trees, halfway up the hill, and behind it a long shed "
        "humming with old servers: the island's backups, kept cool by the wind off the sea. "
        "Smoke from the chimney, a smell of stew. The path goes down to the cove and up to "
        "the house.",
        "hut", {"d": "cove", "s": "cove", "u": "gate", "n": "gate"})
    gate_r = W.room(
        "gate", "The Gate of Your House",
        "The road comes up to the gate of your own house. Every window is lit, and there's "
        "music. {hi}Cameras{lo} on the gateposts turn to look at you, see an old beggar, and "
        "turn away. By the gate is a heap of scrap and old boards. The hall is in through "
        "the gate; the path goes down the hill.",
        "gate", {"d": "hut", "s": "hut", "in": "hall", "n": "hall"})
    hall_r = W.room(
        "hall", "The Hall",
        "Your hall: your long tables, your fire, your wine. Twenty years of somebody else's "
        "smoke have blackened the beams. A stair goes up to the women's rooms; the gate is "
        "south.",
        "hall", {"s": "gate", "out": "gate", "u": "upper"})
    upper = W.room(
        "upper", "Penelope's Room",
        "A high room over the hall, lit by one lamp. By the window stands a {hi}loom{lo} of "
        "light: the haven's encryption, all its threads. Outside the sea is black and the moon "
        "is on it. The stair goes down; a door east leads to your old bedroom.",
        "upper", {"d": "hall", "e": "bedroom"})
    bed_r = W.room(
        "bedroom", "Your Bedroom",
        "The room you built yourself, before the war. Nobody has slept here in twenty years. "
        "Up through the floor, in the middle of the room, grows the trunk of an old "
        "{hi}olive{lo} tree, and its branches go out across the ceiling; the {hi}bed{lo} is "
        "built on its stump. The door is west.",
        "bedroom", {"w": "upper", "out": "upper"})

    # people and things (listed)
    W.obj("gifts", "gifts", "the Phaeacians' {hi}gifts{lo}, chests of chips and gold, piled on "
          "the stones", "Chests of gold and chips and fine cloth: the Phaeacians' parting gifts. "
          "More than you took from Troy.", loc=cove_r)
    W.obj("eumaeus", "eumaeus", "{hi}Eumaeus{lo}", "Eumaeus, who kept your backups and your "
          "pigs before the war, and still does. He's gone grey. He doesn't know you.", loc=hut)
    W.obj("brick", "brick", "a heavy black power {hi}brick{lo}",
          "A heavy black brick with a cable, wrapped in a clean rag: the power supply of your "
          "old machine. You know every scratch on it.", loc=hut, portable=True)
    W.obj("telemachus", "telemachus", "{hi}Telemachus{lo}, your son",
          "Twenty years old, tall, with your mother's eyes. He was a baby when you left. He's "
          "offering the beggar his own seat.")
    W.obj("tele_h", "telemachus", "{hi}Telemachus{lo}, at a side table, not looking at you",
          "Your son, keeping his face still, the way you told him.")
    W.obj("argos", "argos", "an old robot {hi}dog{lo} on the heap",
          "ARGOS: the guard dog you built before you went to Troy, the best thing you ever "
          "made. One leg gone, rust in every joint, his eye-light barely on. Nobody has oiled "
          "him in twenty years.", loc=gate_r)
    W.obj("suitors", "suitors", "a hundred and eight {hi}suitors{lo} at your tables, eating "
          "your herds", "The bidders: the reps of every corporation that wants Ithaca's data "
          "haven, in good suits, drinking your wine. They've been here three years, waiting for "
          "your wife to sign.", loc=hall_r)
    W.obj("drones", "drones", "their {hi}drones{lo}, hanging over the tables like flies",
          "Security drones, matte black, one to every suitor, humming over the tables.",
          loc=hall_r)
    W.obj("antinous", "antinous", "{hi}Antinous{lo}, with his feet on your chair",
          "The loudest of them, and the worst: the rep of the biggest bidder, young and "
          "handsome and very sure.", loc=hall_r)
    W.obj("irus", "irus", "{hi}Irus{lo}, the hall's beggar, squaring up to you",
          "A big soft beggar who runs errands for the suitors, and doesn't like competition.",
          loc=hall_r)
    W.obj("penelope", "penelope", "{hi}Penelope{lo}, at her loom",
          "Your wife. Twenty years older, and you'd know her anywhere. She doesn't know you.",
          loc=upper)
    W.obj("eurycleia", "eurycleia", "old {hi}Eurycleia{lo}, with a basin",
          "Your old nurse, who nursed you when you were born. She's tiny now, and bent.")
    W.obj("bow", "bow", "the {hi}bow{lo}: an old beige machine with a keyboard",
          "Your old machine: a beige wedge of a computer, older than Telemachus, with a "
          "keyboard and a socket at the back for its brick. You booted it every morning before "
          "the war.", portable=True)
    W.obj("axes", "axes", "the twelve {hi}axes{lo} in a line down the hall",
          "Twelve old relay boxes on stands, in a dead straight line down the hall, each with "
          "a ring of light. A signal has to go through all twelve rings to reach the haven.")
    W.obj("dead_drones", "drones", "dead {hi}drones{lo} all over the floor",
          "Dead drones, like flies in winter.")
    W.obj("penelope_h", "penelope", "{hi}Penelope{lo}, across the fire from you",
          "She sits across the fire from you, and looks at you, and says nothing.")
    W.obj("deck", "deck", "your {hi}deck{lo}",
          "Your deck: the only thing from Troy the sea didn't take. HORSE.EXE is still on it.",
          loc="carried", portable=True)
    sc = dict(scenery=True)
    W.obj("cave", "cave", "the cave", "A dry cave, deep enough to hide a treasure in.",
          loc=cove_r, **sc)
    W.obj("dogs", "dogs", "the dogs", "Two farm dogs, lean and loud.", loc=hut, **sc)
    W.obj("shed", "shed", "the shed", "Racks of old servers, patched and patched again: the "
                                     "island's backups, all of them, kept for twenty years.",
          loc=hut, **sc)
    W.obj("cameras", "cameras", "the cameras", "Each one turns, looks at you, and sees an old "
          "beggar.", loc=gate_r, **sc)
    W.obj("house", "house", "the house", "Your house. Every window lit, and somebody else's "
          "music.", loc=gate_r, **sc)
    W.obj("tables", "tables", "the tables", "Your tables, your wine, your herds.", loc=hall_r,
          **sc)
    W.obj("loom", "loom", "the loom", "Threads of light, thousands: the haven's encryption. "
          "Every day she migrates a little of it to the winning bidder, and every night she "
          "unpicks it again.", loc=upper, **sc)
    W.obj("bed", "bed", "the bed", "You built it yourself. The stump of the living olive tree "
          "is its corner post; you built the room round the tree, and cut the trunk at the "
          "height of a bed, and inlaid the frame with silver and gold. Nobody could move this "
          "bed without cutting down the tree. Nobody knows that but you, and Penelope, and "
          "one old maid.", loc=bed_r, **sc)

    R = W.rule

    # --- the cove: PALLAS, the face, the gifts
    for v in ("TURN", "hint", "talk", "disguise", "yes", "NOUN", "wear", "give", "say"):
        R(EP, v, when=[In(cove_r), NoFlag("met")], do=[Msg(APPEAR), Set("met")])
    for v, n1, n2 in (("talk", "pallas", None), ("disguise", None, None), ("yes", None, None),
                      ("NOUN", "me", None), ("wear", "me", None), ("give", "me", None),
                      ("say", "me", None), ("NOUN", "pallas", None)):
        R(EP, v, n1, n2, when=[In(cove_r), NoFlag("disguised")],
          do=[Msg("She touches your face. Your skin wrinkles, your hair goes thin and white, "
                  "your clothes go to rags, and your hands are an old man's hands. \"Every "
                  "camera on Ithaca will see an old beggar from the mainland,\" she says. \"So "
                  "will everyone else.\"{p}"
                  "\"Go to Eumaeus first, up the path: the old sysadmin who keeps your "
                  "backups. He's still yours. And your son will come to him.\" Then she's "
                  "gone, and there's only her voice in your ear, as always."),
              RoomPic(cove_r, "cove"), Set("disguised"), Score(5)])
    for v, n1, n2 in (("hide", "gifts", None), ("put", "gifts", None), ("hide", None, None),
                      ("take", "gifts", None), ("move", "gifts", None)):
        R(EP, v, n1, n2, when=[In(cove_r), Here("gifts")],
          do=[Msg("You carry the chests into the cave one by one, stack them in the dark at the "
                  "back, and roll a stone across. Twenty years of war: you've learned to hide "
                  "what you have."), Put("gifts", "nowhere"), Score(5)])
    for d in ("up", "north"):
        R(EP, "go", d, when=[In(cove_r), NoFlag("disguised")],
          do=[Msg("PALLAS: \"Not with that face. Every camera up there works for them.\"")])

    # --- the hut: Eumaeus, the brick, Telemachus
    R(EP, "TURN", when=[In(hut), NoFlag("met_e")],
      do=[Msg("{p}The dogs come for you, barking, and an old man runs out of the shed shouting "
              "at them and drives them off with a stick. {hi}Eumaeus{lo}. He's gone grey.{p}"
              "\"Come in, old man,\" he says to the beggar. \"Strangers and beggars come from "
              "Zeus. Eat first; you can tell me who you are after.\" He feeds you bread and hot "
              "stew at his table, and curses the men in the big house who eat his master's herds "
              "and drink his master's wine. \"My master's dead somewhere far away,\" he says. "
              "\"The dogs have had him, or the fish.\"{p}"
              "On the shelf above the table, wrapped in a clean rag, is a heavy black "
              "{hi}brick{lo} with a cable. \"His,\" says Eumaeus, seeing you look. \"The power "
              "brick of his old machine, the one they call the bow. They'd give a lot for it up "
              "at the house. They'll never have it.\""),
          Set("met_e")])
    R(EP, "TURN", when=[In(hut), Flag("met_e"), NoFlag("tele_in")], do=[Inc("tc")])
    R(EP, "TURN", when=[CntEq("tc", 2), NoFlag("tele_in")],
      do=[Msg("{p}The dogs don't bark this time. They run to the gate wagging, and a young man "
              "comes in: tall, twenty, with your mother's eyes. Eumaeus drops the bowl he's "
              "holding and kisses the boy's head and hands, weeping, as if he'd come back from "
              "the dead. {hi}Telemachus{lo}, your son, home from the mainland, where he went to "
              "look for news of his father.{p}"
              "He sends Eumaeus down to the house to tell his mother he's home safe. Eumaeus "
              "goes, and you're alone with your son, and he's giving the beggar his own seat."),
          Put("eumaeus", "nowhere"), Put("telemachus", hut), Set("tele_in")])
    for d in ("up", "north", "down", "south"):
        R(EP, "go", d, when=[In(hut), NoFlag("tele_in")],
          do=[Msg("\"Sit,\" says Eumaeus, and pushes the bowl at you. \"Nobody walks up that hill "
                  "on an empty stomach.\"")])
    R(EP, "take", "brick", when=[Here("eumaeus")],
      do=[Msg("Eumaeus puts a hand on it. \"Not that, old man. That's his.\"")])
    R(EP, "talk", "eumaeus", when=[Here("eumaeus")],
      do=[Msg("\"Three years they've been up there,\" he says. \"Bidding for the haven, and for "
              "her. Every day they eat another of his herds. If he ever came home...\" He spits "
              "in the fire.")])
    R(EP, "eat", when=[In(hut)], do=[Msg("Eumaeus's stew: the best thing you've eaten in "
                                         "twenty years.")])
    for v, n1, n2 in (("reveal", None, None), ("talk", "telemachus", None), ("talk", "-", None),
                      ("say", "me", None),
                      ("NOUN", "me", None), ("give", "scar", None), ("remove", "me", None),
                      ("give", "me", None), ("hug", "telemachus", None)):
        R(EP, v, n1, n2, when=[In(hut), Here("telemachus"), NoFlag("revealed")],
          do=[Msg("\"PALLAS,\" you say under your breath, \"give me my face back.\" And for a "
                  "moment she does: the rags are clothes, the old man is gone, and Telemachus "
                  "backs away from you, white. \"You're a god.\"{p}"
                  "\"No god. I'm your father.\"{p}"
                  "He doesn't believe it, and then he does, and he throws his arms round you, and "
                  "the two of you cry like birds whose nest has been robbed.{p}"
                  "Then you tell him what to do. \"Tonight, when they're drunk, take every drone "
                  "in that hall out of the house network, and keep the key yourself. Tell nobody "
                  "I'm home. Not Eumaeus. Not even your mother.\" He nods, and goes up to the "
                  "house ahead of you. The beggar's face comes back over yours like fog."),
              Put("telemachus", "nowhere"), Put("tele_h", hall_r), Set("revealed"), Score(10)])
    R(EP, "talk", "telemachus", when=[Here("tele_h")],
      do=[Msg("He keeps his eyes on his plate. Not here.")])

    # --- the gate: Argos
    R(EP, "TURN", when=[In(gate_r), NoFlag("argos")],
      do=[Msg("{p}When the old dog hears your step, his eye flickers. His tail servo whirs, "
              "once, twice, and his ears go back. Under that face, under twenty years, he "
              "knows your step.{p}"
              "You can't go to him: the cameras are watching. You turn your head and wipe your "
              "eye so nobody sees. When you look again his light has gone out. Twenty years he "
              "waited, and he saw you, and then he could stop."),
          RoomPic(gate_r, "gate_dark"), Set("argos")])
    for v in ("touch", "talk", "wake", "hug"):
        R(EP, v, "argos", do=[Msg("He's cold. His light is out.")])
    R(EP, "examine", "argos", when=[Flag("argos")],
      do=[Msg("ARGOS. You built him. He waited.")])

    # --- the hall: the suitors, Irus
    R(EP, "TURN", when=[In(hall_r), NoFlag("mocked")],
      do=[Msg("{p}\"Look, a beggar!\" Antinous takes his feet off your chair. \"Who let this one "
              "in? As if we hadn't enough mouths in here.\" He throws a footstool at you, and it "
              "catches you in the back. You stand there like a rock, and say nothing, and the "
              "suitors laugh.{p}"
              "Then a maid comes down the stair and speaks to you without looking at your rags. "
              "\"My lady Penelope will see the stranger who has news of her husband. Upstairs, "
              "when they've gone home to their boats.\""),
          Set("mocked")])
    R(EP, "attack", "irus", when=[Here("irus")],
      do=[Msg("You hit him once under the ear: not too hard, an old beggar mustn't hit too "
              "hard. He goes down like a sack. The suitors laugh till they cry, and Antinous "
              "throws you a sausage."), Put("irus", "nowhere"), Score(5)])
    R(EP, "talk", "irus", when=[Here("irus")],
      do=[Msg("\"Out of my doorway, grandad,\" he says, \"or I'll knock your teeth out.\"")])
    R(EP, "beg", when=[In(hall_r), NoFlag("tried")],
      do=[Msg("You go round the tables with your hand out. Some of them give you bread. "
              "Antinous gives you a kick.")])
    for v, n in (("talk", "suitors"), ("talk", "antinous")):
        R(EP, v, n, when=[Here("suitors")],
          do=[Msg("\"Who are you, then?\" says Antinous. \"Nobody,\" you say, and they laugh till "
                  "the wine comes out of their noses.")])

    # --- Penelope's room: the beggar's story, the scar
    R(EP, "talk", "penelope", when=[Here("penelope"), NoFlag("talked_p")],
      do=[Msg("She asks who you are. You tell her a long tale about Crete, and a war, and a "
              "shipwreck, and somewhere in the middle of it you meet Odysseus: and she weeps "
              "for him, sitting there in front of you.{p}"
              "\"He's near,\" you tell her. \"He'll be home before the moon is out.\"{p}"
              "\"Everybody says that.\" She looks at the loom. \"Three years I've kept them off. I "
              "told them I'd sign when the haven was migrated to the winner; I migrated it by "
              "day and unpicked it again by night. Then a maid told them. Now I have to choose. "
              "Tomorrow.\" She calls for old {hi}Eurycleia{lo} to wash the stranger's feet."),
          Put("eurycleia", upper), Set("talked_p"), Score(5)])
    R(EP, "TURN", when=[Flag("talked_p"), NoFlag("hushed")], do=[Inc("wash")])
    R(EP, "TURN", when=[CntEq("wash", 1)],
      do=[Msg("{p}The old woman kneels with a basin of warm water. You turn your chair away "
              "from the lamp, too late.")])
    R(EP, "TURN", when=[CntEq("wash", 2), NoFlag("hushed")],
      do=[Msg("{p}Her hand stops on your knee: on the {hi}scar{lo} the boar gave you on "
              "Parnassus when you were a boy. She knows it. The basin goes over; her eyes fill; "
              "she opens her mouth to cry your name to the whole house..."), Set("scar")])
    R(EP, "TURN", when=[CntEq("wash", 3), NoFlag("hushed")], do=[Die(BURNT)])
    for v, n1, n2 in (("hush", None, None), ("talk", "eurycleia", None), ("touch", "eurycleia", None),
                      ("attack", "eurycleia", None), ("take", None, None), ("say", None, None),
                      ("hug", "eurycleia", None)):
        R(EP, v, n1, n2, when=[In(upper), Flag("scar"), NoFlag("hushed")],
          do=[Msg("You get your hand over her mouth and pull her close. \"Nurse,\" you whisper, "
                  "\"do you want to kill me? Not a word. Not to anyone.\" She nods against your "
                  "hand, crying, and goes for fresh water."),
              Put("eurycleia", "nowhere"), Set("hushed"), Score(10)])
    R(EP, "TURN", when=[Flag("hushed"), NoFlag("contest")],
      do=[Msg("{p}Penelope has seen nothing: PALLAS turned her eyes to the window.{p}"
              "\"Tomorrow,\" she says, \"I'll bring down his old machine: the {hi}bow{lo}. He "
              "booted it every morning before the war, and sent a signal down the hall through "
              "twelve axes in a row, and never missed one. Whoever boots it and shoots through "
              "the twelve, I'll sign with him, and go.\"{p}"
              "\"Do it,\" you say. \"Odysseus will be here before any of them boots it.\"{p}"
              "She goes to bed and cries until PALLAS sends her to sleep. You go down and sleep "
              "in the porch, and lie awake, and in the morning the suitors are back."),
          Put("penelope", "nowhere"), Set("contest")])
    for d in ("down", "east"):
        R(EP, "go", d, when=[In(upper), Flag("talked_p"), NoFlag("hushed")],
          do=[Msg("\"Stay, stranger,\" says Penelope. \"Let her wash your feet.\"")])
    R(EP, "talk", "penelope", when=[Here("penelope")],
      do=[Msg("\"Tomorrow I have to choose,\" she says.")])
    R(EP, "hack", "loom", do=[Msg("Her work. Leave it to her.")])
    for v in ("move", "take"):
        R(EP, v, "bed", when=[In(bed_r)],
          do=[Msg("Nobody could move this bed without cutting down the tree. You know: you "
                  "built it.")])

    # --- the contest
    R(EP, "TURN", when=[In(hall_r), Flag("contest"), NoFlag("tried")],
      do=[Msg("{p}Penelope comes down the stair carrying the {hi}bow{lo}: your old machine, a "
              "beige wedge with a keyboard, older than Telemachus. Telemachus sets up twelve "
              "{hi}axes{lo} in a line down the hall: twelve old relay boxes, each with a ring of "
              "light.{p}"
              "One after another the suitors try. They shake it, they swipe it, they talk to it, "
              "they plug it into their own power, and it sits there dead. Nobody can even switch "
              "it on. \"Tomorrow,\" says Antinous at last. \"It's a holiday today. Nobody wins "
              "anything on a holiday.\""),
          Put("bow", hall_r), Put("axes", hall_r), Set("tried")])
    for v, n1, n2 in (("take", "bow", None), ("talk", "penelope", None), ("talk", None, "bow"),
                      ("talk", "bow", None),
                      ("beg", None, None)):
        R(EP, v, n1, n2, when=[In(hall_r), Flag("tried"), NoFlag("has_bow")], do=[Set("bow_go")])
    for v, n1, n2 in (("use", "bow", None), ("boot", "bow", None), ("boot", None, None),
                      ("turn", "bow", None), ("string", "bow", None), ("string", None, None),
                      ("hack", "bow", None), ("shoot", "axes", None), ("shoot", None, None),
                      ("hack", "brick", None), ("put", "brick", None), ("use", "brick", None),
                      ("push", "bow", None), ("hack", "axes", None)):
        R(EP, v, n1, n2, when=[In(hall_r), Flag("tried"), NoFlag("shot")], do=[Set("bow_go")])
    R(EP, "TURN", when=[Flag("bow_go"), NoFlag("has_bow")],
      do=[Msg("\"Let the old man try,\" you say.{p}"
              "The hall roars. \"You?\" says Antinous. \"Isn't it enough you eat with your "
              "betters?\" But Penelope says: \"Let him try. What harm?\" And Telemachus: "
              "\"Mother, go up to your room. The bow is my business.\" She looks at him, "
              "surprised, and goes. Eumaeus carries the old machine down the hall through the "
              "jeering and puts it in your hands."),
          Put("bow", "carried"), Put("penelope", "nowhere"), Clr("bow_go"), Set("has_bow"),
          Score(5)])
    R(EP, "TURN", when=[Flag("bow_go"), NoFlag("strung"), NotCarry("brick")],
      do=[Msg("You turn it over in your hands. The socket at the back is empty: it has no power "
              "at all. It needs its own brick, and the brick is on Eumaeus's shelf."),
          Clr("bow_go")])
    R(EP, "TURN", when=[Flag("bow_go"), NoFlag("strung")],
      do=[Msg("As easily as a musician strings a lyre, you take the brick out of your rags, plug "
              "it into the back of the old machine and the cable into the wall. The suitors stop "
              "laughing."), Put("brick", "nowhere"), Clr("bow_go"), Set("strung"), Score(5)])
    R(EP, "TURN", when=[Flag("bow_go"), NoFlag("booted")],
      do=[Msg("You find the switch, on the side, where it always was, and flick it. The screen "
              "comes up blue, with a light blue border, and in letters as old as your marriage: "
              "{hi}READY.{lo}{p}"
              "In the hall, a hundred and eight men go quiet."),
          ShowPic("bow"), Clr("bow_go"), Set("booted"), Score(5)])
    R(EP, "TURN", when=[Flag("bow_go"), NoFlag("shot")],
      do=[Msg("You type one line, without looking, the way you did every morning before the "
              "war, and press RETURN. Down the hall the twelve axes light up one after another, "
              "ring after ring, as the signal goes through every one of them and out the far "
              "end into the haven. Not one missed.{p}"
              "Telemachus is beside you, and his hand is on the drone key at his belt. \"That's "
              "the game over,\" you say. \"Now for another target.\""),
          Clr("bow_go"), Set("shot"), Score(10)])
    for v, n1, n2 in (("shoot", None, None), ("attack", None, None), ("use", "bow", None),
                      ("hack", "suitors", None), ("reveal", None, None), ("say", "me", None),
                      ("NOUN", "me", None), ("hack", "antinous", None), ("boot", None, None),
                      ("hack", None, None)):
        R(EP, v, n1, n2, when=[In(hall_r), Flag("shot"), NoFlag("battle")], do=[Set("fight_it")])
    R(EP, "TURN", when=[Flag("fight_it"), NoFlag("revealed")],
      do=[Die("Your first shot goes through Antinous's implant, and he drops his cup. Then a "
              "hundred and seven men call their drones, and the drones answer. You never told "
              "your son. Nobody took them out of the house network.")])
    R(EP, "TURN", when=[Flag("fight_it"), NoFlag("battle")],
      do=[Msg("Antinous is lifting a cup of your wine. Your first shot goes through the implant "
              "behind his ear, and he never finishes the drink.{p}"
              "The rest jump up and call their drones: dead, every one, dropping onto the tables "
              "like flies in winter. Telemachus took them out of the house network last night. "
              "\"Who {hi}are{lo} you?\" screams Eurymachus.{p}"
              "\"PALLAS,\" you say, \"my face.\" And she gives it back. \"You thought I'd never "
              "come home from Troy. You ate my herds and bid for my wife while I was alive.\"{p}"
              "Then you take it all back. The bow's master key runs through the haven like fire "
              "through straw: every bid void, every account they ever opened on your island "
              "closed, every name they ever signed with on any machine of yours, deleted. "
              "\"You wanted the haven,\" you say. \"Have it. As nobody.\"{p}"
              "They run for their boats, a hundred and seven nobodies, and the cameras on the "
              "gateposts don't know a single one of them."),
          Put("suitors", "nowhere"), Put("drones", "nowhere"), Put("antinous", "nowhere"),
          Put("irus", "nowhere"), Put("dead_drones", hall_r), RoomPic(hall_r, "hall_empty"),
          ShowPic("hall_empty"), Clr("fight_it"), Set("battle"), Score(10)])
    R(EP, "TURN", when=[Flag("shot"), NoFlag("battle")], do=[Inc("fight")])
    R(EP, "TURN", when=[CntEq("fight", 2), NoFlag("battle")],
      do=[Msg("{p}Eurymachus is on his feet, shouting: \"Friends! At him! All together!\" Knives "
              "are coming out all down the hall.")])
    R(EP, "TURN", when=[CntEq("fight", 3), NoFlag("battle")],
      do=[Die("They come at you all at once, a hundred and eight of them, and an old machine "
              "you don't use is just an old machine.")])
    R(EP, "attack", when=[In(hall_r), NoFlag("shot")],
      do=[Msg("PALLAS: \"Not yet. A hundred and eight of them, and their drones. Wait for the "
              "bow.\"")])

    # --- the last test: the bed
    R(EP, "TURN", when=[Flag("battle"), NoFlag("bed_test")], do=[Inc("after")])
    R(EP, "TURN", when=[CntEq("after", 2), NoFlag("bed_test")],
      do=[Msg("{p}Eurycleia has run upstairs, laughing like a girl, to tell her. Penelope comes "
              "down the stair slowly and sits across the fire from you, and looks at you for a "
              "long time, and says nothing.{p}"
              "\"Mother,\" says Telemachus, \"how can you be so hard?\"{p}"
              "\"If he's Odysseus,\" she says, \"we'll know each other. There are things between "
              "us that nobody else knows.\" Then, not taking her eyes off you: \"Eurycleia. Move "
              "the {hi}bed{lo} out of our bedroom for him, the one he built himself, and make it "
              "up with fleeces. He can sleep in the hall.\""),
          Put("penelope_h", hall_r), Set("bed_test")])
    for v, n1, n2 in (("say", "bed", None), ("NOUN", "bed", None), ("talk", "penelope", "bed"),
                      ("move", "bed", None), ("talk", "bed", None), ("examine", "bed", None),
                      ("talk", "eurycleia", "bed"), ("take", "bed", None), ("give", "bed", None),
                      ("NOUN", "nobody", None), ("say", "nobody", None)):
        R(EP, v, n1, n2, when=[In(hall_r), Flag("bed_test")], do=[Set("bed_it")])
    R(EP, "talk", "penelope", when=[Here("penelope_h")],
      do=[Msg("She waits. Things between you that nobody else knows.")])
    for v in ("hug", "touch"):
        R(EP, v, "penelope", when=[Here("penelope_h")],
          do=[Msg("She draws back. \"Not yet.\"")])
    R(EP, "TURN", when=[Flag("bed_it")],
      do=[Msg("\"Who's moved my bed?\" you say, and your voice cracks like a boy's. \"Nobody "
              "could move that bed. I built it myself, round the trunk of an olive tree that "
              "grew in the yard. I built the room round the tree, and cut the trunk at the "
              "height of a bed, and made the bed on it, and inlaid it with silver and gold. "
              "Nobody knows that but you and me and one old maid. Unless somebody's cut down the "
              "tree.\"{p}"
              "Her knees go. She runs to you and puts her arms round your neck and kisses your "
              "face. \"Don't be angry with me,\" she says. \"For twenty years I've been afraid "
              "some clever man would come and tell me he was you, and I'd believe him.\"{p}"
              "And you hold her the way a man who's been in the sea a long time holds the "
              "land."),
          Msg("{p}PALLAS, somewhere in the dark, holds back the dawn, so that the night is long "
              "enough.{p}"
              "Some day, when your people are happy, you'll take your old deck and walk inland, "
              "until somebody asks you what that old box is. But not tonight."),
          ShowPic("home"), Score(10),
          Win("{p}{hi}End of Episode VI. End of NOBODY.{lo} Thank you for playing.")])

    # --- the rest
    R(EP, "sail", do=[Msg("Not now. You've only just got home.")])
    R(EP, "listen", when=[In(hall_r), NoFlag("battle")],
      do=[Msg("Laughing, and somebody else's music, and your wine going down.")])
    R(EP, "listen", do=[Msg("The sea, and the wind in the olive trees.")])
    R(EP, "smell", do=[Msg("Thyme, and salt, and smoke. Home.")])
    R(EP, "wait", do=[Msg("Time passes.")])
    R(EP, "sleep", do=[Msg("Not yet.")])

    # --- PALLAS
    R(EP, "talk", "pallas",
      do=[Msg("PALLAS, in your ear: \"Twenty years I've been waiting to see this. Go on.\"")])
    hints = [
        ([In(cove_r), NoFlag("disguised")], "Let me give you another face. Just ask me."),
        ([In(cove_r), Here("gifts")], "Hide the gifts in the cave. Then up the path."),
        ([In(cove_r)], "Up the path. Eumaeus."),
        ([In(hut), NoFlag("tele_in")], "Eat. Wait. Somebody's coming."),
        ([In(hut), Here("telemachus")], "He's your son. Tell him who you are."),
        ([In(hut), Flag("tried"), Here("brick")], "The brick."),
        ([In(hut)], "Up to the house."),
        ([Flag("scar"), NoFlag("hushed")], "Stop her mouth! Now!"),
        ([In(upper), Here("penelope"), NoFlag("talked_p")], "Talk to her. As the beggar."),
        ([In(upper), Flag("talked_p"), NoFlag("hushed")], "Sit still. Let her wash your feet."),
        ([In(upper)], "Down to the hall."),
        ([In(bed_r)], "You built it. Remember how."),
        ([In(hall_r), Flag("bed_test")], "The one thing the Sirens didn't know. Your bed. Could "
                                         "anybody move it?"),
        ([In(hall_r), Flag("battle")], "Wait. She's coming down."),
        ([In(hall_r), NoFlag("revealed")], "Not yet. Your son first: he'll come to Eumaeus's "
                                           "hut."),
        ([In(hall_r), NoFlag("contest")], "Upstairs. Penelope wants to see the beggar."),
        ([In(hall_r), NoFlag("has_bow")], "Ask for the bow."),
        ([In(hall_r), NoFlag("strung"), NotCarry("brick")], "It has no power. Eumaeus's brick."),
        ([In(hall_r), NoFlag("strung")], "String it: the brick, into the back."),
        ([In(hall_r), NoFlag("booted")], "Switch it on. You know where the switch is."),
        ([In(hall_r), NoFlag("shot")], "Through the twelve axes. Shoot."),
        ([In(hall_r)], "Now! Antinous first."),
        ([Flag("tried"), NotCarry("brick"), NoFlag("strung")], "Eumaeus's brick. At the hut."),
        ([], "Your house. Up the hill."),
    ]
    for cond, text in hints:
        R(EP, "hint", when=cond, do=[Msg("PALLAS, in your ear: \"" + text + "\"")])
