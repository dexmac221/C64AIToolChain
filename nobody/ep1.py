"""NOBODY - Episode I: Troy.

The arcology falls. Get your deck, get through the smoke, get down forty
floors, get past the drones, get to the ship. The tutorial: every puzzle has
its answer written in the room it's in.
"""
import random

from art import ellipse, smoke, rain, dots, persp
from nb import (Pic, BLACK, DGREY, RED, CYAN, PURPLE, YELLOW, BLUE, LBLUE, WHITE,
                ORANGE, PINK, LGREEN,
                In, Here, Carry, NotCarry, Flag, NoFlag, CntGt, CntEq,
                Msg, Goto, Put, Set, Clr, Cnt, Dec, Score, Die, Cont, Episode)

EP = 1


# ------------------------------------------------------------- pictures

def pic_server_hall():
    p = Pic("server_hall").pal(BLACK, DGREY, RED, CYAN)
    vp = (80, 96)
    depths = (0.0, 0.32, 0.52, 0.65, 0.74, 0.8, 0.85)
    for x1 in (30, 130):
        # rack edges at each depth, and the shelves running to the back
        for t in depths:
            top = persp(vp, (x1, 4), t)
            bot = persp(vp, (x1, 199), t)
            p.seg(top[0], top[1], bot[0], bot[1], pen=1)
        for y in (4, 46, 88, 130, 172, 199):
            a = persp(vp, (x1, y), 0.0)
            b = persp(vp, (x1, y), 0.85)
            p.seg(a[0], a[1], b[0], b[1], pen=1)
        # the near rack faces seen edge-on: a strip of front panels
        xo = 0 if x1 == 30 else 159
        for y in (4, 46, 88, 130, 172):
            p.seg(xo, y, x1, y, pen=1)
    # status lights: red, red, red
    rnd = random.Random(11)
    p.pen(2)
    for x1 in (30, 130):
        for i in range(len(depths) - 1):
            t0, t1 = depths[i], depths[i + 1]
            for y in (25, 67, 109, 151):
                if rnd.random() < 0.85:
                    tt = t0 + (t1 - t0) * (0.25 + 0.5 * rnd.random())
                    a = persp(vp, (x1, y), tt)
                    p.move(a[0], a[1]).line(a[0], a[1] + max(1, 4 * (1 - tt)))
        xo, xs = (2, 1) if x1 == 30 else (157, -1)
        for y in (25, 67, 109, 151):
            for k in range(3):
                if rnd.random() < 0.7:
                    p.plot(xo + xs * (4 + k * 7), y + rnd.randint(-6, 6))
    # back wall
    a, b = persp(vp, (30, 4), 0.85), persp(vp, (130, 199), 0.85)
    p.poly([a, (b[0], a[1]), b, (a[0], b[1])], pen=1, closed=True)
    smoke(p, 0, 0, 159, 24, pen=1, seed=4)
    # the terminal: your trojan, still running
    p.rect(104, 112, 128, 138, pen=0)
    p.glow([(104, 112), (128, 112), (128, 138), (104, 138)], core=3, halo=1, closed=True)
    p.pen(3)
    for i, w in enumerate((16, 10, 18, 8, 13)):
        p.move(107, 116 + i * 4).line(107 + w, 116 + i * 4)
    p.seg(116, 138, 116, 156, pen=1).seg(109, 156, 123, 156, pen=1)
    # the cable to your deck
    p.poly([(104, 134), (96, 146), (90, 166), (84, 176)], pen=2)
    p.rect(70, 174, 86, 180, pen=1)
    return p


