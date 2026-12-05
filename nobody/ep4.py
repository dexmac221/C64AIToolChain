"""NOBODY - Episode IV: Circe.

Aiaia is a whole island under glass. Eurylochus took twenty men up to the
glasshouse in the middle of it, and came back alone: the woman who lives
there gave them a drink, touched them with a silver wand, and they went
down on their hands and knees. Now they live in her sty.

- Eurylochus gives you his machete; the path has grown over in the night.
- A courier with wings on his shoes gives you MOLY, a firmware filter for
  the jack behind your ear, and tells you what to do.
- Drink her cup. When the wand fails, go for her with the blade. Before you
  trust her, make her swear.
- Ask for your men. Stay a year. Then ask her the way home: it runs through
  the Archive, where Tiresias is kept.
- On the morning you leave, Elpenor falls from the roof.
"""
import math
import random

from art import ellipse, dots, neon_text, text_width
from nb import (Pic, BLACK, BLUE, GREEN, LGREEN, WHITE, LGREY, ORANGE, BROWN, PINK, PURPLE,
                In, Here, Carry, NotCarry, Flag, NoFlag, CntEq,
                Msg, Goto, Put, Set, Inc, Score, Die, Win, ShowPic, RoomPic)

EP = 4
SX = 0.62                       # fat pixels: x scale for anything round


# ------------------------------------------------------------- drawing

def water(p, y0, y1, pen, seed, n=4, x0=0, x1=159):
    rnd = random.Random(seed)
    for y in range(y0, y1, 4):
        for _ in range(n):
            x = rnd.randint(x0, x1 - 6)
            p.seg(x, y, x + rnd.randint(2, 8), y, pen=pen)


def dome(p, cx, by, rx, ry, pen, ribs=6, rings=(0.45, 0.75), glow=None):
    """A glass dome: its outline, meridian ribs and a few rings."""
    out = ellipse(cx, by, rx, ry, 20, math.pi, 2 * math.pi)
    if glow:
        p.glow(out, core=glow, halo=pen)
    else:
        p.poly(out, pen=pen)
    for k in range(1, ribs):
        f = math.cos(math.pi * k / ribs)
        p.poly([(cx + rx * f * math.cos(a), by - ry * math.sin(a))
                for a in [math.pi / 2 * i / 8 for i in range(9)]], pen=pen)
    for r in rings:
        y = by - ry * r
        w = rx * math.sqrt(1 - r * r)
        p.seg(cx - w, y, cx + w, y, pen=pen)
    p.seg(cx - rx, by, cx + rx, by, pen=pen)


def fern(p, x, y, h, pen, n=7, span=14, seed=1):
    """A tree fern: a trunk, then fronds drooping from the top."""
    rnd = random.Random(seed)
    p.poly([(x, y), (x + rnd.uniform(-2, 2), y - h * 0.5), (x, y - h)], pen=pen)
    for i in range(n):
        a = math.pi * (0.1 + 0.8 * i / (n - 1))
        pts = []
        for t in range(6):
            u = t / 5
            pts.append((x - math.cos(a) * span * u * SX * 1.4,
                        y - h - math.sin(a) * span * 0.7 * u + span * 0.6 * u * u))
        p.poly(pts, pen=pen)


def swine(p, x, y, s, mask=2, body=3, facing=1):
    """A man on his hands and knees in a snouted feeding mask."""
    hx = x + facing * 10 * s
    p.seg(x - facing * 8 * s, y, hx - facing * 3 * s, y - 1 * s, pen=body)          # back
    p.poly(ellipse(hx, y + 1 * s, 3 * s * SX * 1.3, 3 * s, 8), pen=body)            # head
    p.rect(hx + facing * 2 * s, y + 1 * s, hx + facing * 5 * s, y + 4 * s, pen=mask)  # snout
    for lx in (x - facing * 8 * s, hx - facing * 4 * s):                              # limbs
        p.seg(lx, y, lx - facing * 1 * s, y + 9 * s, pen=body)
        p.seg(lx + facing * 2 * s, y, lx + facing * 2 * s, y + 9 * s, pen=body)


# ------------------------------------------------------------- pictures

def pic_card():
    p = Pic("aiaia").pal(BLACK, GREEN, LGREEN, WHITE)
    dots(p, 34, 0, 0, 159, 96, pen=1, seed=4)
    dots(p, 8, 0, 0, 159, 80, pen=3, seed=9)
    x0 = (160 - text_width("IV", 4, 2)) // 2
    neon_text(p, "IV", x0, 6, 4, 4, 2, core=3, halo=1)
    # the island: hills and forest all under one green dome
    p.poly([(6, 150), (20, 140), (40, 136), (60, 128), (80, 126), (104, 130), (126, 138),
            (146, 144), (154, 150)], pen=1)
    dome(p, 80, 150, 66, 82, 1, ribs=8, rings=(0.3, 0.55, 0.78), glow=2)
    for x, h, sd in ((40, 30, 1), (64, 40, 2), (98, 36, 3), (120, 24, 4)):
        fern(p, x, 146, h, 1, n=6, span=12, seed=sd)
    # the glasshouse in the middle, lit, and its thread of smoke
    dome(p, 80, 128, 12, 12, 3, ribs=4, rings=(0.5,))
    p.poly([(80 + 3 * math.sin(y / 6.0), y) for y in range(114, 60, -3)], pen=3)
    p.seg(0, 150, 159, 150, pen=1)
    water(p, 154, 200, 1, 5, n=3)
    rnd = random.Random(8)
    for y in range(154, 200, 3):
        spread = 30 + (y - 154) * 0.4
        x = rnd.uniform(80 - spread, 80 + spread - 6)
        p.seg(x, y, x + rnd.randint(2, 6), y, pen=2)
    return p


