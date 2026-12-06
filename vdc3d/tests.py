#!/usr/bin/env python3
"""VDC3D's tests.

  tests.py              the quick ones, without an emulator (a minute or so)
  tests.py --vice       also in x128 (monitor on port 6512): the VDC's
                        picture of three poses, pixel by pixel against ref.py
  tests.py NAME ...     only the tests whose names contain NAME

The quick ones:
- layout: the program's parts where the memory map needs them;
- render: the 6502 renderer against ref.py over random poses (sim.py);
- the whole program in c128sim.py, a small C128 (two RAM banks, the VDC):
  the start-up, the picture the VDC shows in each F1 mode, the game.
Build first (build.sh).
"""
import math
import os
import random
import re
import subprocess
import sys
import time

import gen
import ref
from c128sim import C128, font_byte

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = []
VIEW = gen.VW * gen.VH
F1, F3 = (0, 4), (0, 5)
FIRE, UP, LEFT = 16, 1, 4
MODES = ["RUNS  ", "WAIT  ", "NOWAIT", "BLANK ", "BLANK+"]
NDRONES = sum(1 for o in gen.OBJ if o[2] in gen.DRONES)


def test(fn):
    TESTS.append(fn)
    return fn


class Fail(Exception):
    pass


def check(cond, msg):
    if not cond:
        raise Fail(msg)


# --- machines, booted once and saved --------------------------------------
_saved = {}


def booted():
    m = C128()
    if "boot" not in _saved:
        m.boot()
        _saved["boot"] = m.save()
    m.load(_saved["boot"])
    return m


def playing():
    """A new game, from the main loop: state 0, nothing pressed."""
    m = booted()
    if "play" not in _saved:
        if m.peek("state") == 3:                    # the title: fire starts
            m.joy = FIRE
            m.frames(1)
            m.joy = 0
        m.frames(1)
        check(m.peek("state") == 0, "no game after fire on the title")
        m.poke("animoff", 1)                        # colours at phase 0, as ref.py's
        _saved["play"] = m.save()
    m.load(_saved["play"])
    return m


def calm(m):
    """Every drone back where the game starts it, asleep."""
    for name in ("OBJXL", "OBJXH", "OBJYL", "OBJYH"):
        m.poke(name, *m.peek(name + "0", gen.MAXOBJ))
    m.poke("OBJAW", *[0] * gen.MAXOBJ)


def pose(m, x, y, a):
    px, py = round(x * 256), round(y * 256)
    m.poke("posx", px & 255, px >> 8, py & 255, py >> 8, a & 255, a >> 8)
    return px, py


def set_mode(m, mode):
    """F1 until the mode is 'mode', a press and a release a time."""
    for _ in range(5):
        if m.peek("xmode") == mode:
            return
        m.keys = {F1}
        m.frames(1)
        m.keys = set()
        m.frames(1)
    raise Fail(f"F1 never reached mode {mode}")


def objects(m):
    """The objects as the program has them: x, y, type, awake, frames left."""
    p = {n: m.peek(n, gen.MAXOBJ) for n in ("OBJXL", "OBJXH", "OBJYL", "OBJYH", "OBJT",
                                            "OBJAW", "OBJTM")}
    return [(p["OBJXL"][i] | p["OBJXH"][i] << 8, p["OBJYL"][i] | p["OBJYH"][i] << 8,
             p["OBJT"][i], p["OBJAW"][i], p["OBJTM"][i]) for i in range(gen.MAXOBJ)]


def view_diff(m, px, py, a, objs=None, firing=False, anim=0, swph=0, floor=None):
    """Cells of the shown view, codes and attributes, unlike ref.py's."""
    codes, attrs = m.shown()
    rbuf, rattr = ref.frame(px, py, a, objs, firing, anim, swph, floor)
    bad = [i for i in range(VIEW) if codes[i] != rbuf[i]]
    bada = [i for i in range(VIEW) if attrs[i] != rattr[i]]
    return bad, bada


