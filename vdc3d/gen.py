#!/usr/bin/env python3
"""VDC3D tables: the map, the ray tables, the 3D characters and the HUD.

Writes tables.s and tables.inc for the assembler. ref.py imports this module,
so the Python reference renderer and the C128 use the very same numbers.

Units:
- positions are 8.8 fixed point in map cells (high byte = cell);
- angles go from 0 to 2047 for a full turn, 0 = east (+x), growing towards
  +y (south on the map), so a larger angle is further to the right;
- distances are 8.8 cells; wall heights are half-heights in VDC scan lines,
  0..80 (the view is 20 character rows = 160 lines, the horizon in the
  middle).
"""
import math
import os
import sys

ANG = 2048
VW, VH = 80, 20                  # the view, in characters: one ray a column
HALF = VH // 2
HHMAX = HALF * 8                 # 80 lines from the horizon to the top
FOV = 64                         # horizontal field of view, degrees
DPX = (VW * 8 / 2) / math.tan(math.radians(FOV / 2))   # projection distance, pixels
LINE_PX = 2.16                   # a VDC scan line is about 2.16 pixels tall
K = 0.5 * DPX / LINE_PX * 256    # half-height (lines) = K / distance (8.8)
DMAX = 0x3FFF                    # largest delta distance (64 cells)
SEAMMIN = 12                     # no seams on walls lower than this (far away)
TURN = 32                        # angle units a frame
SPEED = 40                       # 1/256 cells a frame
RADIUS = 64                      # the player's radius, 1/256 cells

# --- the map -----------------------------------------------------------
# wall types: 1 hull (grey), 2 cyan, 3 green, 4 red, 5 yellow, 6 purple, 7 blue
HULL, CYAN, GREEN, RED, YELLOW, PURPLE, BLUE = range(1, 8)

ROOMS = [   # (x0, y0, x1, y1) interior, inclusive; wall colour; pillars
    ((1, 1, 8, 8), CYAN, [(4, 4), (5, 4), (4, 5), (5, 5)]),
    ((12, 1, 19, 6), GREEN, [(14, 3), (17, 3)]),
    ((23, 1, 30, 10), RED, [(26, 4), (27, 4), (26, 5), (27, 5), (26, 6), (27, 6)]),
    ((10, 10, 21, 21), HULL, [(12, 12), (19, 12), (12, 19), (19, 19),
                              (15, 15), (16, 15), (15, 16), (16, 16)]),
    ((1, 12, 8, 22), YELLOW, [(3, 14), (5, 14), (3, 17), (6, 19), (6, 20)]),
    ((23, 14, 30, 30), BLUE, [(25, 17), (28, 17), (25, 24), (28, 24)]),
    ((1, 25, 20, 30), PURPLE, [(6, 27), (11, 28), (16, 27)]),
]
CORRIDORS = [   # carved cells (x0, y0, x1, y1), inclusive
    (9, 4, 11, 4),      # cyan - green
    (20, 3, 22, 3),     # green - red
    (4, 9, 4, 11),      # cyan - yellow
    (15, 7, 16, 9),     # green - hall
    (26, 11, 26, 13),   # red - blue
    (22, 15, 22, 16),   # hall - blue
    (9, 16, 9, 16),     # hall - yellow
    (15, 22, 15, 24),   # hall - purple
    (3, 23, 3, 24),     # yellow - purple
    (21, 27, 22, 27),   # purple - blue
]
START = (11 * 256 + 128, 15 * 256 + 128, 0)     # in the hall, facing east


def make_map():
    m = [[HULL] * 32 for _ in range(32)]
    owner = {}
    for (x0, y0, x1, y1), colour, _ in ROOMS:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                m[y][x] = 0
                owner[(x, y)] = colour
    for x0, y0, x1, y1 in CORRIDORS:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                m[y][x] = 0
    # a wall takes the colour of the room it faces
    for y in range(32):
        for x in range(32):
            if m[y][x]:
                for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if (nx, ny) in owner:
                        m[y][x] = owner[(nx, ny)]
                        break
    for _, colour, pillars in ROOMS:
        for x, y in pillars:
            m[y][x] = colour
    for i in range(32):                    # the hull all round
        m[0][i] = m[31][i] = m[i][0] = m[i][31] = HULL
    return [v for row in m for v in row]


MAP = make_map()


# --- ray tables ----------------------------------------------------------
def delta(v):
    return DMAX if v * DMAX < 256 else min(DMAX, round(256 / v))