def pic_shore():
    p = Pic("shore").pal(BLACK, BLUE, GREEN, LGREY)
    # the dome over the trees, far off, and its smoke
    dome(p, 104, 92, 56, 58, 2, ribs=7, rings=(0.4, 0.7))
    for x in range(48, 160, 9):
        fern(p, x, 92, 10 + (x * 7) % 9, 2, n=5, span=8, seed=x)
    p.poly([(104 + 2 * math.sin(y / 5.0), y) for y in range(34, 6, -3)], pen=3)
    # the sea on the left, the beach
    p.seg(0, 96, 159, 96, pen=1)
    water(p, 100, 132, 1, 3, n=2, x0=0, x1=60)
    p.poly([(0, 134), (30, 130), (60, 122), (90, 112), (159, 104)], pen=1)
    # the ship hauled up, bow to the land
    p.poly([(4, 170), (14, 150), (76, 146), (98, 132), (92, 152), (84, 168), (4, 170)], pen=3)
    p.seg(14, 150, 84, 152, pen=3)
    p.seg(46, 147, 46, 104, pen=3).seg(46, 108, 70, 140, pen=1)
    for x in range(20, 80, 10):
        p.plot(x, 160, pen=1)
    # men sitting in its shadow
    for x in (22, 34, 48, 62):
        p.poly(ellipse(x, 176, 2.5, 3, 8), pen=3)
        p.poly([(x - 4, 188), (x, 180), (x + 4, 188)], pen=3)
    # Eurylochus, apart, hugging his knees
    p.poly(ellipse(128, 150, 4 * SX * 1.3, 4, 10), pen=3)
    p.poly([(128, 154), (124, 172), (134, 174)], pen=3)
    p.poly([(127, 158), (136, 162), (138, 156), (134, 174)], pen=3)
    p.seg(118, 164, 146, 158, pen=1)
    rnd = random.Random(6)
    for _ in range(40):
        p.plot(rnd.randint(0, 159), rnd.randint(178, 199), pen=1)
    return p


def wood(name, hermes, vines):
    p = Pic(name).pal(BLACK, GREEN, LGREEN, WHITE)
    # glass ribs high above
    for x in (-40, 40, 120, 200):
        p.poly(ellipse(x, 60, 70, 60, 12, math.pi, 2 * math.pi), pen=1)
    p.seg(0, 8, 159, 8, pen=1)
    # tree ferns either side, the path going north between them
    for x, y, h, sd in ((14, 150, 70, 1), (36, 120, 46, 2), (126, 124, 50, 3), (148, 156, 80, 4),
                        (56, 104, 26, 5), (104, 104, 28, 6)):
        fern(p, x, y, h, 2, n=7, span=18 if h > 40 else 12, seed=sd)
    p.seg(64, 199, 76, 100, pen=1).seg(96, 199, 84, 100, pen=1)
    rnd = random.Random(3)
    for _ in range(18):
        y = rnd.randint(110, 196)
        t = (y - 100) / 99
        x = rnd.uniform(76 - 12 * t, 84 + 12 * t)
        p.plot(x, y, pen=1)
    if vines:
        # a wall of thorned vines across the path
        rnd = random.Random(11)
        for k in range(7):
            y0 = 108 + k * 6
            pts = [(40 + i * 10, y0 + 6 * math.sin(i * 1.3 + k)) for i in range(9)]
            p.poly(pts, pen=2)
            for x, y in pts[1:-1]:
                p.plot(x + rnd.randint(-2, 2), y - 2, pen=3)
    else:
        # the vines slashed back to either side
        for side in (-1, 1):
            for k in range(5):
                x0 = 80 + side * 26
                p.poly([(x0 + side * i * 4, 110 + k * 8 + 4 * math.sin(i + k)) for i in range(6)],
                       pen=2)
    if hermes:
        # the courier: slim, a bag, wings on his shoes, holding out a chip
        x, y = 96, 150
        p.poly(ellipse(x, y - 34, 4 * SX * 1.3, 4, 10), pen=3)
        p.poly([(x, y - 30), (x - 1, y - 14)], pen=3)
        p.poly([(x - 1, y - 14), (x - 6, y - 2), (x - 8, y + 8)], pen=3)
        p.poly([(x - 1, y - 14), (x + 4, y - 2), (x + 6, y + 8)], pen=3)
        p.poly([(x, y - 26), (x - 10, y - 20), (x - 18, y - 22)], pen=3)
        p.rect(x - 21, y - 24, x - 18, y - 21, pen=0).poly(
            [(x - 21, y - 24), (x - 18, y - 24), (x - 18, y - 21), (x - 21, y - 21)], pen=3, closed=True)
        p.poly([(x, y - 26), (x + 6, y - 18), (x + 8, y - 12)], pen=3)
        p.poly([(x + 6, y - 22), (x + 12, y - 12), (x + 4, y - 8)], pen=2)
        for fx in (x - 8, x + 6):
            p.poly([(fx, y + 6), (fx - 5, y + 1), (fx - 3, y + 6), (fx - 7, y + 4)], pen=3)
    return p


def beast(p, x, y, s, lion, pen=2, collar=3):
    """A lion or a wolf lying on the lawn, head up, facing right."""
    p.rect(x - 23 * s, y - 16 * s, x + 24 * s, y + 1, pen=0)
    p.poly(ellipse(x, y, 13 * s, 8 * s, 14, math.pi, 2 * math.pi), pen=pen)
    p.poly(ellipse(x - 2 * s, y - 2 * s, 7 * s, 4 * s, 10, math.pi * 1.1, math.pi * 1.9), pen=pen)
    p.seg(x - 13 * s, y, x + 13 * s, y, pen=pen)
    p.poly([(x - 13 * s, y - 2 * s), (x - 19 * s, y - 6 * s), (x - 23 * s, y - 2 * s)], pen=pen)
    p.seg(x + 8 * s, y, x + 22 * s, y, pen=pen)
    hx, hy = x + 15 * s, y - 10 * s
    p.seg(x + 10 * s, y - 6 * s, hx - 2 * s, hy + 3 * s, pen=pen)
    if lion:
        p.poly(ellipse(hx, hy, 7 * s * SX * 1.3, 7 * s, 12), pen=pen)
        p.poly(ellipse(hx + 1 * s, hy, 3.5 * s * SX * 1.3, 3.5 * s, 10), pen=pen)
    else:
        p.poly([(hx - 3 * s, hy + 3 * s), (hx - 3 * s, hy - 3 * s), (hx - 1 * s, hy - 7 * s),
                (hx + 1 * s, hy - 3 * s), (hx + 4 * s, hy - 2 * s), (hx + 9 * s, hy + 1 * s),
                (hx + 3 * s, hy + 3 * s), (hx - 3 * s, hy + 3 * s)], pen=pen)
    p.plot(hx + 1 * s, hy - 1 * s, pen=collar)
    p.seg(hx - 4 * s, hy + 4 * s, hx - 2 * s, hy + 6 * s, pen=collar)