def far_poses(n, seed=7):
    """Open cells more than 7 cells from every drone (they stay asleep),
    the last one looking at the nearest drone."""
    rnd, out = random.Random(seed), []
    while len(out) < n:
        cx, cy = rnd.randrange(1, 31), rnd.randrange(1, 31)
        if gen.MAP[cy * 32 + cx]:
            continue
        x, y = cx + 0.5, cy + 0.5
        if min(max(abs(int(x) - int(ox / 256)), abs(int(y) - int(oy / 256)))
               for ox, oy, t in gen.OBJ if t in gen.DRONES) <= 7:
            continue
        a = rnd.randrange(2048)
        if len(out) == n - 1:                       # face a drone, if one shows
            px, py = round(x * 256), round(y * 256)
            for ox, oy, t in gen.OBJ:
                a = round(math.atan2(oy - py, ox - px) / (2 * math.pi) * 2048) % 2048
                rb, ra = ref.frame(px, py, a)
                wb, wa = ref.render(px, py, a)
                if sum(rb[i] != wb[i] for i in range(VIEW - gen.VW * 8)) > 4:
                    break
            else:
                continue
        out.append((x, y, a))
    return out


def m_pal():
    from c128sim import labels
    return labels()["PAL"]


# --- the tests ----------------------------------------------------------------
@test
def layout():
    """The memory map: code below $4000 (the RAM the two banks share), the
    tables loaded by $CFFF, variables and buffers where the program puts them."""
    seg = {}
    for line in open(os.path.join(HERE, "vdc3d.map")):
        p = line.split()
        if len(p) == 5 and re.fullmatch(r"[0-9A-F]{6}", p[1] or ""):
            seg[p[0]] = (int(p[1], 16), int(p[2], 16))
    code, tables, bss, banked = seg["CODE"], seg["TABLES"], seg["BSS"], seg["BANKED"]
    check(code[1] < 0x4000, f"code ends at ${code[1]:04X}, not below $4000")
    check(code[1] < tables[0], "code and tables overlap")
    check(bss[1] < gen.FLDIST, "variables run into the tables made at the start")
    check(gen.FLDIST + (gen.FLTAB - 1) * 256 <= gen.SQADDR and gen.SQADDR + 0x800 <= m_pal(),
          "the tables made at the start overlap, or run into the palette page")
    check(tables[1] <= 0xCFFF, f"tables end at ${tables[1]:04X}, after $CFFF")
    check(bss[1] < 0x1C00, f"variables end at ${bss[1]:04X}, into the program")
    check(0xE000 <= banked[0] and banked[1] < 0xFF00, "frame buffers outside $E000-$FEFF")
    return f"code ${code[0]:04X}-${code[1]:04X} ({0x3FFF - code[1]} bytes free), " \
           f"tables to ${tables[1]:04X} ({0xCFFF - tables[1]} free)"


@test
def render():
    """The 6502 renderer against ref.py, 25 random poses (sim.py)."""
    import sim
    rnd, mpu, cycles = random.Random(1), sim.machine(), []
    for _ in range(25):
        while True:
            px, py = rnd.randrange(256, 31 * 256), rnd.randrange(256, 31 * 256)
            if gen.MAP[(py >> 8) * 32 + (px >> 8)] == 0:
                break
        a = rnd.randrange(2048)
        good, cyc = sim.compare(px, py, a, mpu, verbose=False)
        check(good, f"pose {px / 256:.3f} {py / 256:.3f} {a} differs from ref.py")
        cycles.append(cyc)
    return f"25/25 identical, rays {min(cycles)}-{max(cycles)} cycles"


@test
def floor_render():
    """The same for each floor (F3): none, wide tiles, fine ones, with the
    ceiling; and what each costs."""
    import sim
    mpu, out = sim.machine(), []
    for mode, name in enumerate(gen.FLMODES):
        rnd, cycles, lines = random.Random(5), [], 0
        for _ in range(15):
            while True:
                px, py = rnd.randrange(256, 31 * 256), rnd.randrange(256, 31 * 256)
                if gen.MAP[(py >> 8) * 32 + (px >> 8)] == 0:
                    break
            a = rnd.randrange(2048)
            good, cyc = sim.compare(px, py, a, mpu, verbose=False, mode=mode)
            check(good, f"floor {name.strip()}: pose {px / 256:.3f} {py / 256:.3f} {a} differs")
            cycles.append(cyc)
            buf, _ = ref.render(px, py, a, mode)
            lines += sum(1 for c in buf if gen.FLOORCH0 <= c < gen.FLOORCH0 + 16)
        check((lines > 0) == (mode > 0), f"floor {name.strip()}: {lines} line cells")
        out.append(f"{name.strip()} {sum(cycles) // len(cycles)} cycles")
    sim.floor(mpu, gen.FLOORDEF)
    return ", ".join(out)