def pic_lift_lobby():
    p = Pic("lift_lobby").pal(BLACK, DGREY, PURPLE, YELLOW)
    # floor
    p.seg(0, 186, 159, 186, pen=1)
    for x in range(-40, 200, 30):
        p.seg(80 + (x - 80) * 0.3, 186, x, 199, pen=1)
    # lift doors in a neon frame
    p.poly([(52, 186), (52, 54), (108, 54), (108, 186)], pen=1)
    p.seg(80, 58, 80, 186, pen=1)
    p.glow([(48, 186), (48, 50), (112, 50), (112, 186)], core=3, halo=2)
    # floor indicator, dead
    p.poly([(68, 40), (92, 40), (92, 46), (68, 46)], pen=2, closed=True)
    # call panel
    p.poly([(118, 112), (124, 112), (124, 126), (118, 126)], pen=1, closed=True)
    # the maintenance panel, hanging open and spilling cables
    p.poly([(132, 84), (154, 84), (154, 124), (132, 124)], pen=2, closed=True)
    p.poly([(132, 84), (126, 90), (126, 130), (132, 124)], pen=2)
    for i, c in enumerate((3, 2, 3, 2)):
        x = 136 + i * 5
        p.poly([(x, 124), (x - 2, 136), (x + 1, 148), (x - 1, 160 + i * 4)], pen=c)
    # window on the burning city
    p.poly([(4, 40), (38, 40), (38, 112), (4, 112)], pen=2, closed=True)
    rnd = random.Random(8)
    x = 5
    while x < 37:
        w = rnd.randint(3, 7)
        h = rnd.randint(20, 50)
        p.rect(x, 111 - h, min(37, x + w), 111, pen=1)
        x += w + 1
    dots(p, 22, 6, 70, 36, 110, pen=3, seed=9)
    p.rect(5, 41, 37, 60, pen=2, dither=True)
    smoke(p, 0, 0, 159, 30, pen=1, seed=2)
    return p


def pic_lift_shaft():
    p = Pic("lift_shaft").pal(BLACK, BLUE, LBLUE, WHITE)
    c = (80, 100)
    # the shaft walls: floor frames getting smaller as they get deeper
    frames = []
    for d in range(7):
        f = 0.62 ** d
        frames.append((c[0] - 78 * f, c[1] - 98 * f, c[0] + 78 * f, c[1] + 98 * f))
    for x0, y0, x1, y1 in ((0, 0, 159, 199),):
        pass
    deep = frames[-1]
    for corner, inner in (((0, 0), (deep[0], deep[1])), ((159, 0), (deep[2], deep[1])),
                          ((0, 199), (deep[0], deep[3])), ((159, 199), (deep[2], deep[3]))):
        p.seg(*corner, *inner, pen=1)
    for i, (x0, y0, x1, y1) in enumerate(frames[1:]):
        p.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], pen=2 if i % 2 else 1, closed=True)
    # the car, burning at the bottom
    x0, y0, x1, y1 = deep
    p.rect(x0 - 2, y0 - 3, x1 + 2, y1 + 3, pen=2, dither=True)
    p.rect(x0 + 1, y0 + 1, x1 - 1, y1 - 1, pen=3)
    dots(p, 30, 60, 78, 100, 122, pen=3, seed=12)
    # cables
    p.seg(64, 0, x0 + 2, y0, pen=2).seg(96, 0, x1 - 2, y0, pen=2)
    # the service ladder down the left wall
    r1 = [(0, 84), (x0, c[1] - 3)]
    r2 = [(0, 116), (x0, c[1] + 3)]
    p.poly(r1, pen=3).poly(r2, pen=3)
    for t in (0.0, 0.28, 0.48, 0.62, 0.72, 0.8, 0.86):
        a = persp(r1[1], r1[0], 1 - t)
        b = persp(r2[1], r2[0], 1 - t)
        p.seg(a[0] + 1, a[1], b[0] + 1, b[1], pen=3)
    return p


def pic_tunnels():
    p = Pic("tunnels").pal(BLACK, BLUE, RED, CYAN)
    c = (80, 84)
    rings = []
    for d in range(7):
        f = 0.7 ** d
        rings.append((c[0], c[1] + 10 * (1 - f), 62 * f, 100 * f))
    for i, (x, y, rx, ry) in enumerate(rings):
        p.poly(ellipse(x, y, rx, ry, 28), pen=1)
        # emergency lights along the top of each ring
        p.plot(x, y - ry + 2, pen=2)
        p.plot(x - rx * 0.7, y - ry * 0.7 + 2, pen=2)
        p.plot(x + rx * 0.7, y - ry * 0.7 + 2, pen=2)
    # pipes along the right wall
    p.seg(159, 52, 104, 78, pen=2).seg(159, 62, 104, 82, pen=2)
    # flooded floor: ripples that hum
    rnd = random.Random(21)
    for y in range(128, 199, 5):
        half = 56 * max(0.0, 1 - ((y - 84) / 104) ** 2) ** 0.5
        if half < 12:
            continue
        for _ in range(3):
            x = rnd.randint(int(80 - half), int(80 + half) - 8)
            p.seg(x, y, x + rnd.randint(4, 10), y, pen=1)
        x = rnd.randint(int(80 - half), int(80 + half) - 3)
        p.seg(x, y + 1, x + 2, y + 1, pen=3)
    # a crate floating against the wall
    p.poly([(112, 150), (136, 150), (136, 166), (112, 166)], pen=3, closed=True)
    p.poly([(112, 150), (118, 144), (142, 144), (136, 150)], pen=3)
    p.seg(142, 144, 142, 160, pen=3).seg(142, 160, 136, 166, pen=3)
    p.seg(112, 158, 136, 158, pen=2)
    return p