DX = [delta(abs(math.cos(2 * math.pi * a / ANG))) for a in range(ANG)]
DY = [delta(abs(math.sin(2 * math.pi * a / ANG))) for a in range(ANG)]
COLANG_S = [round(math.atan((c - (VW - 1) / 2) * 8 / DPX) * ANG / (2 * math.pi))
            for c in range(VW)]
COLANG = [a & (ANG - 1) for a in COLANG_S]
SQ1 = [(i * i) // 4 for i in range(512)]         # quarter squares: the program
SQ2 = [((i - 255) ** 2) // 4 for i in range(512)]  # makes them at its start, at
SQADDR = 0x1200                 # SQADDR: SQ1 low, SQ1 high, SQ2 low, SQ2 high
RECIP = [min(127, round(K / (4 * i + 2))) for i in range(4096)]
CORR = []   # 40 rows of 128: fisheye correction, column c and 79-c alike
for c in range(VW // 2):
    k = 1 / math.cos(COLANG_S[c] * 2 * math.pi / ANG)
    CORR.append([min(HHMAX, round(h * k)) for h in range(128)])

# --- shading ---------------------------------------------------------------
# wall type -> (bright, dark) VDC RGBI colours
COLOURS = {HULL: (15, 14), CYAN: (7, 6), GREEN: (5, 4), RED: (9, 8),
           YELLOW: (13, 12), PURPLE: (11, 10), BLUE: (3, 2)}
DGREY = 1
LEVELS = [44, 30, 20, 13, 8, 4]         # half-height thresholds, near to far


def level(h, side):
    lv = next((i for i, t in enumerate(LEVELS) if h >= t), len(LEVELS))
    return min(len(LEVELS), lv + side)


def shade(wtype, side, h):
    """(attribute, character base) for a wall of this type, side and height."""
    b, d = COLOURS.get(wtype, (15, 14))
    colour, pat = [(b, 0), (b, 1), (d, 0), (d, 1), (d, 2), (DGREY, 2), (DGREY, 3)][level(h, side)]
    return 0x80 | colour, pat * 32


# The gun's flash lights the walls: for two frames a wall has the shade one
# step brighter, the one of the half-height LIT[h]. Far walls stay as they are.
LITMIN = 13


def lit(h):
    lv = level(h, 0)
    return h if lv == 0 or h < LITMIN else LEVELS[lv - 1]


LIT = [lit(h) for h in range(HHMAX + 1)]

SHADE = [0] * 4096      # page (type*2+side): attributes at +h, bases at +128+h
for t in range(8):
    for s in range(2):
        for h in range(HHMAX + 1):
            a, base = shade(t, s, h)
            SHADE[(t * 2 + s) * 256 + h] = a
            SHADE[(t * 2 + s) * 256 + 128 + h] = base


# --- column templates -------------------------------------------------------
def kind(h, r):
    """Character kind for row r of a column with half-height h: 0 empty,
    1-7 top edge (k lines filled at the bottom), 8 full, 9-15 bottom edge
    (k-8 lines filled at the top)."""
    rm = r if r < HALF else VH - 1 - r
    fill = max(0, min(8, h - (HHMAX - 8) + 8 * rm))
    if fill in (0, 8):
        return fill
    return fill if r < HALF else 8 + fill


TMPL = [0] * (VH * 128)
for r in range(VH):
    for h in range(HHMAX + 1):
        TMPL[r * 128 + h] = kind(h, r)

# --- the 3D characters (VDC alternate set: 256 chars x 16 bytes) ------------
PATTERNS = [(0xFF, 0xFF), (0xEE, 0xBB), (0xAA, 0x55), (0x88, 0x22)]


def char_rows(code):
    p, s, k = code >> 5, (code >> 4) & 1, code & 15
    rows = []
    for line in range(8):
        filled = k == 8 or (1 <= k <= 7 and line >= 8 - k) or (k >= 9 and line < k - 8)
        edge = (1 <= k <= 7 and line == 8 - k) or (k >= 9 and line == k - 9)
        v = 0xFF if edge else (PATTERNS[p][line & 1] if filled else 0)
        rows.append(v & 0x7F if s else v)
    return rows


VCHARS = []                     # 8 lines a character; the VDC's other 8 are blank
for code in range(128):
    VCHARS += char_rows(code)

# The trim: a raised line (a full line, a blank one under it) across the
# walls at half their half-height, above and below the horizon, so walls
# show their perspective. A full wall character with the line at line j:
# alternate set TRIM0 + pattern * 8 + j.
TRIM0 = 224
TRIMMIN = 16                    # walls lower than this have no trim


def trim_rows(p, j):
    rows = [PATTERNS[p][line & 1] for line in range(8)]
    rows[j] = 0xFF
    if j < 7:
        rows[j + 1] = 0
    return rows


TRIMCH = [v for p in range(4) for j in range(8) for v in trim_rows(p, j)]

# --- the floor ---------------------------------------------------------------
# On its way to a wall a ray crosses the lines between the map's cells. Each
# crossing is a point of the floor's grid: at the half-height a wall there
# would have, below the horizon. So the floor's tiles are drawn with one
# character a crossing, a single line at the right height (the ceiling's the
# same, mirrored), in the colour of the column's wall. The lines far away are
# dotted. Alternate set FLOORCH0 + 8 * dotted + line.
FLOORCH0 = 193
FLFAR = 8                       # cells: no lines further than this (they
                                # would all share the row under the horizon)
FLDIST = 0x0700                 # the program's table of half-heights for the
FLTAB = 12                      # distances from 1 cell to FLTAB (RECIP's):
                                # the floor's and the walls'
FLFADE = 14                     # lines nearer the horizon than this are dotted
FLMODES = ["OFF ", "WIDE", "FINE", "BOTH"]      # F3: tiles of 2 cells, of 1,
FLOORDEF = 1                                    # of 2 with the ceiling's
FLOORCH = [0xFF if line == j else 0 for j in range(8) for line in range(8)] + \
          [0xAA if line == j else 0 for j in range(8) for line in range(8)]


def floor_cell(y):
    """A line y scan lines below the horizon: (row, character); the row is
    None when it is below the view."""
    if y >= HHMAX:
        return None, 0
    return HALF + (y >> 3), FLOORCH0 + (8 if y < FLFADE else 0) + (y & 7)


def ceil_cell(y):
    """... and its mirror image above."""
    if y >= HHMAX:
        return None, 0
    return HALF - 1 - (y >> 3), FLOORCH0 + (8 if y < FLFADE else 0) + 7 - (y & 7)


def floor_lines(mode):
    """(every n-th line, with the ceiling) for a floor mode."""
    return (0, False) if mode == 0 else (1 if mode == 2 else 2, mode == 3)


# --- the HUD (rows 20-24, main character set) -------------------------------


def sc(text):
    out = []
    for ch in text:
        o = ord(ch)
        out.append(o - 64 if 65 <= o <= 90 else (0 if ch == "@" else o))
    return out


HUD_LINES = [
    (1, "\x40" * 80),
    (13, "  HEALTH 100      AMMO 050      DRONES 08      TIME 0000"),
    (14, "  FPS 00    RAYS 00000 US    VDC 00000 US    F1 MODE: RUNS      F3 FLOOR: WIDE"),
    (6, "  W/S MOVE   A/D TURN   Q/E STRAFE   SPACE FIRE   F1 VDC MODE   F3 FLOOR"),
    (15, ""),
]
HUDS, HUDA = [], []
for colour, text in HUD_LINES:
    codes = [0x40] * 80 if text.startswith("\x40") else sc(text.ljust(80))
    HUDS += [0x80 | c for c in codes]       # the HUD font: alternate set 128-192
    HUDA += [0x80 | colour] * 80
_row = HUD_LINES[2][1]
HUD_FPS = 160 + _row.index("FPS") + 4          # offsets from the HUD's first cell
HUD_RAY = 160 + _row.index("RAYS") + 5
HUD_VDC = 160 + _row.index("VDC") + 4
HUD_MODE = 160 + _row.index("MODE:") + 6
HUD_FLOOR = 160 + _row.index("FLOOR:") + 7
_row = HUD_LINES[1][1]
HUD_HP = 80 + _row.index("HEALTH") + 7
HUD_AMMO = 80 + _row.index("AMMO") + 5
HUD_LEFT = 80 + _row.index("DRONES") + 7
HUD_TIME = 80 + _row.index("TIME") + 5
HUD_MSG = 320 + 2
MESSAGES = ["", "YOU ARE DEAD.  PRESS SPACE TO TRY AGAIN.",
            "STATION CLEAR!  EVERY DRONE IS DOWN.  PRESS SPACE TO PLAY AGAIN.",
            "PRESS SPACE OR FIRE TO START."]
MSGS = []
for m in MESSAGES:
    MSGS += [0x80 | c for c in sc(m.ljust(76))]

# --- sprites: mosaic pictures (main character set: 2x4 blocks a cell) -----
# A block is 4 pixels by 2 scan lines, about square on the screen. Each
# picture is pre-scaled to every size in SIZES (blocks across and down);
# cells are stored column by column (code, then attribute, per cell).
COS8 = [round(math.cos(2 * math.pi * a / ANG) * 127) & 255 for a in range(ANG)]
SIZES = [2, 3, 4, 6, 8, 10, 12, 16, 20, 24, 32, 40, 48]
DRONE_D = 0.55          # the drone's diameter, in cells


# --- colour animation ---------------------------------------------------------
# Sprite attributes go through a palette page (PAL, 256 bytes of RAM) as they
# are drawn. Colours 0-15 map to themselves; the indices from 16 on are the
# animated colours, set every frame from the frame counter (anim, 0-31) or
# for each object as it is drawn.
P_BAND_A, P_BAND_B, P_EYE, P_CORE, P_TIP = 16, 17, 18, 19, 20   # the drone
P_BOOM = 21                     # 21-24: the explosion, heart to edge
P_LOGO = 25                     # 25-30: the logo's rows
P_FLASH = 31                    # 31, 32: the muzzle flash's two colours
NPAL = 33
LOGO_ROWS = 6


def pal_frame(anim):
    """The animated colours set once a frame, anim = frame counter & 31."""
    q = (anim >> 2) & 3
    p = {P_BAND_A: (7, 3)[q & 1], P_BAND_B: (3, 7)[q & 1],     # lights round the band
         P_TIP: 13 if q == 0 else 1,                           # the antenna blinks
         P_FLASH: (13, 15)[anim & 1], P_FLASH + 1: (15, 13)[anim & 1]}
    hl = (anim >> 1) & 15                                       # a light down the logo
    for r in range(LOGO_ROWS):
        p[P_LOGO + r] = 15 if r == hl else 7 if abs(r - hl) == 1 or r < 2 else 6
    return p


PFRAME = sorted(pal_frame(0))   # the indices set once a frame
EYES = [(6, 7), (9, 15)]        # a drone's eye (ring, heart): asleep, awake
BOOM_FADE = [(9, 8, 1, 1), (9, 8, 1, 1), (12, 9, 8, 1), (13, 12, 9, 8), (13, 12, 9, 8),
             (15, 13, 12, 9), (15, 13, 12, 9)]     # by frames left, 0-6: heart to edge


def pal_object(t, aw=0, tm=0):
    """The colours set for each object as it is drawn."""
    if t != 2:                                      # the drones
        return {P_EYE: EYES[aw][0], P_CORE: EYES[aw][1]}
    return {P_BOOM + i: c for i, c in enumerate(BOOM_FADE[tm])}


def drone(u, v):
    """The maintenance drone: a grey sphere, a band of lights, one eye."""
    du, dv = u - 0.5, v - 0.5
    r = math.hypot(du, dv)
    if abs(du) < 0.035 and 0.0 <= v < 0.1:
        return P_TIP                                # antenna
    if r > 0.42:
        return None
    if r < 0.15:
        return P_CORE if r < 0.06 else P_EYE        # the eye
    if abs(dv) < 0.06:
        return (P_BAND_A, P_BAND_B)[int(u * 8) & 1]  # the band
    return 14 if dv < 0.12 else 1


def heavy(u, v):
    """The heavy drone: armoured, dark, a bar of lights above and below the
    eye and down its flanks (after an SDXL sketch, seed 6, redrawn in large
    areas for one colour a cell)."""
    du, dv = u - 0.5, v - 0.5
    r = math.hypot(du, dv)
    if abs(du) < 0.05 and -0.5 <= dv < -0.41:
        return P_TIP if dv < -0.46 else 1           # a fin, its light on top
    if r > 0.43:
        return None
    if r < 0.15:
        return P_CORE if r < 0.06 else P_EYE        # the eye
    if abs(du) < 0.15 and -0.35 < dv < -0.24:
        return P_BAND_A                             # the light bar above
    if abs(du) < 0.11 and 0.24 < dv < 0.34:
        return P_BAND_B                             # ... and below
    if 0.31 < abs(du) < 0.40 and abs(dv) < 0.11:
        return P_BAND_A if du < 0 else P_BAND_B     # the flanks
    if r > 0.30 and du + dv < -0.38:
        return 14                                   # light on the armour, top left
    return 1


COLOUR_PRIORITY = [P_CORE, P_TIP, P_EYE, P_BAND_A, P_BAND_B, 14, 1,
                   P_BOOM, P_BOOM + 3, P_BOOM + 1, P_BOOM + 2]


def mosaic(art, size):
    """art(u, v) at size x size blocks -> (w, h, codes, attrs), column-major."""
    w, h = (size + 1) // 2, (size + 3) // 4
    codes, attrs = [], []
    for cx in range(w):
        for cy in range(h):
            code, cols = 0, []
            for by in range(4):
                for bx in range(2):
                    X, Y = cx * 2 + bx, cy * 4 + by
                    c = art((X + 0.5) / size, (Y + 0.5) / size) if X < size and Y < size else None
                    if c is not None:
                        code |= 1 << (by * 2 + bx)
                        cols.append(c)
            colour = min(cols, key=COLOUR_PRIORITY.index) if cols else 0
            codes.append(code)
            attrs.append(colour if code else 0)
    return w, h, codes, attrs


def explosion(u, v):
    """A burst: white heart, yellow, then ragged orange and red."""
    du, dv = u - 0.5, v - 0.5
    r = math.hypot(du, dv)
    a = math.atan2(dv, du)
    edge = 0.36 + 0.09 * math.sin(7 * a) + 0.05 * math.sin(13 * a + 1.3)
    if r > edge:
        return None
    if r < 0.1:
        return P_BOOM
    if r < 0.2:
        return P_BOOM + 1
    return P_BOOM + 2 if r < edge - 0.08 else P_BOOM + 3


# A picture in art/ (drone.png, explosion.png) takes the place of the drawn
# one: img2mosaic.py turns it into every size, and its colours become the
# animated ones (art_remap). Without the file, the art above.
ART = os.path.join(os.path.dirname(os.path.abspath(__file__)), "art")
ART_KEEP = {"drone": [9, 13], "explosion": [15, 13], "heavy": [9, 13]}
ART_OPTS = {"dark_to": 1, "bg_tol": 20,  # dark outlines stay; a tight backdrop,
            "shadow": 0.35, "smooth": True,      # its shadow dropped; no speckle
            "aspect": None}                      # round on the screen, not in blocks


def art_remap(name):
    """A picture's plain colours -> the palette indices the game animates."""
    if name in ("drone", "heavy"):
        def remap(c, x, y):
            if c in (3, 6, 7):                          # cyan: lights in turn
                return (P_BAND_A, P_BAND_B)[(x >> 1) & 1]
            return {9: P_EYE, 13: P_TIP}.get(c, c)      # red: the eye, asleep or awake
        return remap
    return lambda c, x, y: {15: P_BOOM, 13: P_BOOM + 1, 12: P_BOOM + 2,
                            9: P_BOOM + 3, 8: P_BOOM + 3}.get(c, c)


def sprite(name, art):
    path = os.path.join(ART, name + ".png")
    if not os.path.exists(path):
        return [mosaic(art, n) for n in SIZES]
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    import img2mosaic
    return img2mosaic.sizes(path, SIZES, "vdc", remap=art_remap(name), keep=ART_KEEP[name],
                            **ART_OPTS)


SPR = sprite("drone", drone) + sprite("explosion", explosion) + sprite("heavy", heavy)  # by type
# half-height of a wall at the sprite's distance -> size index (255 = too small)
SIZEIDX = []
for h in range(128):
    want = DRONE_D * h      # blocks: diameter * 2h lines / 2 lines a block
    if want < 1.5:
        SIZEIDX.append(255)
    else:
        SIZEIDX.append(min(range(len(SIZES)), key=lambda i: abs(math.log(SIZES[i] / want))))

# the objects in the level: x, y (cells), type (1 drone, 3 heavy drone)
OBJECTS = [(14.5, 13.0, 1), (17.5, 18.5, 1), (6.5, 6.5, 3), (16.0, 4.5, 1),
           (24.5, 8.5, 3), (27.0, 21.0, 1), (9.0, 29.0, 3), (6.0, 16.0, 1)]
DRONES = (1, 3)
MAXOBJ = 16
OBJ = [(round(x * 256), round(y * 256), t) for x, y, t in OBJECTS]
DRONE_HP = 3
HEAVY_HP = 5
BOOM_TIME = 6           # frames an explosion lasts

# --- the weapon, drawn at the bottom of the view (blocks: 4 px x 2 lines) ---
WPAL = {"W": 15, "G": 14, "D": 1, "C": 7, "c": 6, "Y": 13, "O": 12, "R": 9,
        "w": P_FLASH + 1, "y": P_FLASH}           # the flash's flickering colours
WPRIO = [P_FLASH + 1, 15, P_FLASH, 13, 7, 6, 14, 1, 12, 9]
_GUN = """
..........CC..........
.........CWWC.........
.........cCCc.........
........DGccGD........
........DGccGD........
.......DGGccGGD.......
.......DGGCCGGD.......
......DGGGCCGGGD......
......DGGGGGGGGD......
.....DGGGGGGGGGGD.....
.....DGGGGWWGGGGD.....
....DGGGGGWWGGGGGD....
....DDGGGGGGGGGGDD....
...DDDDGGGGGGGGDDDD...
...DDDDDDDDDDDDDDDD...
..DDDDDDDDDDDDDDDDDD..
"""
_FLASH = """
..........y...........
......y...yy...y......
.......yy.ww.yy.......
........ywwwwy........
.....yyywwwwwwyyy.....
........ywwwwy........
.......yy.ww.yy.......
......y..ywwy..y......
"""


def grid(text):
    return [list(line) for line in text.strip("\n").split("\n")]


def pack(g, prio=WPRIO, pal=WPAL):
    """A block grid (rows of characters) -> (w, h, codes, attrs), column-major."""
    H, W = len(g), max(len(r) for r in g)
    w, h = (W + 1) // 2, (H + 3) // 4
    codes, attrs = [], []
    for cx in range(w):
        for cy in range(h):
            code, cols = 0, []
            for by in range(4):
                for bx in range(2):
                    X, Y = cx * 2 + bx, cy * 4 + by
                    ch = g[Y][X] if Y < H and X < len(g[Y]) else "."
                    if ch in pal:
                        code |= 1 << (by * 2 + bx)
                        cols.append(pal[ch])
            codes.append(code)
            attrs.append(min(cols, key=prio.index) if cols else 0)
    return w, h, codes, attrs


_blank = [list("." * 22) for _ in range(8)]
WPN = [pack(_blank + grid(_GUN)),
       pack(grid(_FLASH) + [list("".join(r).replace("C", "W", 2)) if i < 2 else list(r)
                             for i, r in enumerate(grid(_GUN))]),
       pack([["."] + r for r in _blank + grid(_GUN)])]     # half a cell to the right
# The gun sways while the player walks, half a cell a step (swph / 2):
SWAY = [0, 1, 2, 1, 0, -1, -2, -1]                      # half-cells from the middle
SWPIC = [2 if h & 1 else 0 for h in SWAY]               # the picture: 0 or 2 (shifted)
SWCOL = [h >> 1 for h in SWAY]                          # whole columns

MOVX = [round(math.cos(2 * math.pi * i / 256) * SPEED) & 255 for i in range(256)]
MOVY = [round(math.sin(2 * math.pi * i / 256) * SPEED) & 255 for i in range(256)]


# --- the title: pictures over the view, which turns slowly behind them ------
# The logo is mosaic blocks (main set), the lines are the HUD font (alternate
# set, opaque, so each line sits on a black band). Stored like the sprites:
# column by column, code 0 = nothing drawn there.
GLYPHS = {
    "V": ["X...X", "X...X", "X...X", "X...X", ".X.X.", ".X.X.", "..X.."],
    "D": ["XXXX.", "X...X", "X...X", "X...X", "X...X", "X...X", "XXXX."],
    "C": [".XXXX", "X....", "X....", "X....", "X....", "X....", ".XXXX"],
    "3": ["XXXX.", "....X", "....X", ".XXX.", "....X", "....X", "XXXX."],
}
LOGO_SCALE = 3                          # blocks a glyph pixel


def logo(word):
    s, gap = LOGO_SCALE, LOGO_SCALE
    width = len(word) * 5 * s + (len(word) - 1) * gap
    blocks = [[0] * width for _ in range(7 * s)]
    for i, ch in enumerate(word):
        for y, line in enumerate(GLYPHS[ch]):
            for x, px in enumerate(line):
                if px == "X":
                    for by in range(s):
                        for bx in range(s):
                            blocks[y * s + by][i * (5 * s + gap) + x * s + bx] = 1
    w, h = (width + 1) // 2, (7 * s + 3) // 4
    top = (h * 4 - 7 * s) // 2
    codes, attrs = [], []
    for cx in range(w):
        for cy in range(h):
            code = 0
            for r in range(4):
                for c in range(2):
                    y, x = cy * 4 + r - top, cx * 2 + c
                    if 0 <= y < 7 * s and x < width and blocks[y][x]:
                        code |= 1 << (2 * r + c)
            codes.append(code)
            attrs.append(P_LOGO + cy)       # a palette index a cell row
    return w, h, codes, attrs


def text_line(text, colour):
    text = f" {text} "
    return len(text), 1, [0x80 | c for c in sc(text)], [0x80 | colour] * len(text)


_logo = logo("VDC3D")
TITLE = [   # (picture, first row)
    (_logo, 1),
    (text_line("THE STATION'S MAINTENANCE DRONES HAVE TURNED HOSTILE.", 15), 14),
    (text_line(f"TAKE DOWN ALL {sum(1 for o in OBJECTS if o[2] in (1, 3))} OF THEM.", 13), 16),
]


# --- output -------------------------------------------------------------------
def emit(f, name, data, align=True):
    if align:
        f.write("        .align 256\n")
    f.write(f"{name}:\n")
    for i in range(0, len(data), 16):
        f.write("        .byte " + ",".join(f"${v & 255:02x}" for v in data[i:i + 16]) + "\n")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    tables = [
        ("MAP", MAP), ("DXL", [v & 255 for v in DX]), ("DXH", [v >> 8 for v in DX]),
        ("DYL", [v & 255 for v in DY]), ("DYH", [v >> 8 for v in DY]),
        # (SQ1, SQ2: the program makes them at its start - sqinit)
        ("RECIP", RECIP), ("CORR", [v for row in CORR for v in row]),
        ("SHADE", SHADE), ("VCHARS", VCHARS), ("COS8", COS8),     # (TMPL: ref.py's only)
        ("TRIMCH", TRIMCH),
    ]
    fl, ce = [floor_cell(y) for y in range(HHMAX + 1)], [ceil_cell(y) for y in range(HHMAX + 1)]
    small = [
        ("COLL", [a & 255 for a in COLANG]), ("COLH", [a >> 8 for a in COLANG]),
        ("CPL", [0] * VW), ("CPH", [0] * VW),       # filled in below, relative to CORR
        ("MOVX", MOVX), ("MOVY", MOVY), ("HUDS", HUDS), ("HUDA", HUDA),
        ("SIZEIDX", SIZEIDX), ("SPW", [w for w, _, _, _ in SPR]), ("SPH", [h for _, h, _, _ in SPR]),
        ("WPC0", WPN[0][2]), ("WPA0", WPN[0][3]), ("WPC1", WPN[1][2]), ("WPA1", WPN[1][3]),
        ("WPC2", WPN[2][2]), ("WPA2", WPN[2][3]), ("WPWT", [p[0] for p in WPN]),
        ("SWPIC", SWPIC), ("SWCOL", [c & 255 for c in SWCOL]),
        ("OBJHP0", [{1: DRONE_HP, 3: HEAVY_HP}.get(o[2], 0) for o in OBJ] +
         [0] * (MAXOBJ - len(OBJ))),
        ("SPCODES", [c for _, _, cs, _ in SPR for c in cs]),
        ("SPATTRS", [a for _, _, _, at in SPR for a in at]),
        ("OBJXL0", [o[0] & 255 for o in OBJ] + [0] * (MAXOBJ - len(OBJ))),
        ("OBJXH0", [o[0] >> 8 for o in OBJ] + [0] * (MAXOBJ - len(OBJ))),
        ("OBJYL0", [o[1] & 255 for o in OBJ] + [0] * (MAXOBJ - len(OBJ))),
        ("OBJYH0", [o[1] >> 8 for o in OBJ] + [0] * (MAXOBJ - len(OBJ))),
        ("OBJT0", [o[2] for o in OBJ] + [0] * (MAXOBJ - len(OBJ))),
        ("MSGS", MSGS),
        ("TTLW", [p[0] for p, _ in TITLE]), ("TTLH", [p[1] for p, _ in TITLE]),
        ("TTLC", [(VW - p[0]) // 2 for p, _ in TITLE]), ("TTLR", [r for _, r in TITLE]),
        ("TITLEC", [c for p, _ in TITLE for c in p[2]]),
        ("TITLEA", [a for p, _ in TITLE for a in p[3]]),
        ("ANIMT", [pal_frame(a)[e] for e in PFRAME for a in range(32)]),
        ("EYEPAL", [c for e in EYES for c in e]),
        ("BOOMPAL", [c for f in BOOM_FADE for c in f]),
        ("FLOORCH", FLOORCH), ("FLCH", [c for _, c in fl]), ("FLCT", [c for _, c in ce]),
        ("FLTXT", [0x80 | c for m in FLMODES for c in sc(m)]), ("LIT", LIT),
    ]
    offs, o = [], 0
    for w, h, _, _ in SPR:
        offs.append(o)
        o += w * h
    with open(os.path.join(here, "tables.s"), "w") as f:
        f.write("; generated by gen.py - do not edit\n")
        names = [n for n, _ in tables + small] + ["SPCL", "SPCH", "SPAL", "SPAH",
                                                  "TTLCL", "TTLCH", "TTLAL", "TTLAH"]
        names += ["FLRL", "FLRH", "FLTL", "FLTH"]
        f.write("        .export " + ", ".join(names) + "\n")
        f.write("        .import BUF\n")
        f.write('        .segment "TABLES"\n')
        for name, data in tables:
            emit(f, name, data)
        for name, data in small:
            if name == "CPL":
                f.write("CPL:\n" + "".join(
                    f"        .byte <(CORR + {min(c, VW - 1 - c) * 128})\n" for c in range(VW)))
            elif name == "CPH":
                f.write("CPH:\n" + "".join(
                    f"        .byte >(CORR + {min(c, VW - 1 - c) * 128})\n" for c in range(VW)))
            else:
                emit(f, name, data, align=False)
        for t, arr in (("SPCL", "<(SPCODES"), ("SPCH", ">(SPCODES"), ("SPAL", "<(SPATTRS"),
                       ("SPAH", ">(SPATTRS")):
            f.write(f"{t}:\n" + "".join(f"        .byte {arr} + {x})\n" for x in offs))
        # the floor's and the ceiling's lines: the row of BUF for each height
        # (below the view: the bytes after the view's, never shown)
        for t, part, cells in (("FLRL", "<", fl), ("FLRH", ">", fl), ("FLTL", "<", ce),
                               ("FLTH", ">", ce)):
            f.write(f"{t}:\n" + "".join(
                f"        .byte {part}(BUF + {VW * VH if r is None else r * VW})\n"
                for r, _ in cells))
        toffs, o = [], 0
        for p, _ in TITLE:
            toffs.append(o)
            o += p[0] * p[1]
        for t, arr in (("TTLCL", "<(TITLEC"), ("TTLCH", ">(TITLEC"), ("TTLAL", "<(TITLEA"),
                       ("TTLAH", ">(TITLEA")):
            f.write(f"{t}:\n" + "".join(f"        .byte {arr} + {x})\n" for x in toffs))
    consts = dict(VW=VW, VH=VH, HHMAX=HHMAX, SEAMMIN=SEAMMIN, TURN=TURN, RADIUS=RADIUS,
                  START_X=START[0], START_Y=START[1], START_A=START[2],
                  HUD_FPS=HUD_FPS, HUD_RAY=HUD_RAY, HUD_VDC=HUD_VDC, HUD_MODE=HUD_MODE,
                  MAXOBJ=MAXOBJ, NSIZES=len(SIZES), WPW=WPN[0][0], WPH=WPN[0][1],
                  BOOM_TIME=BOOM_TIME, HUD_HP=HUD_HP, HUD_AMMO=HUD_AMMO, HUD_LEFT=HUD_LEFT,
                  HUD_MSG=HUD_MSG, NDRONES=sum(1 for o in OBJ if o[2] in DRONES),
                  HUD_TIME=HUD_TIME, NTITLE=len(TITLE), TRIM0=TRIM0, TRIMMIN=TRIMMIN,
                  NPAL=NPAL, P_EYE=P_EYE, P_CORE=P_CORE, P_BOOM=P_BOOM, NPF=len(PFRAME),
                  FLOORCH0=FLOORCH0, FLFAR=FLFAR, FLTAB=FLTAB, FLOORDEF=FLOORDEF, HUD_FLOOR=HUD_FLOOR,
                  FLDIST=FLDIST, SQ1L=SQADDR, SQ1H=SQADDR + 0x200, SQ2L=SQADDR + 0x400,
                  SQ2H=SQADDR + 0x600,
                  **{f"PF{i}": e for i, e in enumerate(PFRAME)})
    with open(os.path.join(here, "tables.inc"), "w") as f:
        f.write("; generated by gen.py - do not edit\n")
        for k, v in consts.items():
            f.write(f"{k} = {v}\n")
        f.write("        .import " + ", ".join(n for n, _ in tables + small) + "\n")
        f.write("        .import SPCL, SPCH, SPAL, SPAH, TTLCL, TTLCH, TTLAL, TTLAH\n")
        f.write("        .import FLRL, FLRH, FLTL, FLTH\n")
    size = sum(len(d) for _, d in tables + small)
    print(f"tables: {size} bytes")


if __name__ == "__main__":
    main()