def pic_garden():
    p = Pic("garden").pal(BLACK, GREEN, ORANGE, LGREEN)
    # the glasshouse: a great dome on a long hall, doors open
    p.poly([(14, 120), (14, 92), (146, 92), (146, 120)], pen=3)
    for x in range(14, 147, 12):
        p.seg(x, 92, x, 120, pen=1)
    dome(p, 80, 92, 40, 52, 3, ribs=6, rings=(0.35, 0.7))
    p.seg(80, 40, 80, 32, pen=3)
    p.rect(70, 100, 90, 120, pen=0)
    p.poly([(70, 120), (70, 100), (90, 100), (90, 120)], pen=3)
    p.rect(73, 103, 87, 120, pen=1, dither=True)
    # the lawn
    p.seg(0, 120, 159, 120, pen=1)
    for y in (130, 144, 162, 184):
        p.seg(0, y, 159, y, pen=1)
    # lions and wolves lying about, collars blinking
    for x, y, s, lion in ((34, 142, 1.0, True), (120, 146, 0.9, False), (48, 180, 1.4, False),
                          (116, 188, 1.5, True)):
        beast(p, x, y, s, lion)
    # the sty fence to the east
    for x in range(132, 160, 5):
        p.seg(x, 104, x, 120, pen=1)
    p.seg(130, 108, 159, 108, pen=1).seg(130, 116, 159, 116, pen=1)
    return p


def sty(name, men):
    p = Pic(name).pal(BLACK, BROWN, PINK, LGREY)
    # the back wall of the glasshouse, the fence, the trough
    p.seg(0, 70, 159, 70, pen=1)
    for x in range(0, 160, 16):
        p.seg(x, 20, x, 70, pen=1)
    for x in range(4, 160, 8):
        p.seg(x, 74, x, 104, pen=3)
    p.seg(0, 78, 159, 78, pen=3).seg(0, 100, 159, 100, pen=3)
    if not men:
        p.rect(64, 76, 94, 104, pen=0)
        p.poly([(94, 104), (94, 76), (112, 70), (112, 98)], pen=3, closed=True)
    p.poly([(10, 136), (150, 136), (144, 148), (16, 148)], pen=1, closed=True)
    p.seg(16, 140, 144, 140, pen=1)
    rnd = random.Random(5)
    for _ in range(50):
        x, y = rnd.randint(0, 158), rnd.randint(150, 199)
        p.seg(x, y, x + rnd.randint(1, 4), y, pen=1)
    if men:
        for x, y, s, f in ((22, 120, 1.0, 1), (52, 122, 1.0, 1), (84, 120, 1.0, -1),
                           (118, 122, 1.0, -1), (36, 160, 1.4, 1), (128, 164, 1.4, -1)):
            swine(p, x, y, s, facing=f)
        # Elpenor, the smallest, looking at you
        x, y = 80, 172
        p.poly(ellipse(x, y, 5 * SX * 1.3, 5, 10), pen=3)
        p.rect(x - 3, y + 2, x + 3, y + 6, pen=2)
        p.plot(x - 2, y - 1, pen=3).plot(x + 2, y - 1, pen=3)
        p.seg(x - 6, y + 4, x - 10, y + 18, pen=3).seg(x + 6, y + 4, x + 10, y + 18, pen=3)
    return p


def pic_hall():
    p = Pic("glasshouse").pal(BLACK, PURPLE, LGREEN, WHITE)
    # the glass vault
    for x in (-20, 50, 110, 180):
        p.poly(ellipse(x, 90, 60, 86, 14, math.pi, 2 * math.pi), pen=1)
    p.seg(0, 150, 159, 150, pen=1)
    for x, y, h, sd in ((8, 170, 90, 1), (150, 176, 96, 2)):
        fern(p, x, y, h, 1, n=8, span=20, seed=sd)
    # the loom of light, floor to roof
    p.seg(70, 6, 70, 150, pen=3).seg(132, 6, 132, 150, pen=3)
    p.seg(70, 10, 132, 10, pen=3).seg(70, 146, 132, 146, pen=3)
    for x in range(74, 130, 4):
        p.seg(x, 12, x, 144, pen=2)
    for y in range(40, 120, 7):
        w = 10 + (y * 13) % 30
        p.seg(101 - w, y, 101 + w, y, pen=1)
    # Circe at it, in profile: long hair, an arm in the threads, the wand at her belt
    x, y = 48, 96
    p.poly(ellipse(x, y, 6 * SX * 1.3, 6, 12), pen=3)
    p.poly([(x + 5, y - 1), (x + 8, y + 2), (x + 5, y + 3)], pen=3)
    for k in range(4):
        p.poly([(x - 2 - k * 2, y - 5), (x - 8 - k * 2, y + 10), (x - 9 - k * 2, y + 30),
                (x - 7 - k * 2, y + 46)], pen=3 if k % 2 == 0 else 1)
    p.poly([(x - 1, y + 6), (x - 4, y + 30), (x - 2, y + 48)], pen=3)
    p.poly([(x - 2, y + 48), (x + 18, y + 48), (x + 20, y + 66)], pen=3)
    p.poly([(x, y + 14), (x + 12, y + 22), (x + 26, y + 16)], pen=3)
    p.seg(x - 5, y + 32, x + 4, y + 40, pen=3).plot(x + 5, y + 41, pen=2)
    # her stool, and the silver chair waiting beside her
    p.seg(x - 8, y + 50, x + 14, y + 50, pen=1).seg(x - 6, y + 50, x - 6, 150, pen=1).seg(
        x + 12, y + 50, x + 12, 150, pen=1)
    p.poly([(10, 150), (10, 112), (14, 104), (24, 104), (26, 128), (30, 128), (30, 150)], pen=3)
    for yy in range(110, 148, 6):
        p.plot(12, yy, pen=2)
    p.poly([(56, 130), (62, 130), (61, 138), (57, 138), (56, 130)], pen=2)
    return p


# ---------------------------------------------------------------- world

INTRO = ("Name or no name, the Cyclops had a father, and the father had the sea. For a month "
         "the sea did what Poseidon wanted: twice you saw the lights of Ithaca, and twice the "
         "weather turned you round. At Telepylos the giants of the harbour sank everything "
         "else that floated, and you got out with one ship and half your men.{p}"
         "Then Aiaia: a whole island under glass, forest and hills and all, green and warm and "
         "humming.{p}"
         "Yesterday Eurylochus took twenty men up through the trees towards a thread of smoke. "
         "This morning he came back alone, running, white to the lips.")

SWINE = ("She taps your shoulder with the wand. \"There,\" she says. \"Now go and lie in the "
         "sty with your friends.\"{p}"
         "Something writes itself into the back of your head, fast and warm and kind, and "
         "your knees fold, and the floor comes up, and it's easier down here, so much easier. "
         "The last thing you think with words is that the courier told you what to do. Then "
         "she slips a mask over your face, and you go out to the sty, and it's lovely, and "
         "you know.")