HORSE = [(4, 34), (6, 40), (16, 38), (24, 44), (30, 58), (31, 80), (30, 98), (36, 98),
         (37, 80), (38, 66), (66, 66), (66, 98), (72, 98), (74, 82), (80, 74), (86, 60),
         (86, 48), (84, 46), (60, 46), (42, 42), (30, 24), (24, 16), (23, 8), (19, 15),
         (10, 26)]
HORSE_EXTRA = [[(86, 48), (95, 55), (99, 74)],                  # tail
               [(42, 66), (44, 82), (46, 98)],                  # far front leg
               [(60, 66), (58, 84), (61, 98)],                  # far hind leg
               [(42, 42), (34, 36), (36, 30), (30, 28)]]        # mane


def pic_plaza():
    p = Pic("plaza").pal(BLACK, PURPLE, ORANGE, CYAN)
    # the arcology behind, burning
    steps = [(4, 120), (12, 96), (22, 74), (30, 56), (36, 40)]
    pts = steps + [(76 - x, y) for x, y in reversed(steps)]
    p.poly(pts, pen=1)
    for x, y in steps[1:]:
        p.seg(x, y, 76 - x, y, pen=1)
    dots(p, 40, 8, 48, 68, 118, pen=2, seed=31)
    # drones with their searchlights
    for dx, dy, gx in ((22, 18, 40), (120, 12, 96), (146, 30, 150)):
        p.poly(ellipse(dx, dy, 5, 3, 10), pen=3)
        p.poly([(dx - 2, dy + 3), (gx - 16, 176), (gx + 16, 176), (dx + 2, dy + 3)], pen=1)
    # the Horse: forty metres of neon over the square
    sx, sy, ox, oy = 0.78, 1.2, 72, 56
    hp = [(ox + x * sx, oy + y * sy) for x, y in HORSE]
    p.glow(hp, core=3, halo=1, closed=True)
    for stroke in HORSE_EXTRA:
        p.poly([(ox + x * sx, oy + y * sy) for x, y in stroke], pen=3)
    # hologram scan lines
    p.pen(1)
    for y in range(int(oy + 50), int(oy + 66), 5):
        p.move(ox + 40 * sx, y).line(ox + 84 * sx, y)
    # barricades and fires in front
    rnd = random.Random(4)
    pts = [(0, 178)]
    x = 0
    while x < 159:
        x += rnd.randint(6, 14)
        pts.append((min(159, x), 176 + rnd.randint(-8, 6)))
    p.poly(pts, pen=1)
    dots(p, 30, 0, 168, 159, 199, pen=2, seed=17)
    p.rect(0, 186, 159, 199, pen=1, dither=True)
    return p