@test
def startup():
    """After the start: both banks hold the tables, the VDC its character sets
    and the HUD."""
    m = booted()
    check(m.mem.io[0x506] == 0x07, "$D506: the bottom 16 KB not shared")
    lo = m.L["MAP"] & 0xFF00
    if lo < 0x4000:
        lo = 0x4000
    b0, b1 = m.mem.ram[0][lo:0xD000], m.mem.ram[1][lo:0xD000]
    check(b0 == b1, "bank 1's tables differ from bank 0's")
    v = m.vdc.ram
    for code in range(128):                         # the 3D characters
        want = gen.char_rows(code) + [0] * 8
        got = list(v[0x3000 + code * 16:0x3000 + code * 16 + 16])
        check(got == want, f"alternate character {code} wrong")
    for code in range(gen.TRIM0, 256):              # the trim's
        want = gen.TRIMCH[(code - gen.TRIM0) * 8:(code - gen.TRIM0) * 8 + 8] + [0] * 8
        got = list(v[0x3000 + code * 16:0x3000 + code * 16 + 16])
        check(got == want, f"trim character {code} wrong")
    for i in range(65 * 16):                        # the HUD font, from the ROM's
        check(v[0x3800 + i] == font_byte(i), "the HUD font is not the ROM font")
    for k in range(16):                             # the floor's lines
        code = gen.FLOORCH0 + k
        want = gen.FLOORCH[k * 8:k * 8 + 8] + [0] * 8
        got = list(v[0x3000 + code * 16:0x3000 + code * 16 + 16])
        check(got == want, f"floor character {code} wrong")
    r0 = m.mem.ram[0]                               # the tables made at the start
    for k, want in enumerate(([q & 255 for q in gen.SQ1], [q >> 8 for q in gen.SQ1],
                              [q & 255 for q in gen.SQ2], [q >> 8 for q in gen.SQ2])):
        a0 = gen.SQADDR + k * 0x200
        check(list(r0[a0:a0 + 512]) == want, f"quarter squares, table {k}: wrong")
    a0 = gen.FLDIST
    check(list(r0[a0:a0 + (gen.FLTAB - 1) * 256]) ==
          [gen.RECIP[d >> 2] for d in range(256, gen.FLTAB * 256)], "FLDIST is not RECIP's")
    mos = [0x00, 0xF0, 0x0F, 0xFF]
    for code in range(256):                         # the mosaic set
        want = []
        for pair in range(4):
            want += [mos[code >> (2 * pair) & 3]] * 2
        got = list(v[0x2000 + code * 16:0x2000 + code * 16 + 16])
        check(got == want + [0] * 8, f"mosaic character {code} wrong")
    codes, attrs = m.shown()
    check(m.text(20, codes) == "-" * 80, "the HUD's top line")
    check("HEALTH 100" in m.text(21, codes), "the HUD's health")
    check(m.peek("state") == 3, "not on the title")
    return f"mode {MODES[m.peek('xmode')].strip()}"


def mode_test(mode):
    def fn():
        m = playing()
        set_mode(m, mode)
        check(m.peek("xmode") == mode, "mode not set")
        out = []
        for x, y, a in far_poses(3):
            px, py = pose(m, x, y, a)
            calm(m)
            m.frames(4)
            bad, bada = view_diff(m, px, py, a)
            check(not bad and not bada,
                  f"pose {x} {y} {a}: {len(bad)} codes, {len(bada)} attributes differ")
            check(not any(m.peek("OBJAW", gen.MAXOBJ)), "a drone woke up: the pose is too near")
            out.append(f"{x} {y} {a}")
        check(f"F1 MODE: {MODES[mode]}" in m.text(22), "the HUD doesn't show the mode")
        boot = booted()
        check(m.vdc.ram[0x2000:0x4000] == boot.vdc.ram[0x2000:0x4000],
              "the character sets changed: a write went astray")
        return "view = ref.py at " + ", ".join(out)
    fn.__name__ = f"mode_{MODES[mode].strip().lower().replace('+', 'plus')}"
    fn.__doc__ = f"F1 to {MODES[mode].strip()}; the VDC shows exactly ref.py's frame, poses far from the drones."
    return fn