def define(W):
    for f in (pic_card, pic_shore, pic_garden, pic_hall):
        W.pic(f())
    W.pic(wood("wood_hermes", True, True))
    W.pic(wood("wood", False, True))
    W.pic(wood("wood_cut", False, False))
    W.pic(sty("sty", True))
    W.pic(sty("sty_empty", False))
    W.card("aiaia", INTRO)

    # what this chapter shares with the others
    W.noun("deck", "cyberdeck", "slab")
    W.noun("respirator", "mask", "filter")
    W.noun("ship", "hull", "boat")
    W.noun("eurylochus")
    W.noun("men", "crew", "companions", "friends", "polites", "perimedes", "pigs", "swine",
           "masks", "snouts")
    W.noun("elpenor")
    W.noun("machete", "blade", "knife", "sword", "cutlass")
    W.noun("moly", "chip")
    W.noun("socket", "neck", "ear", "port", "implant")
    W.noun("vines", "vine", "bramble", "thorns", "briars")
    W.noun("dome", "glass", "roof", "ribs", "panes", "sky")
    W.noun("trees", "ferns", "fern", "forest", "wood", "plants", "jungle", "path")
    W.noun("courier", "hermes", "boy", "bike", "shoes", "wings")
    W.noun("animals", "wolves", "wolf", "lions", "lion", "dogs", "dog", "cats", "beasts",
           "collars")
    W.noun("sty", "pen", "fence", "gate", "trough", "mud")
    W.noun("glasshouse", "house", "palace", "hall", "doors", "door")
    W.noun("circe", "woman", "her", "witch", "biohacker", "lady", "she")
    W.noun("loom", "threads", "thread", "weaving")
    W.noun("cup", "potion", "goblet", "kykeon")
    W.noun("wand", "stylus", "needle", "rod")
    W.noun("chair", "throne", "seat", "stool")
    W.noun("oath", "promise")
    W.noun("home", "ithaca", "penelope", "way")
    W.noun("archive", "tiresias", "underworld", "dead")
    W.noun("song", "singing", "music")
    W.noun("smoke", "island", "aiaia", "sand", "beach", "sea")
    for w in ("is", "am", "me", "its", "of", "for", "out", "him", "them"):
        if w.upper() not in W.words:
            W._word(w, 1, 5)

    W.verb("cut", "chop", "slash", "clear", "prune", "trim")
    W.verb("swear", "make", "vow", "bind")
    W.verb("free", "release", "rescue", "cure", "heal", "unmask", "change")
    W.verb("follow")
    W.verb("sail", "depart", "row", "launch")
    W.verb("attack", "draw", "threaten", "brandish", "rush", "charge", "stab")
    W.verb("touch", "pet", "stroke", "pat")
    W.verb("put", "install", "slot", "fit")
    W.verb("sing")

    shore = W.room(
        "shore", "The Green Shore",
        "Your ship lies hauled up on a beach of white sand, and the men you have left sit in "
        "its shadow, not talking. Inland the whole island is under glass, forest and hills "
        "and all: a green dome that sweats in the sun. A thread of smoke rises from somewhere "
        "in the middle of it. {hi}Eurylochus{lo} sits apart, hugging his knees. A path "
        "leads north into the trees.",
        "shore", {"n": "wood"})
    wood_r = W.room(
        "wood", "The Glass Wood",
        "A forest under glass: tree ferns and strangler figs, green light, the hum of pumps "
        "somewhere high above the leaves. Glass ribs arch over everything. The path runs north "
        "towards the smoke, and south to the shore.",
        "wood_hermes", {"s": "shore", "n": "garden"})
    garden = W.room(
        "garden", "Circe's Garden",
        "Lawns under glass, warm as a bath. {hi}Wolves{lo} and {hi}lions{lo} lie about on "
        "the grass with green collars blinking, and when they see you they get up and come to "
        "you wagging, like dogs when their master comes home. North, the doors of a great "
        "glasshouse stand open, and somebody inside is singing. East, behind a fence, "
        "is a sty. The wood is south.",
        "garden", {"s": "wood", "n": "hall", "in": "hall", "e": "sty"})
    sty_r = W.room(
        "sty", "The Sty",
        "A pen of wet concrete behind the glasshouse, with a long steel {hi}trough{lo} and a "
        "gate of steel bars. It smells of mash and fear. The garden is west.",
        "sty", {"w": "garden", "out": "garden"})
    hall_r = W.room(
        "hall", "The Glasshouse",
        "A palm house of green glass as tall as a church, full of warm wet air and singing. "
        "Ferns as big as trees. In the middle a {hi}loom{lo} of light runs from the floor to "
        "the roof, and threads of green and violet pass through it, humming. Beside it stands "
        "a silver-studded {hi}chair{lo}. The garden is south.",
        "glasshouse", {"s": "garden", "out": "garden"})

    # people (listed)
    W.obj("circe", "circe", "{hi}Circe{lo} at her loom",
          "She sits at the loom of light with her back very straight, weaving, singing, long "
          "dark hair down to her waist and a lab coat over silk. A silver {hi}wand{lo} hangs "
          "at her belt. She hasn't looked round. She doesn't need to.", loc=hall_r)
    W.obj("circe_k", "circe", "{hi}Circe{lo}, on her knees",
          "On her knees, her wand forgotten on the floor, looking up at you as if you were a "
          "puzzle she'd been waiting all her life to be given.")
    W.obj("circe_s", "circe", "{hi}Circe{lo}",
          "She has sworn. She watches you with a kind of amused respect, and something warmer "
          "underneath it.")
    W.obj("men_swine", "men", "your {hi}men{lo}, on their hands and knees at the trough, in "
          "pink feeding masks shaped like snouts",
          "Twenty of them, rooting at the trough through snouted masks, grunting. But their "
          "eyes are their own, and they know you. Polites is crying.", loc=sty_r)
    W.obj("elpenor_s", "elpenor", "{hi}Elpenor{lo}, the smallest, looking at you",
          "He's stopped eating. He pushes his masked face against the bars towards you, and "
          "makes a small sound.", loc=sty_r)
    W.obj("vines", "vines", "a wall of thorned {hi}vines{lo} across the path north",
          "Vines as thick as your wrist, thorned like fishhooks, woven across the path so "
          "tightly you couldn't put a hand through. They've grown since yesterday: you can "
          "almost see them moving.", loc=wood_r)
    W.obj("cup", "cup", "a silver {hi}cup{lo}",
          "Wine, honey, barley and cheese, warm, with something green turning in it, slowly, "
          "like a thought.", portable=True)
    W.obj("machete", "machete", "a {hi}machete{lo}",
          "Eurylochus's machete: a long blade, notched, sharp.", portable=True)
    W.obj("moly", "moly", "a chip called {hi}MOLY{lo}",
          "A black chip the size of a fingernail with a tiny white flower etched on it. The "
          "courier said: behind your ear.", portable=True)
    W.obj("deck", "deck", "your {hi}deck{lo}",
          "Your deck: a black slab of ceramic and stolen chips, HORSE.EXE still on it.",
          loc="carried", portable=True)
    W.obj("respirator", "respirator", "a {hi}respirator{lo}",
          "The rubber mask from Troy, filter long dead. You still can't throw it away.",
          loc="carried", portable=True)
    # scenery
    sc = dict(scenery=True)
    W.obj("men_free", "men", "your men", "Twenty men, younger and taller than they were, and "
          "a year fatter.", **sc)
    W.obj("elpenor_f", "elpenor", "Elpenor", "Grinning at nothing, the way he used to.", **sc)
    W.obj("eurylochus", "eurylochus", "Eurylochus", "He sits hugging his knees, a machete "
          "across them, staring at the trees as if they might come down to the beach.",
          loc=shore, **sc)
    W.obj("ship", "ship", "the ship", "The last ship you have, hauled up on the sand.",
          loc=shore, **sc)
    W.obj("smoke", "smoke", "the smoke", "A thread of smoke from the middle of the island, "
          "rising straight up under the glass and spreading out against it.", loc=shore, **sc)
    W.obj("dome", "dome", "the glass", "Glass panes in ribs of white steel, sweating, high "
          "over the trees. The whole island is a greenhouse.", loc=shore, **sc)
    W.obj("dome2", "dome", "the glass", "Ribs of white steel high above the leaves.",
          loc=wood_r, **sc)
    W.obj("trees", "trees", "the trees", "Tree ferns, figs, vines, orchids: nothing that "
          "grew here by itself.", loc=wood_r, **sc)
    W.obj("animals", "animals", "the animals", "Wolves and lions, or what they've been made "
          "into. Their collars blink green, and they roll over for you and wag. Their eyes "
          "are a man's eyes.", loc=garden, **sc)
    W.obj("glasshouse", "glasshouse", "the glasshouse", "A palm house of green glass with a "
          "great dome, its doors open. Singing comes out of it.", loc=garden, **sc)
    W.obj("sty", "sty", "the sty", "A pen of wet concrete, a trough, a gate of steel bars.",
          loc=sty_r, **sc)
    W.obj("loom", "loom", "the loom", "Threads of light, green and violet, running from the "
          "floor to the roof. Every thread is a genome, or a mind, or both. On the loom, half "
          "woven, is something with a snout.", loc=hall_r, **sc)
    W.obj("chair", "chair", "the chair", "A silver-studded chair, very comfortable, with a "
          "footstool. It's been waiting for you.", loc=hall_r, **sc)
    W.obj("song", "song", "the song", "No words you know. It makes the glass hum and your "
          "eyes heavy.", loc=hall_r, **sc)

    R = W.rule

    # --- the shore: Eurylochus and his machete
    for v, n1, n2 in (("talk", "eurylochus", None), ("take", "machete", None),
                      ("talk", "eurylochus", "machete")):
        R(EP, v, n1, n2, when=[In(shore), NoFlag("talked")],
          do=[Msg("\"There's a house in the middle of it all,\" he says. \"Glass, like a palace "
                  "for plants. Wolves and lions all round it, tame as dogs. And a woman "
                  "inside, singing.\" He swallows. \"She asked them in. She gave them a drink. "
                  "Then she touched them with a little silver wand, and they... they got down "
                  "on their hands and knees, boss. They grunted. She put masks on them, "
                  "snouts, and drove them out to a sty, and they {hi}went{lo}. I watched it "
                  "through the glass.\" He grips your arm. \"Let's push off. Now. While we "
                  "still have a ship.\"{p}"
                  "But you're already on your feet. He looks at you for a long time, and then "
                  "he holds out his machete, hilt first. \"The path's grown over since "
                  "yesterday. You'll want this.\""),
              Put("machete", "carried"), Set("talked"), Score(5)])
    R(EP, "talk", "eurylochus", when=[In(shore), Flag("told")],
      do=[Msg("\"Everyone's aboard who's coming,\" he says, and doesn't look at the roof.")])
    R(EP, "talk", "eurylochus", when=[In(shore), Flag("freed")],
      do=[Msg("\"A year, boss,\" he says. \"A whole year. When do we go?\"")])
    R(EP, "talk", "eurylochus", when=[In(shore)],
      do=[Msg("\"I'm not going back up there,\" he says. \"Not for anything.\"")])
    R(EP, "examine", "eurylochus", when=[Flag("talked")],
      do=[Msg("He sits hugging his knees, staring at the trees as if they might come down to "
              "the beach.")])
    for v, n in (("sail", None), ("board", None), ("board", "ship"), ("push", "ship")):
        R(EP, v, n, when=[In(shore), NoFlag("freed")],
          do=[Msg("Eurylochus is on his feet in a second. Then you look up at the green dome, "
                  "and he sees your face, and sits down again. Twenty men. You can't.")])
        R(EP, v, n, when=[In(shore), NoFlag("told")],
          do=[Msg("Which way? Past the edge of the charts is Poseidon's net, and every way "
                  "home goes through it. Circe will know.")])
        R(EP, v, n, when=[In(shore)],
          do=[Score(5),
              Msg("You push off. Behind you the glass island grows small and green, and then "
                  "it's gone, and the sea turns cold and grey, and the light changes. Circe "
                  "told you the way: north, past the last of the cables, to where the sea "
                  "goes dark and the Archive keeps the dead.{p}"
                  "Nobody talks. Somewhere ahead, in the cold, Elpenor is waiting for you."),
              Win("{p}{hi}End of Episode IV.{lo} The Archive and Ithaca are still being "
                  "written.")])

    # --- the wood: the courier, the chip, the vines
    R(EP, "TURN", when=[In(wood_r), NoFlag("met")],
      do=[Msg("{p}Somebody is coming down the path from the north: through the vines, "
              "somehow, as if they weren't there. A boy in a courier's jacket, with a bag on "
              "his hip and little wings painted on his shoes.{p}"
              "\"Odysseus,\" he says. \"Don't look like that, everybody knows you. Going up to "
              "Circe's? Your friends are in her sty.\" He presses something into your hand: a "
              "black chip with a tiny white flower etched on it. \"{hi}MOLY{lo}. A filter. Slot "
              "it into the jack behind your ear and nothing gets written into you that you "
              "don't say yes to.{p}"
              "She'll give you a drink, and touch you with her wand. When she does, go for "
              "her with that blade as if you mean to kill her. She'll be frightened, and "
              "she'll ask you up to her rooms. Don't refuse her. But first make her "
              "{hi}swear{lo} she'll do you no harm, or she'll have that chip out from behind "
              "your ear while you sleep.\"{p}"
              "He grins. \"Compliments of the management.\" And he's gone, the way couriers "
              "go."),
          Put("moly", "carried"), RoomPic(wood_r, "wood"), Set("met")])
    for v, n1, n2 in (("put", "moly", None), ("hack", "moly", None), ("use", "moly", None),
                      ("wear", "moly", None), ("eat", "moly", None), ("put", "socket", None)):
        R(EP, v, n1, n2, when=[Carry("moly")],
          do=[Msg("You find the old jack behind your ear, the one you haven't used since Troy, "
                  "and click the chip in. A white flower opens for a moment in the corner of "
                  "your eye: {hi}MOLY 1.0. FILTER ACTIVE.{lo}"),
              Put("moly", "nowhere"), Set("moly_in"), Score(5)])
    R(EP, "examine", "socket", when=[Flag("moly_in")],
      do=[Msg("You touch the chip behind your ear. It's warm.")])
    R(EP, "examine", "socket", do=[Msg("The old jack behind your ear, from your hacking days.")])
    R(EP, "remove", "moly", when=[Flag("moly_in")], do=[Msg("Not on this island.")])
    R(EP, "examine", "courier", do=[Msg("He's gone, the way couriers go.")])
    for v, n1, n2 in (("cut", "vines", None), ("cut", None, None), ("use", "machete", None),
                      ("attack", "vines", None), ("open", "vines", None), ("go", "north", None),
                      ("hack", "vines", None)):
        R(EP, v, n1, n2, when=[In(wood_r), Here("vines"), NotCarry("machete")],
          do=[Msg("The vines are thorned like fishhooks and as thick as your wrist. Bare "
                  "hands would come back in ribbons.")])
        R(EP, v, n1, n2, when=[In(wood_r), Here("vines")],
          do=[Msg("You go at the vines with the machete. They're tough and wet and they bleed "
                  "green, and they twitch when you cut them, but they part, and the path "
                  "north is open."),
              Put("vines", "nowhere"), RoomPic(wood_r, "wood_cut"), ShowPic("wood_cut"),
              Set("cut"), Score(5)])
    R(EP, "cut", do=[Msg("Nothing here needs cutting.")])

    # --- the garden and the sty
    for v in ("attack", "take"):
        R(EP, v, "animals",
          do=[Msg("A lion lays one heavy paw on your chest, very gently, until you stop.")])
    R(EP, "touch", "animals",
      do=[Msg("The wolf presses its head into your hand. Its fur is warm. Its eyes are a man's "
              "eyes.")])
    R(EP, "talk", "animals", do=[Msg("They wag.")])
    R(EP, "go", "glasshouse", when=[In(garden)], do=[Goto(hall_r)])
    R(EP, "go", "sty", when=[In(garden)], do=[Goto(sty_r)])
    sty_lock = ("Their bodies belong to her program now. Only whoever wrote it can unwrite it.")
    for v, n in (("free", "men"), ("open", "sty"), ("free", None), ("take", "men"),
                 ("remove", "men"), ("free", "elpenor"), ("take", "elpenor")):
        R(EP, v, n, when=[In(sty_r), NoFlag("freed")],
          do=[Msg("You open the gate and call them by name. Nobody comes out. They look at you "
                  "with their own eyes and go on rooting at the trough. " + sty_lock)])
    for v, n in (("hack", "men"), ("hack", "elpenor"), ("use", "deck"), ("hack", None)):
        R(EP, v, n, when=[In(sty_r), NoFlag("freed")],
          do=[Msg("You touch your deck to the implant behind Polites's ear. It's a neat piece "
                  "of work: {hi}SWINE 3.1, signed CIRCE.{lo} Posture, appetite, obedience. "
                  "Rollback: signer's key only.")])
    R(EP, "use", "moly", when=[In(sty_r)],
      do=[Msg("MOLY keeps things out. It can't take them out again.")])
    R(EP, "talk", "men", when=[Here("men_swine")],
      do=[Msg("They grunt. Polites's eyes fill with tears.")])
    R(EP, "talk", "elpenor", when=[Here("elpenor_s")],
      do=[Msg("He pushes his snout through the bars against your hand, the way a dog does, "
              "and makes a small sound.")])
    R(EP, "eat", when=[In(sty_r)], do=[Msg("You'd be one of them by morning.")])

    # --- the glasshouse: the cup, the wand, the blade, the oath
    R(EP, "TURN", when=[In(hall_r), NoFlag("seated"), Flag("moly_in")],
      do=[Msg("{p}The singing stops. She rises from her loom and comes to you smiling, "
              "takes your hand, and sits you down in the silver chair with a stool for your "
              "feet. \"You've come such a long way,\" she says, and puts a silver {hi}cup{lo} in "
              "your hands. \"Drink.\""),
          Put("cup", "carried"), Set("seated")])
    R(EP, "TURN", when=[In(hall_r), NoFlag("seated")],
      do=[Msg("{p}The singing stops. She rises from her loom and comes to you smiling, "
              "takes your hand, and sits you down in the silver chair. \"You've come such a "
              "long way,\" she says, and puts a silver {hi}cup{lo} in your hands. \"Drink.\"{p}"
              "In your ear PALLAS says, very fast: \"The courier's chip. {hi}Before{lo} you "
              "drink anything.\""),
          Put("cup", "carried"), Set("seated")])
    for v, n in (("drink", None), ("drink", "cup"), ("use", "cup"), ("eat", "cup")):
        R(EP, v, n, when=[In(hall_r), Carry("cup")],
          do=[Msg("You drink. Wine and honey and barley, warm and sweet, and something green "
                  "underneath that goes down like a thought."),
              Put("cup", "nowhere"), Set("struck")])
    for v, n in (("drop", "cup"), ("give", "cup"), ("throw", "cup"), ("put", "cup")):
        R(EP, v, n, when=[In(hall_r), Carry("cup")],
          do=[Msg("She takes the cup back, still smiling. \"As you like.\" And her hand goes "
                  "to her belt."), Put("cup", "nowhere"), Set("struck")])
    R(EP, "TURN", when=[Flag("struck"), NoFlag("wand_done"), Flag("moly_in")],
      do=[Msg("{p}She taps your shoulder with the wand. \"There,\" she says. \"Now go and lie "
              "in the sty with your friends.\"{p}"
              "Something tries to write itself into the back of your head, fast and warm and "
              "kind, and stops. Behind your ear the chip goes hot, and a white flower opens in "
              "the corner of your eye: {hi}MOLY: WRITE REFUSED.{lo}{p}"
              "Circe looks at her wand. Then at you."),
          Set("wand_done"), Score(10)])
    R(EP, "TURN", when=[Flag("struck"), NoFlag("wand_done")], do=[Die(SWINE)])
    for v, n1, n2 in (("attack", "circe", None), ("attack", "machete", None), ("attack", None, None),
                      ("use", "machete", None), ("attack", "wand", None), ("take", "wand", None)):
        R(EP, v, n1, n2, when=[In(hall_r), NoFlag("wand_done")],
          do=[Msg("Her lions are on you before you've taken a step. They hold you down, very "
                  "gently, and Circe laughs. \"Manners. Sit. Drink.\"")])
        R(EP, v, n1, n2, when=[In(hall_r), Flag("wand_done"), NoFlag("yielded"), NotCarry("machete")],
          do=[Msg("With your bare hands? She has lions.")])
        R(EP, v, n1, n2, when=[In(hall_r), Flag("wand_done"), NoFlag("yielded")],
          do=[Msg("You come out of the chair with the machete up, and she screams, and drops "
                  "the wand, and falls on her knees and wraps her arms round yours.{p}"
                  "\"Who {hi}are{lo} you? Nobody has ever drunk that and stood up. Nobody!\" "
                  "Then she knows. \"You're the one the courier always said would come: "
                  "Odysseus, the man of many turns, on his way home from Troy. Put your blade "
                  "away. Come up to my rooms, and let's trust each other.\""),
              Put("circe", "nowhere"), Put("circe_k", hall_r), Set("yielded"), Score(10)])
    R(EP, "TURN", when=[Flag("wand_done"), NoFlag("yielded")], do=[Inc("angry")])
    R(EP, "TURN", when=[CntEq("angry", 2), NoFlag("yielded")],
      do=[Msg("{p}She raises the wand again, frowning, and behind you a lion gets to its "
              "feet. In your ear PALLAS: \"The blade. {hi}Now.{lo}\"")])
    R(EP, "TURN", when=[CntEq("angry", 4), NoFlag("yielded")],
      do=[Die("Circe whistles, once. The lions come, and they are very gentle, and it takes "
              "a long time.")])
    R(EP, "go", when=[In(hall_r), Flag("wand_done"), NoFlag("yielded")],
      do=[Msg("Two lions are lying across the doorway.")])
    # her rooms: not without the oath
    for v, n in (("follow", None), ("go", "up"), ("sleep", None), ("go", "circe"), ("climb", None)):
        R(EP, v, n, when=[In(hall_r), Flag("yielded"), NoFlag("sworn")],
          do=[Die("You follow her up a stair of glass to a room full of stars. Later, much "
                  "later, when you're asleep, a cool hand slides under your hair and finds the "
                  "chip behind your ear, and takes it out, very gently.{p}"
                  "In the morning there's one more in the sty. The courier did warn you.")])
        R(EP, v, n, when=[In(hall_r), Flag("sworn"), NoFlag("freed")],
          do=[Msg("\"Later,\" she says. \"I know what you'll ask me first.\"")])
        R(EP, v, n, when=[In(hall_r), Flag("freed")],
          do=[Msg("Another night under the stars and the glass. Another month. Your men are "
                  "waiting for you to remember.")])
    swear_forms = [("swear", None, None), ("swear", "circe", None), ("talk", "circe", "oath"),
                   ("talk", "oath", None), ("say", "oath", None), ("NOUN", "oath", None),
                   ("swear", "oath", None)]
    for v, n1, n2 in swear_forms:
        R(EP, v, n1, n2, when=[In(hall_r), Flag("yielded"), NoFlag("sworn")],
          do=[Msg("\"First swear,\" you say, \"that you'll do me no harm.\"{p}"
                  "She looks at you a long time. Then she stands, and puts her hand flat on "
                  "the loom, and says: \"I swear by the cold of the Archive and by the dark "
                  "under the sea, which are the only things that bind such as me, that I will "
                  "do you no harm, Odysseus.\" The threads of the loom go white for a moment, "
                  "and back."),
              Put("circe_k", "nowhere"), Put("circe_s", hall_r), Set("sworn"), Score(5)])
        R(EP, v, n1, n2, when=[In(hall_r), Flag("sworn")], do=[Msg("She has sworn.")])
        R(EP, v, n1, n2, do=[Msg("Swear what, and to whom?")])
    # your men
    free_forms = [("free", "men", None), ("free", None, None), ("talk", "circe", "men"),
                  ("talk", "circe", None), ("free", "elpenor", None), ("talk", "circe", "elpenor"),
                  ("talk", "men", None)]
    for v, n1, n2 in free_forms:
        R(EP, v, n1, n2, when=[In(hall_r), Flag("sworn"), NoFlag("freed")],
          do=[Msg("\"My men,\" you say. \"All of them. As they were.\"{p}"
                  "She takes you out to the sty and opens the gate, and touches each of them "
                  "with the other end of her wand. The masks fall off. They stand up one by "
                  "one, and they're themselves, only younger and taller and better-looking "
                  "than they were, and they cling to your hands and cry, and the whole glass "
                  "house rings with it. Even Circe has to look away.{p}"
                  "You stay. A year goes round under the glass: feasts, and long warm nights, "
                  "and nobody counting. Then one evening your men take you aside.{p}"
                  "\"Boss,\" says Polites. \"Remember {hi}Ithaca{lo}?\""),
              Put("men_swine", "nowhere"), Put("elpenor_s", "nowhere"), RoomPic(sty_r, "sty_empty"),
              Put("men_free", "carried"), Put("elpenor_f", "carried"), Set("freed"), Score(10)])
    # the way home
    home_forms = [("talk", "circe", None), ("talk", "circe", "home"), ("talk", "home", None),
                  ("talk", "circe", "archive"), ("NOUN", "home", None), ("say", "home", None)]
    for v, n1, n2 in home_forms:
        R(EP, v, n1, n2, when=[In(hall_r), Flag("freed"), NoFlag("told")],
          do=[Msg("\"I want to go home,\" you say.{p}"
                  "\"I know.\" She doesn't look up from the loom. \"You can go. But you won't "
                  "get there. Poseidon owns every cable under the sea, and he has heard of "
                  "you. Only one mind knows a way through his net: {hi}Tiresias{lo}, who saw "
                  "everything before it happened, and who is kept now in the Archive, with the "
                  "dead. Go north, past the last of the cables, until the sea goes dark. Ask "
                  "him.\"{p}"
                  "\"Nobody comes back from the Archive.\"{p}"
                  "\"Nobody,\" says Circe, and smiles for the first time in a year, \"is "
                  "exactly who I'm sending.\""),
              Set("told"), Score(5)])
    R(EP, "talk", "circe", when=[In(hall_r), Flag("told")],
      do=[Msg("\"Go well, man of many turns. The Archive is cold. Take nothing from it.\"")])
    R(EP, "talk", "circe", when=[In(hall_r), Flag("sworn")],
      do=[Msg("\"Name what you want,\" she says.")])
    R(EP, "talk", "circe", when=[In(hall_r), Flag("yielded")],
      do=[Msg("\"Come up with me,\" she says, \"and let's trust each other.\"")])
    R(EP, "talk", "circe", when=[In(hall_r), Flag("wand_done")],
      do=[Msg("\"Who {hi}are{lo} you?\" she whispers, and raises the wand again.")])
    R(EP, "talk", "circe", when=[Here("circe")],
      do=[Msg("\"Sit,\" she says, still singing under her breath. \"Drink. You've come so "
              "far.\"")])
    R(EP, "talk", "men", when=[Flag("told")],
      do=[Msg("\"Home, boss,\" says Perimedes. \"Wherever it takes.\"")])
    R(EP, "talk", "men", when=[Flag("freed")],
      do=[Msg("\"A year, boss,\" says Polites gently. \"Ithaca.\"")])
    R(EP, "talk", "elpenor", when=[Flag("freed"), NoFlag("fell")],
      do=[Msg("\"I sleep up on the roof,\" he says. \"The glass is warm all night. You can "
              "see every star there is.\"")])
    R(EP, "hack", "loom", when=[In(hall_r)],
      do=[Msg("You lift the deck towards the threads, and PALLAS says: \"That loom is reading "
              "this whole room. Plug into it and it reads {hi}you{lo}.\" You lower it.")])
    R(EP, "examine", "wand", when=[In(hall_r)],
      do=[Msg("A silver stylus as long as your hand. It writes into whatever it touches.")])
    R(EP, "sing", do=[Msg("You sing a bit of an old Ithacan song, badly.")])

    # --- leaving: Elpenor
    R(EP, "TURN", when=[In(shore), Flag("told"), NoFlag("fell")],
      do=[Msg("{p}Your men are at the ship, loading it, laughing. All but one. Then somebody "
              "comes running down out of the trees, shouting. Elpenor, who liked the warm "
              "glass of the roof and had been sleeping up there, full of Circe's wine, woke at "
              "the noise of the leaving, sat up half asleep, forgot where he was, and stepped "
              "off the edge of the dome.{p}"
              "It was a long way down. By the time you get there, it's over.{p}"
              "Circe is kneeling by him on the lawn, her hand on his forehead. \"My program "
              "is still in him,\" she says quietly. \"It has taken him where it takes "
              "everything that dies with it inside: to the {hi}Archive{lo}. You'll see him "
              "there.\" She looks up at you. \"He'll ask you for something. Give it to "
              "him.\"{p}"
              "You promise. You don't know yet what you're promising."),
          Put("elpenor_f", "nowhere"), Set("fell")])
    R(EP, "talk", "elpenor", when=[Flag("fell")], do=[Msg("He's gone.")])

    # --- the rest
    R(EP, "listen", when=[In(hall_r)], do=[Msg("The singing, and the threads humming.")])
    R(EP, "listen", when=[In(garden), NoFlag("freed")],
      do=[Msg("Singing from the glasshouse, and from the sty to the east, grunting.")])
    R(EP, "listen", when=[In(garden)], do=[Msg("Singing from the glasshouse.")])
    R(EP, "listen", do=[Msg("Pumps, somewhere high up under the glass, and birds that "
                            "aren't birds.")])
    R(EP, "smell", do=[Msg("Wet earth, flowers, and warm glass.")])
    R(EP, "wait", do=[Msg("Time passes, warm and green.")])
    R(EP, "remove", "respirator", do=[Msg("You aren't wearing it.")])
    R(EP, "wear", "respirator", do=[Msg("The filter's dead. It would only make you feel "
                                        "better.")])

    # --- PALLAS
    R(EP, "talk", "pallas",
      do=[Msg("PALLAS, in your ear: \"I like her even less than the Den. The Den didn't mean "
              "it.\"")])
    hints = [
        ([In(shore), NoFlag("talked")], "Eurylochus saw what happened. Ask him."),
        ([In(shore), NoFlag("freed")], "North, into the trees."),
        ([In(shore), NoFlag("told")], "You can't go without knowing the way. Ask Circe."),
        ([In(shore)], "Go. Sail."),
        ([Carry("moly")], "Do what the courier said. The chip, behind your ear."),
        ([In(wood_r), Here("vines")], "Your machete. The vines."),
        ([In(wood_r)], "North."),
        ([In(sty_r), NoFlag("freed")], "Only whoever wrote that program can unwrite it."),
        ([In(garden), NoFlag("freed")], "The singing's coming from the glasshouse. North."),
        ([In(hall_r), Carry("cup"), NoFlag("moly_in")], "Don't drink that. Not without the "
                                                         "courier's chip."),
        ([In(hall_r), Carry("cup")], "Drink. The moly will hold."),
        ([In(hall_r), Flag("wand_done"), NoFlag("yielded")], "Now. The blade. Make her believe "
                                                              "it."),
        ([In(hall_r), Flag("yielded"), NoFlag("sworn")], "The courier told you: make her swear "
                                                          "first."),
        ([In(hall_r), Flag("sworn"), NoFlag("freed")], "Ask for your men."),
        ([In(hall_r), Flag("freed"), NoFlag("told")], "Ask her how to get home."),
        ([Flag("told")], "Back to the ship."),
        ([], "Your men are waiting for you to remember. Ithaca."),
    ]
    for cond, text in hints:
        R(EP, "hint", when=cond, do=[Msg("PALLAS, in your ear: \"" + text + "\"")])