def pic_docks():
    p = Pic("docks").pal(BLACK, BLUE, ORANGE, LGREEN)
    # Troy burning on the horizon
    p.rect(0, 92, 64, 118, pen=2, dither=True)
    dots(p, 16, 2, 84, 62, 116, pen=3, seed=14)
    rnd = random.Random(6)
    x = 2
    while x < 60:
        w = rnd.randint(3, 6)
        p.rect(x, 118 - rnd.randint(8, 26), x + w, 118, pen=1)
        x += w + 2
    p.seg(0, 119, 159, 119, pen=2)
    # a crane
    p.poly([(134, 119), (134, 36), (96, 40)], pen=1)
    p.poly([(134, 36), (148, 40), (148, 48)], pen=1)
    p.seg(134, 36, 118, 39, pen=1)
    p.seg(104, 40, 104, 74, pen=2)
    p.poly([(101, 74), (107, 74), (104, 79)], pen=2, closed=True)
    # the pier, in perspective
    for i in range(6):
        p.seg(0, 150 + i * 9, 54 - i * 2, 124, pen=1)
    # the ship: long, low, no lights - except the trim
    hull = [(62, 140), (156, 136), (146, 154), (72, 156)]
    p.rect(70, 140, 148, 153, pen=1)
    p.glow(hull + [(62, 140)], core=3, halo=1)
    p.poly([(96, 136), (98, 126), (124, 126), (128, 136)], pen=2)
    p.plot(104, 131, pen=3).plot(110, 131, pen=3).plot(116, 131, pen=3)
    # water
    for y in range(160, 199, 4):
        for _ in range(4):
            x = rnd.randint(0, 150)
            p.seg(x, y, x + rnd.randint(3, 9), y, pen=1)
    rain(p, 10, 70, 160, 158, 196, pen=2, seed=9, length=1)
    return p


# ---------------------------------------------------------------- world