for _mode in (3, 4, 0, 1, 2):
    test(mode_test(_mode))


@test
def modes_cycle():
    """F1 goes BLANK, BLANK+, RUNS, WAIT, NOWAIT, BLANK, one step a press, and
    the picture stays right across the switches."""
    m = playing()
    x, y, a = far_poses(1, seed=3)[0]
    px, py = pose(m, x, y, a)
    calm(m)
    seen = []
    for _ in range(5):
        seen.append(m.peek("xmode"))
        m.keys = {F1}
        m.frames(1)
        m.keys = set()
        m.frames(3)
        bad, bada = view_diff(m, px, py, a)
        check(not bad and not bada, f"after F1 to mode {m.peek('xmode')}: the view differs")
    check(seen == [3, 4, 0, 1, 2] and m.peek("xmode") == 3, f"modes went {seen}")
    return "3 4 0 1 2 3"


@test
def floor():
    """F3 goes through the floors, one step a press; in each the VDC shows
    ref.py's frame and the HUD its name. The same from outside ($033D)."""
    m = playing()
    seen = []
    poses = far_poses(2, seed=11)
    for _ in range(4):
        m.keys = {F3}
        m.frames(1)
        m.keys = set()
        mode = m.peek("flmode")
        seen.append(mode)
        for x, y, a in poses:
            px, py = pose(m, x, y, a)
            calm(m)
            m.frames(4)
            bad, bada = view_diff(m, px, py, a, floor=mode)
            check(not bad and not bada, f"floor {mode}, pose {x} {y} {a}: {len(bad)} codes, "
                                        f"{len(bada)} attributes differ")
        check(f"F3 FLOOR: {gen.FLMODES[mode]}" in m.text(22), f"floor {mode}: the HUD's name")
    want = [(gen.FLOORDEF + k) % 4 for k in range(1, 5)]
    check(seen == want, f"floors went {seen}, not {want}")
    x, y, a = poses[0]
    px, py = pose(m, x, y, a)
    for mode in (2, 0, 3, 1):
        m.mem.ram[0][0x033D] = mode + 1
        m.frames(5)
        check(m.peek("flmode") == mode and m.mem.ram[0][0x033D] == 0, f"$033D: floor {mode} not set")
        bad, bada = view_diff(m, px, py, a, floor=mode)
        check(not bad and not bada, f"$033D floor {mode}: the view differs")
    return "F3: " + " ".join(gen.FLMODES[k].strip() for k in seen)


@test
def flash_light():
    """A shot lights the walls: for the two frames of the muzzle flash they
    have the shade a step brighter (and the floor's lines with them), then
    they are as before. In RUNS, where the frame drawn is the frame shown."""
    m = playing()
    set_mode(m, 0)
    px, py = pose(m, 12.5, 10.5, 0)             # the hall, along its north wall
    calm(m)
    m.frames(2)
    bad, bada = view_diff(m, px, py, 0)
    check(not bad and not bada, "before the shot: the view differs")
    def walls():                                # each column's colour and the
        codes, attrs = m.shown()                # character just above the horizon
        return [(attrs[c], codes[9 * gen.VW + c]) for c in range(gen.VW)]

    dark, lit = walls(), []
    m.joy = FIRE
    for k in range(4):
        m.frames(1)
        m.joy = 0
        firing = m.peek("flash") != 0
        bad, bada = view_diff(m, px, py, 0, firing=firing)
        check(not bad and not bada, f"frame {k} of the shot: {len(bad)} codes, {len(bada)} "
                                    f"attributes differ")
        lit.append(sum(1 for c, w in enumerate(walls()) if w != dark[c]))
        check(firing == (k < 2), f"frame {k}: flash {m.peek('flash')}")
    check(lit[0] > 20 and lit[1] == lit[0] and lit[2] == 0 and lit[3] == 0,
          f"columns with another shade, frame by frame: {lit}")
    check(m.peek("ammo") == 49, f"ammo {m.peek('ammo')} after one shot")
    return f"{lit[0]} columns brighter for 2 frames"