def define(W):
    for f in (pic_server_hall, pic_lift_lobby, pic_lift_shaft, pic_tunnels, pic_plaza, pic_docks):
        W.pic(f())

    W.noun("deck", "cyberdeck", "slab")
    W.noun("cable", "cord", "wire", "wires", "cables")
    W.noun("terminal", "screen", "console")
    W.noun("trojan", "program")
    W.noun("locker", "cabinet")
    W.noun("respirator", "mask", "filter")
    W.noun("servers", "towers", "racks", "server", "lights")
    W.noun("smoke", "fire", "fires", "alarm", "alarms")
    W.noun("doors", "lift", "elevator", "door")
    W.noun("panel", "maintenance")
    W.noun("window", "city")
    W.noun("ladder", "rungs")
    W.noun("shaft", "car")
    W.noun("water", "coolant")
    W.noun("pipes", "pipe", "tunnel", "tunnels")
    W.noun("crate", "box", "gear")
    W.noun("flare")
    W.noun("horse", "hologram", "stallion")
    W.noun("drones", "drone", "searchlights", "searchlight", "beams")
    W.noun("barricade", "barricades", "square", "plaza")
    W.noun("arcology", "pyramid", "troy")
    W.noun("ship", "boat", "hull")
    W.noun("eurylochus", "crew", "man")

    hall = W.room(
        "server_hall", "Server Hall, Troy Arcology",
        "Black server towers run in rows into the smoke, their status lights blinking "
        "red, red, red. The fire alarms have been screaming for an hour and nobody is "
        "listening. Somewhere above you the arcology is falling, floor by floor, the "
        "way you planned it. A {hi}terminal{lo} glows by the door, and a grey steel "
        "{hi}locker{lo} stands against the wall. The air to the north is thick with "
        "smoke; to the east, a hatch opens on the cooling tunnels.",
        "server_hall", {"n": "lift_lobby", "e": "tunnels"})
    lobby = W.room(
        "lift_lobby", "Lift Lobby",
        "Smoke rolls along the ceiling in slow black waves. The {hi}lift doors{lo} are "
        "shut and their call button is dead. Beside them a {hi}maintenance panel{lo} "
        "hangs open, spilling cables. Through a cracked {hi}window{lo} you can see the "
        "city burning.",
        "lift_lobby", {"s": "server_hall", "d": "lift_shaft"})
    shaft = W.room(
        "lift_shaft", "Lift Shaft",
        "You cling to the service {hi}ladder{lo}. Above you the shaft is a chimney of "
        "smoke and sparks; below, forty floors of dark, and at the very bottom the lift "
        "car burns like a lantern somebody dropped.",
        "lift_shaft", {"u": "lift_lobby", "d": "plaza"})
    tunnels = W.room(
        "tunnels", "Cooling Tunnels",
        "Wide pipes sweat in the red emergency light. Coolant has flooded the floor "
        "ankle-deep, and the {hi}water{lo} hums with a current from somewhere you would "
        "rather not know about. A {hi}crate{lo} of maintenance gear floats against the "
        "wall.",
        "tunnels", {"w": "server_hall"})
    plaza = W.room(
        "plaza", "Plaza of the Horse",
        "The great square at the foot of the arcology. In its centre the {hi}Horse{lo} "
        "still stands: a hologram forty metres high, the Achaean victory sign, flickering "
        "over the wrecked barricades. You drew it. Achaean {hi}drones{lo} sweep the "
        "square with their searchlights, looking for anyone still moving. To the east, "
        "past the lights, the road runs down to the docks.",
        "plaza", {"e": "docks"})
    docks = W.room(
        "docks", "The Docks",
        "Black water slaps against the piers. Most of the boats are burning or gone. One "
        "is neither: a long low hull with no lights, the {hi}ship{lo} your crew stole on "
        "the first night of the war. {hi}Eurylochus{lo} waves from the deck, grey with "
        "ash. \"Took your time, boss. Get aboard.\"",
        "docks", {"w": "plaza"})

    # objects you can carry
    W.obj("deck", "deck", "your {hi}deck{lo}",
          "Your deck: a black slab of ceramic and stolen chips, warm as a sleeping animal. "
          "You wrote HORSE.EXE on it in four nights without sleep.",
          loc=hall, portable=True)
    W.obj("respirator", "respirator", "a {hi}respirator{lo}",
          "A rubber mask with a fat filter, Trojan guard issue. The seal is unbroken.",
          portable=True)
    W.obj("flare", "flare", "a {hi}flare{lo}",
          "An old chemical flare in a red tube. Strike the cap and it burns for a few "
          "minutes, brighter than anything else in the night.", portable=True)
    # scenery
    sc = dict(scenery=True)
    W.obj("terminal", "terminal", "a terminal",
          "Your {hi}trojan{lo} is still running on it: HORSE.EXE, eleven thousand lines "
          "that opened Troy like a tin. Your {hi}deck{lo} is still cabled into its port.",
          loc=hall, **sc)
    W.obj("cable", "cable", "a cable", "A thick grey cable between your deck and the "
          "terminal.", loc=hall, **sc)
    W.obj("trojan", "trojan", "the trojan", "HORSE.EXE scrolls on the screen, line after "
          "line, still opening doors nobody needs opened any more.", loc=hall, **sc)
    W.obj("locker", "locker", "a locker", "A grey steel locker, Ilium Corp issue. It "
          "isn't locked. Nothing in Troy is locked any more.", loc=hall, **sc)
    W.obj("servers", "servers", "servers", "Ilium's memory, ten years of it, blinking "
          "red as it burns.", loc=hall, **sc)
    W.obj("smoke", "smoke", "smoke", "Thick, black, and getting lower.", loc=hall, **sc)
    W.obj("smoke2", "smoke", "smoke", "It rolls along the ceiling. Without the "
          "respirator you wouldn't last a minute here.", loc=lobby, **sc)
    W.obj("doors", "doors", "the lift doors", "Brushed steel, scorched black at the "
          "edges. The call button is dead.", loc=lobby, **sc)
    W.obj("panel", "panel", "a maintenance panel", "Its cover hangs from one hinge. "
          "Inside, a data port and a nest of cables: the lift's brain, and it is "
          "listening.", loc=lobby, **sc)
    W.obj("window", "window", "a window", "Through the cracked glass Troy burns, "
          "district after district, all the way to the sea. You did that. You and ten "
          "years of war and a horse made of light.", loc=lobby, **sc)
    W.obj("ladder", "ladder", "a ladder", "Steel rungs bolted to the shaft wall, "
          "slick with condensation, going down and down.", loc=shaft, **sc)
    W.obj("ladder2", "ladder", "a ladder", "A service ladder on the far wall of the "
          "shaft.", loc=lobby, **sc)
    W.obj("shaft", "shaft", "the shaft", "Forty floors straight down. The lift car "
          "burns at the bottom.", loc=shaft, **sc)
    W.obj("water", "water", "the water", "It hums. Something down there is still "
          "carrying current, and the water is carrying it too.", loc=tunnels, **sc)
    W.obj("pipes", "pipes", "pipes", "Coolant pipes as wide as a man, sweating.",
          loc=tunnels, **sc)
    W.obj("crate", "crate", "a crate", "A plastic crate of maintenance gear, bobbing "
          "against the wall.", loc=tunnels, **sc)
    W.obj("horse", "horse", "the Horse", "The Achaean victory sign: a horse of light "
          "forty metres tall. Your trojan drew it, a signature you weren't supposed to "
          "leave. Its control channel is still open. You can feel it from here, like a "
          "draught under a door.", loc=plaza, **sc)
    W.obj("drones", "drones", "drones", "Achaean security drones, black discs with a "
          "single searchlight each. They don't care who won. They care who is moving, "
          "and they go wherever the light is brightest.", loc=plaza, **sc)
    W.obj("barricade", "barricade", "barricades", "Burnt cars, desks, a vending "
          "machine. The last line of Troy. It didn't hold.", loc=plaza, **sc)
    W.obj("arcology", "arcology", "the arcology", "Ilium Corp's tower, the city "
          "under one roof. It is coming down in flames.", loc=plaza, **sc)
    W.obj("ship", "ship", "the ship", "Long, low and black, built for running without "
          "lights. Your ship. The engines are already warm.", loc=docks, **sc)
    W.obj("eurylochus", "eurylochus", "Eurylochus", "Your second, your conscience, "
          "your loudest critic. Ten years older than when this started, like all of "
          "you.", loc=docks, **sc)

    R = W.rule
    # --- the deck
    R(EP, "take", "deck", when=[Here("deck"), NoFlag("deck_free")],
      do=[Msg("It's still cabled into the terminal, running your trojan. You'll have to "
              "{hi}unplug{lo} it first.")])
    for v, n in (("unplug", "deck"), ("unplug", "cable"), ("pull", "cable"), ("take", "cable")):
        R(EP, v, n, when=[In(hall), NoFlag("deck_free")],
          do=[Msg("You pull the cable. On the terminal HORSE.EXE stops in the middle of a "
                  "line, like a held breath. It doesn't matter now: the doors it opened "
                  "will stay open. The deck is free."), Set("deck_free"), Score(5)])
        R(EP, v, n, when=[In(hall)], do=[Msg("It's already unplugged.")])
    R(EP, "examine", "terminal", when=[Flag("deck_free")],
      do=[Msg("HORSE.EXE has stopped in the middle of a line, its cursor blinking. The port "
              "where your deck was plugged in is empty.")])
    R(EP, "hack", "terminal", do=[Msg("HORSE.EXE has done its work. There is nothing "
                                      "left in Troy to open.")])
    # --- the locker and the respirator
    R(EP, "open", "locker", when=[In(hall), NoFlag("locker_open")],
      do=[Msg("The locker door screeches open. Inside, on a hook, hangs a {hi}respirator{lo}: "
              "Trojan guard issue, the filter still sealed."),
          Set("locker_open"), Put("respirator", hall)])
    R(EP, "open", "locker", when=[In(hall)], do=[Msg("It's already open.")])
    for v in ("wear", "put"):
        R(EP, v, "respirator", when=[Here("respirator"), NoFlag("mask_on")],
          do=[Msg("You strap the respirator over your mouth and nose. The air tastes of "
                  "rubber and somebody else's fear, but it is air."),
              Put("respirator", "carried"), Set("mask_on"), Score(5)])
        R(EP, v, "respirator", when=[Flag("mask_on")], do=[Msg("You're already wearing it.")])
    R(EP, "remove", "respirator", when=[Flag("mask_on")],
      do=[Msg("You pull it off and breathe smoke. You put it straight back on.")])
    R(EP, "drop", "respirator", when=[Flag("mask_on")],
      do=[Msg("Not in this smoke.")])
    R(EP, "go", "north", when=[In(hall), NoFlag("mask_on")],
      do=[Msg("You step into the corridor and the smoke takes you by the throat. Eyes "
              "streaming, coughing, you stagger back into the hall. Not without something "
              "to breathe through.")])
    # --- the lift
    for v, n1, n2 in (("hack", "panel", None), ("use", "deck", "panel"), ("hack", "deck", "panel"),
                      ("put", "deck", "panel"), ("open", "doors", None), ("hack", "doors", None),
                      ("use", "deck", "doors"), ("hack", "deck", "doors")):
        if v == "open":
            continue
        R(EP, v, n1, n2, when=[In(lobby), Carry("deck"), NoFlag("doors_open")],
          do=[Msg("You jack the deck into the maintenance panel. Ilium's lift firmware is "
                  "old and frightened, and it lets you in before you knock. With a groan the "
                  "doors slide apart on an empty shaft: the car is somewhere far below, "
                  "burning. A service {hi}ladder{lo} runs down the wall into the heat."),
              Set("doors_open"), Score(10)])
        R(EP, v, n1, n2, when=[In(lobby), NotCarry("deck"), NoFlag("doors_open")],
          do=[Msg("With what, your fingernails? You'd need your {hi}deck{lo}.")])
    R(EP, "open", "doors", when=[In(lobby), NoFlag("doors_open")],
      do=[Msg("You get your fingers into the gap and pull. The doors don't move. Whatever "
              "opens them lives behind that {hi}maintenance panel{lo}.")])
    R(EP, "open", "doors", when=[In(lobby)], do=[Msg("They're open, on forty floors of nothing.")])
    for v, n in (("go", "down"), ("climb", "down"), ("climb", "ladder"), ("go", "in")):
        R(EP, v, n, when=[In(lobby), NoFlag("doors_open")], do=[Msg("The lift doors are shut.")])
        R(EP, v, n, when=[In(lobby)],
          do=[Msg("You swing out onto the service ladder."), Goto(shaft)])
    for v, n in (("go", "down"), ("climb", "down"), ("climb", "ladder")):
        R(EP, v, n, when=[In(shaft)],
          do=[Msg("You climb. Forty floors of rungs, slick and hot, the heat rising to meet "
                  "you. Halfway down your arms stop burning and go numb, which is worse. At "
                  "last a maintenance hatch, and you drop out of it into the night air."),
              Score(5), Goto(plaza)])
    R(EP, "jump", when=[In(shaft)],
      do=[Die("You let go. It's a long way down, and the burning car breaks your fall the "
              "way it breaks everything.")])
    R(EP, "jump", when=[In(lobby), Flag("doors_open")],
      do=[Die("You step into the shaft. Forty floors give you time to regret it.")])
    # --- the tunnels
    for v in ("examine", "open", "search"):
        if v == "search":
            continue
        R(EP, v, "crate", when=[In(tunnels), NoFlag("crate_open")],
          do=[Msg("Among coils of hose and dead torches you find one useful thing: a "
                  "{hi}flare{lo}, the old chemical kind, still sealed."),
              Set("crate_open"), Put("flare", tunnels)])
    R(EP, "open", "crate", when=[In(tunnels)], do=[Msg("Just hoses and dead torches now.")])
    for v in ("swim", "touch", "drink"):
        R(EP, v, when=[In(tunnels)],
          do=[Die("The current that has been humming in the water all night finds a way "
                  "home through you.")])
    # --- the flare
    R(EP, "light", "flare", when=[Carry("flare"), NoFlag("flare_lit")],
      do=[Msg("You strike the cap. The flare spits into life, a furious pink star you can "
              "barely look at. It won't burn for long."), Set("flare_lit"), Cnt("flare", 6)])
    R(EP, "light", "flare", when=[Here("flare"), NoFlag("flare_lit")],
      do=[Msg("Pick it up first.")])
    R(EP, "light", "flare", when=[Flag("flare_lit")], do=[Msg("It's burning already.")])
    R(EP, "TURN", when=[Flag("flare_lit"), CntGt("flare", 0)], do=[Dec("flare")])
    R(EP, "TURN", when=[Flag("flare_lit"), CntEq("flare", 0)],
      do=[Msg("{p}The flare gutters, spits, and dies."), Clr("flare_lit"), Put("flare", "nowhere")])
    R(EP, "throw", "flare", when=[In(plaza), Carry("flare"), Flag("flare_lit"), NoFlag("drones_away")],
      do=[Msg("You hurl the flare over the barricade. It skitters across the stones, spitting "
              "pink fire, and every drone in the plaza dives after it like gulls after "
              "bread. The road east is dark."),
          Set("drones_away"), Clr("flare_lit"), Put("flare", "nowhere"), Score(10)])
    R(EP, "throw", "flare", when=[Carry("flare"), NoFlag("flare_lit")],
      do=[Msg("Unlit, it's just a stick. {hi}Light{lo} it first.")])
    # --- the plaza
    for v, n1, n2 in (("hack", "horse", None), ("use", "deck", "horse"), ("hack", "deck", "horse")):
        R(EP, v, n1, n2, when=[In(plaza), Carry("deck"), NoFlag("drones_away")],
          do=[Msg("You find the Horse's control channel. You wrote it; you know where you "
                  "left the back door. One command, and forty metres of neon stallion rear up "
                  "over the square, hooves kicking at the smoke, mane streaming fire. Every "
                  "drone in the plaza swings its light onto it. The road east is dark."),
              Set("drones_away"), Score(10)])
        R(EP, v, n1, n2, when=[In(plaza), NotCarry("deck")],
          do=[Msg("You'd need your deck to talk to it.")])
    R(EP, "go", "east", when=[In(plaza), NoFlag("drones_away")],
      do=[Msg("You break cover. Three searchlights swing together and pin you against the "
              "barricade, and a drone says, terribly politely: \"CITIZEN OF TROY. LIE "
              "DOWN.\" You throw yourself back into the shadows before it decides what you "
              "are. Those lights need to be pointed somewhere else.")])
    R(EP, "go", "east", when=[In(plaza)],
      do=[Msg("You run, bent double, while the drones stare at the light."), Cont()])
    R(EP, "go", "west", when=[In(plaza)], do=[Msg("Fire. The whole west side of the square is fire.")])
    R(EP, "go", "up", when=[In(plaza)], do=[Msg("Forty floors. You are not going back up.")])
    # --- the docks
    R(EP, "talk", "eurylochus",
      do=[Msg("\"The others are below. Polites, Elpenor, all of us that are left. We kept "
              "the engines warm.\" He looks past you at the burning tower. \"Did it work, "
              "boss?\" You don't answer. He knows.")])
    for v, n in (("board", None), ("board", "ship"), ("go", "in"), ("go", "ship"), ("climb", "ship"),
                 ("jump", None), ("jump", "ship")):
        R(EP, v, n, when=[In(docks)],
          do=[Score(10),
              Msg("You jump the gap onto the deck. Eurylochus slaps the hull twice and the "
                  "engines answer, a deep hum you feel in your teeth. The ship slides out "
                  "between the burning wrecks into the black water.{p}"
                  "Behind you Troy lights the sky from one horizon to the other. Ten years "
                  "of war, and it ended with a program you wrote in four nights.{p}"
                  "Ahead, somewhere past the edge of every map, is Ithaca. Penelope. The "
                  "boy, who won't be a boy any more.{p}You are going home."),
              Msg("{p}{hi}End of Episode I.{lo}"), Episode(2)])
    R(EP, "wait", do=[Msg("Time passes. Somewhere, something burns.")])
    R(EP, "smell", do=[Msg("Smoke. Everything smells of smoke.")])
    # --- PALLAS
    R(EP, "talk", "pallas", do=[Msg("PALLAS, in your ear, dry as a library: \"I'm here. "
                                    "I'm always here. Say {hi}hint{lo} when you need me.\"")])
    hints = [
        ([In(hall), NoFlag("deck_free")], "Your deck is still cabled to the terminal. Unplug it. You'll need it."),
        ([In(hall), NotCarry("deck")], "Take your deck."),
        ([In(hall), NoFlag("mask_on"), NoFlag("locker_open")],
         "The smoke to the north will kill you. Guards keep their gear in lockers."),
        ([In(hall), NoFlag("mask_on")], "Wear the respirator."),
        ([In(hall)], "North, to the lifts. The tunnels to the east hold something too, if you're curious."),
        ([In(lobby), NoFlag("doors_open")], "That maintenance panel speaks a language your deck knows. Hack it."),
        ([In(lobby)], "Down the ladder."),
        ([In(shaft)], "Down. Don't look down. Well. Look down a little."),
        ([In(tunnels), NoFlag("crate_open")], "That crate. Look inside."),
        ([In(tunnels)], "A flare is a small sun. Small suns are good for blinding things."),
        ([In(plaza), NoFlag("drones_away")],
         "The drones chase light. Give them something brighter than you. You built that Horse: it still listens to you."),
        ([In(plaza)], "East, now, while they're looking the other way."),
        ([In(docks)], "Board the ship."),
    ]
    for cond, text in hints:
        R(EP, "hint", when=cond, do=[Msg("PALLAS, in your ear: \"" + text + "\"")])