def face_drone(m, k=0, dist=2.0):
    """Stand dist cells west of drone k, facing it (east)."""
    ox, oy, _ = gen.OBJ[k]
    return pose(m, ox / 256 - dist, oy / 256, 0)


@test
def title():
    """The start: the title over the view, which turns; fire starts the game
    (no shot fired), the clock at zero."""
    m = booted()
    check(m.peek("state") == 3, "no title at the start")
    m.poke("animoff", 1)
    pal = gen.pal_frame(0)
    a0 = m.peekw("ang")
    m.frames(6)
    check(m.peekw("ang") == (a0 + 18) % 2048, "the view doesn't turn")
    codes, attrs = m.shown()
    for (w, h, pc, pa), row in gen.TITLE:           # every picture, cell by cell
        col = (gen.VW - w) // 2
        for i in range(w * h):
            cx, cy = divmod(i, h)
            if pc[i]:
                at = (row + cy) * gen.VW + col + cx
                check(codes[at] == pc[i] and attrs[at] == pal.get(pa[i], pa[i]),
                      f"title picture at row {row}: cell {cx},{cy} wrong")
    check("HOSTILE" in m.text(gen.TITLE[1][1], codes), "the title's line")
    check("PRESS SPACE OR FIRE TO START" in m.text(24, codes), "the title's message")
    check("TIME 0000" in m.text(21, codes), "the clock runs on the title")
    m.joy = FIRE
    m.frames(3)
    check(m.peek("state") == 0 and m.peek("ammo") == 50, "fire: no game, or a shot")
    m.joy = 0
    m.frames(2)
    codes, _ = m.shown()
    check("PRESS SPACE" not in m.text(24, codes), "the message stays")
    check("HOSTILE" not in m.text(gen.TITLE[1][1], codes), "the title stays")
    return "turns 3 a frame; fire starts"


@test
def clock():
    """TIME counts the seconds of play on the HUD, and stops at the end."""
    m = playing()
    m.frames(60)
    secs = m.peekw("secs")
    want = m.clk // 2_000_000                       # c128sim's time of day
    check(secs >= want - 2 and secs > 0, f"{secs} seconds after about {want}")
    shown = m.text(21)                              # (the frame on show was drawn
    check(any(f"TIME {s:04d}" in shown              # a moment ago: a second may
              for s in (secs, secs - 1)), "the HUD's TIME")     # just have passed)
    m.poke("state", 1)                              # the game over: it stops
    m.frames(40)
    check(m.peekw("secs") == secs, "the clock runs after the game")
    return f"{secs} s in 60 frames"


@test
def animation():
    """The colours that move, frame by frame against ref.py (in RUNS the frame
    drawn is the one shown): a drone waking up, its lights and eye; then shot
    down, the explosion growing and fading; the muzzle flash flickering."""
    m = playing()
    m.poke("animoff", 0)
    set_mode(m, 0)
    px, py = face_drone(m, dist=3.0)                # near enough to wake it

    def same(what):
        bad, bada = view_diff(m, px, py, 0, objects(m), m.peek("flash") != 0, m.peek("anim"))
        check(not bad and not bada, f"{what}, anim {m.peek('anim')}: {len(bad)} codes, "
                                    f"{len(bada)} attributes differ from ref.py")
    phases, eyes = set(), set()
    for _ in range(12):
        m.frames(1)
        same("drone")
        phases.add(m.peek("anim"))
        eyes.add(m.peek("OBJAW"))
    check(len(phases) >= 8 and eyes == {1}, "the drone isn't awake, or anim doesn't run")
    m.joy = FIRE
    for _ in range(60):
        m.frames(1)
        if m.peek("OBJT") == 2:
            break
    m.joy = 0
    sizes, colours = [], set()
    while m.peek("OBJT") == 2:
        m.frames(1)
        if m.peek("OBJT") != 2:
            break
        same(f"explosion, {m.peek('OBJTM')} frames left")
        _, attrs = m.shown()
        boom = [i for i in range(VIEW) if attrs[i] in (13, 12) and i // gen.VW < 14]
        sizes.append(len(boom))
        colours |= {attrs[i] for i in range(VIEW)}
    check(len(sizes) >= 4 and sizes[-1] < sizes[0] or max(sizes) > sizes[0],
          f"the explosion doesn't change: {sizes}")
    m.joy = UP                                      # walking: the gun sways
    sway = set()
    for _ in range(14):
        m.frames(1)
        sway.add(m.peek("swph") >> 1)
        bad, bada = view_diff(m, m.peekw("posx"), m.peekw("posy"), m.peekw("ang"), objects(m),
                              m.peek("flash") != 0, m.peek("anim"), m.peek("swph"))
        check(not bad and not bada, f"walking, sway {m.peek('swph')}: the view differs")
    m.joy = 0
    for _ in range(10):                             # still: back to the middle
        m.frames(1)
    check(len(sway) >= 6 and m.peek("swph") == 0, f"sway {sorted(sway)}, then {m.peek('swph')}")
    return f"{len(phases)} phases, explosion cells {sizes}, sway {sorted(sway)}"


@test
def shoot():
    """Fire at a drone two cells ahead: three hits, it explodes, the
    explosion burns out; the ammo and the HUD count it."""
    m = playing()
    face_drone(m)
    m.joy = FIRE
    for f in range(60):
        m.frames(1)
        if m.peek("OBJT") != 1:
            break
    m.joy = 0
    check(m.peek("OBJT") == 2, f"drone 0 not exploding after {f + 1} frames")
    check(m.peek("left") == NDRONES - 1, "drones left")
    shots = 50 - m.peek("ammo")
    check(shots == 3, f"{shots} shots for three hits")
    m.frames(gen.BOOM_TIME + 2)
    check(m.peek("OBJT") == 0, "the explosion doesn't burn out")
    check("DRONES 07" in m.text(21), "the HUD doesn't count the drone")
    check("AMMO 047" in m.text(21), "the HUD doesn't count the shots")
    return f"down in {f + 1} frames"


@test
def heavy():
    """A heavy drone takes five hits, not three, and goes up like the rest."""
    m = playing()
    k = next(i for i, o in enumerate(gen.OBJ) if o[2] == 3)
    face_drone(m, k, dist=2.0)
    m.joy = FIRE
    for f in range(90):
        m.frames(1)
        if m.peek("OBJT", k + 1)[k] != 3:
            break
    m.joy = 0
    check(m.peek("OBJT", k + 1)[k] == 2, f"heavy drone {k} not exploding after {f + 1} frames")
    check(50 - m.peek("ammo") == gen.HEAVY_HP, f"{50 - m.peek('ammo')} shots for {gen.HEAVY_HP} hits")
    check(m.peek("left") == NDRONES - 1, "drones left")
    return f"down in {f + 1} frames, {gen.HEAVY_HP} shots"


@test
def death_and_restart():
    """Next to an awake drone with 1 health, back to it and firing at a wall:
    dead, the message. Fire still held does nothing; let go and pressed, it
    starts a new game without firing a shot."""
    m = playing()
    ox, oy, _ = gen.OBJ[0]
    pose(m, ox / 256 - 1.2, oy / 256, 1024)
    m.poke("health", 1)
    m.joy = FIRE
    for f in range(400):
        m.frames(1)
        if m.peek("state"):
            break
    check(m.peek("state") == 1, "still alive after 400 frames")
    m.frames(3)
    check(m.peek("state") == 1, "a new game while fire was still held")
    check("YOU ARE DEAD" in m.text(24), "no message")
    m.joy = 0
    m.frames(1)
    m.joy = FIRE
    m.frames(3)
    check(m.peek("state") == 0 and m.peek("health") == 100 and m.peek("left") == NDRONES,
          "no new game")
    check(m.peek("ammo") == 50, "the press that started the game fired")
    m.joy = 0
    m.frames(2)
    check("YOU ARE DEAD" not in m.text(24), "the message stays")
    return f"dead after {f + 1} frames"


@test
def station_clear():
    """The last drone down: the station is clear, the message says so."""
    m = playing()
    m.poke("left", 1)
    face_drone(m)
    m.joy = FIRE
    for f in range(60):
        m.frames(1)
        if m.peek("state"):
            break
    m.joy = 0
    check(m.peek("state") == 2, "not clear")
    m.frames(2)
    check("STATION CLEAR" in m.text(24), "no message")
    m.frames(gen.BOOM_TIME)
    check(m.peek("OBJT") == 0, "the last explosion stays on the screen")
    return m.text(24).strip()


@test
def walls():
    """Forward into the walls and turning: the player never enters a wall
    (nor comes nearer than its radius)."""
    m = playing()
    r = gen.RADIUS
    for joy, n in ((UP, 60), (LEFT, 40), (UP, 60), (UP | LEFT, 80)):
        m.joy = joy
        for _ in range(n):
            m.frames(1)
            px, py = m.peekw("posx"), m.peekw("posy")
            for dx in (-r + 1, r - 1):
                for dy in (-r + 1, r - 1):
                    cx, cy = (px + dx) >> 8, (py + dy) >> 8
                    check(not gen.MAP[cy * 32 + cx], f"in a wall at {px / 256:.2f} {py / 256:.2f}")
    m.joy = 0
    return f"ended at {px / 256:.2f} {py / 256:.2f}, angle {m.peekw('ang')}"


# --- in x128 ------------------------------------------------------------------
def vice_tests():
    """Start the x128 on port 6512 with vdc3d.prg; check.py three poses in
    BLANK, BLANK+ and RUNS; stop it."""
    env = dict(os.environ)
    for k in ("LD_LIBRARY_PATH", "GDK_PIXBUF_MODULE_FILE", "GDK_PIXBUF_MODULEDIR", "GTK_PATH",
              "GIO_MODULE_DIR", "GTK_IM_MODULE_FILE", "LOCPATH", "XDG_DATA_HOME"):
        env.pop(k, None)
    if env.get("XDG_DATA_DIRS_VSCODE_SNAP_ORIG"):
        env["XDG_DATA_DIRS"] = env["XDG_DATA_DIRS_VSCODE_SNAP_ORIG"]
    vice = subprocess.Popen(
        ["x128", "+saveres", "+warp", "-sound", "-remotemonitor",
         "-remotemonitoraddress", "ip4://127.0.0.1:6512", "+drive8truedrive", "-virtualdev8",
         "-autostartprgmode", "1", "-autostart", os.path.join(HERE, "vdc3d.prg")],
        env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ok = True
    try:
        time.sleep(12)
        import check as chk
        L = chk.labels()
        if "state" in L:                            # past the title, if there is one
            chk.mon(6512, [f"> {L['state']:04x} 00"])
        for mode in (3, 4, 0):
            chk.mon(6512, [f"> {L['xmode']:04x} {mode:02x}"])
            for x, y, a in far_poses(3):
                out = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"vdc3d_m{mode}_{a}.png")
                r = subprocess.run([sys.executable, os.path.join(HERE, "check.py"), "6512",
                                    str(x), str(y), str(a), out], capture_output=True, text=True,
                                   timeout=60)
                line = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-200:]
                good = r.returncode == 0
                ok &= good
                print(f"  {'ok  ' if good else 'FAIL'} x128 {MODES[mode].strip():6} {x} {y} {a}: {line.strip()}")
    finally:
        vice.kill()
        vice.wait()
    return ok


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    run = [t for t in TESTS if not args or any(a in t.__name__ for a in args)]
    failed = 0
    t00 = time.time()
    for t in run:
        t0 = time.time()
        try:
            note = t()
            print(f"ok   {t.__name__:18} {time.time() - t0:5.1f}s  {note or ''}")
        except Fail as e:
            failed += 1
            print(f"FAIL {t.__name__:18} {time.time() - t0:5.1f}s  {e}")
        except Exception as e:                      # noqa: BLE001
            failed += 1
            print(f"ERR  {t.__name__:18} {time.time() - t0:5.1f}s  {type(e).__name__}: {e}")
    if "--vice" in sys.argv:
        print("x128:")
        failed += not vice_tests()
    print(f"{len(run) - failed if failed <= len(run) else 0}/{len(run)} passed"
          f"{'' if not failed else f', {failed} failed'} in {time.time() - t00:.0f}s")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
