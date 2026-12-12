#!/usr/bin/env python3
"""VDCWIRE tables: the ships, the multiplication tables, the projection's
reciprocals, the screen's row addresses. Writes tables.s (data) and
tables.inc (constants) for the 6502, and is imported by ref.py, so both
sides use the same numbers.

The ships are point clouds: each model's faces and edges are its convex
hull, worked out here. A face keeps its outward normal (length 63) and the
plane's offset, which is all the hidden-line test needs. "Decals" are extra
lines lying on one face (engine ports, a docking slot), drawn when that
face is.
"""
import itertools
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))

# --- the screen -------------------------------------------------------------
VIEWH = 128                     # rows of the 3D view; the HUD is below
CX, CY = 320, 64                # the view's centre
BUFP = 0x80                     # the RAM bitmap: page BUFP + c holds 8-pixel column c,
                                # rows at offsets 0-127 for one frame, 128-255 for the other
KY = 115                        # y scale: x's is 256 (VDC pixels are ~0.45 wide)
ZNEAR = 128                     # nearest depth, in quarter units
NSTARS = 16

# --- the ships ----------------------------------------------------------------


def hull(points):
    """Faces of the convex hull: (outward normal, the face's points in
    order around it), coplanar triangles merged."""
    faces = {}
    n = len(points)
    for i, j, k in itertools.combinations(range(n), 3):
        a, b, c = points[i], points[j], points[k]
        u = [b[t] - a[t] for t in range(3)]
        v = [c[t] - a[t] for t in range(3)]
        nrm = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        if nrm == (0, 0, 0):
            continue
        side = [sum(nrm[t] * (p[t] - a[t]) for t in range(3)) for p in points]
        if all(s <= 0 for s in side):
            out = nrm
        elif all(s >= 0 for s in side):
            out = tuple(-x for x in nrm)
        else:
            continue
        on = frozenset(m for m in range(n) if side[m] == 0)
        faces[on] = out
    result = []
    for on, nrm in faces.items():
        result.append((nrm, order(points, list(on), nrm)))
    return result


def order(points, idx, nrm):
    """The face's corner points, counter-clockwise seen from outside
    (points inside the face or on its sides are dropped)."""
    cx = [sum(points[i][t] for i in idx) / len(idx) for t in range(3)]
    ln = math.sqrt(sum(x * x for x in nrm))
    nz = [x / ln for x in nrm]
    ref = [points[idx[0]][t] - cx[t] for t in range(3)]
    if sum(x * x for x in ref) < 1e-9:
        ref = [points[idx[1]][t] - cx[t] for t in range(3)]
    e1 = norm3(ref)
    e2 = cross(nz, e1)
    pts2 = {i: (dot([points[i][t] - cx[t] for t in range(3)], e1),
                dot([points[i][t] - cx[t] for t in range(3)], e2)) for i in idx}
    # 2D convex hull (monotone chain), counter-clockwise
    srt = sorted(idx, key=lambda i: pts2[i])

    def turn(o, a, b):
        return ((pts2[a][0] - pts2[o][0]) * (pts2[b][1] - pts2[o][1])
                - (pts2[a][1] - pts2[o][1]) * (pts2[b][0] - pts2[o][0]))
    lower, upper = [], []
    for i in srt:
        while len(lower) >= 2 and turn(lower[-2], lower[-1], i) <= 1e-9:
            lower.pop()
        lower.append(i)
    for i in reversed(srt):
        while len(upper) >= 2 and turn(upper[-2], upper[-1], i) <= 1e-9:
            upper.pop()
        upper.append(i)
    return lower[:-1] + upper[:-1]


def norm3(v):
    ln = math.sqrt(sum(x * x for x in v))
    return [x / ln for x in v]


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


class Model:
    def __init__(self, name, points, sh, decals=()):
        """points: the hull's points (each -63..63); sh: the model's scale,
        a unit being 2**sh world units; decals: (face's outward direction,
        [(a, b), ...] lines between extra points lying on that face)."""
        self.name, self.sh = name, sh
        faces = hull(points)
        used = sorted({i for _, f in faces for i in f})
        remap = {i: k for k, i in enumerate(used)}
        self.verts = [tuple(points[i]) for i in used]
        self.faces, self.edges = [], []
        edge_faces = {}
        for fi, (nrm, poly) in enumerate(faces):
            ln = math.sqrt(sum(x * x for x in nrm))
            n63 = tuple(max(-63, min(63, round(63 * x / ln))) for x in nrm)
            ctr = [sum(points[i][t] for i in poly) / len(poly) for t in range(3)]
            d = round(sum(n63[t] * ctr[t] for t in range(3)))
            self.faces.append((n63, d))
            for a, b in zip(poly, poly[1:] + poly[:1]):
                key = (min(remap[a], remap[b]), max(remap[a], remap[b]))
                edge_faces.setdefault(key, []).append(fi)
        for (a, b), fs in sorted(edge_faces.items()):
            assert len(fs) == 2, (name, a, b, fs)
            self.edges.append((a, b, fs[0], fs[1]))
        for direction, lines in decals:
            fi = max(range(len(self.faces)),
                     key=lambda k: dot(norm3(self.faces[k][0]), norm3(direction)))
            for p, q in lines:
                ia, ib = self._vert(p), self._vert(q)
                self.edges.append((ia, ib, fi, fi))
        assert all(-63 <= c <= 63 for v in self.verts for c in v), name
        assert len(self.verts) <= 32 and len(self.edges) <= 64 and len(self.faces) <= 32, name

    def _vert(self, p):
        p = tuple(p)
        if p not in self.verts:
            self.verts.append(p)
        return self.verts.index(p)


def ring(n, r, z, phase=0.0, sx=1.0, sy=1.0):
    return [(round(sx * r * math.cos(phase + 2 * math.pi * k / n)),
             round(sy * r * math.sin(phase + 2 * math.pi * k / n)), z) for k in range(n)]


def rect(x0, y0, x1, y1, z):
    """The four sides of a rectangle on the plane z (x, y given)."""
    a, b, c, d = (x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)
    return [(a, b), (b, c), (c, d), (d, a)]


HEX = [(16, 8), (0, 16), (-16, 8), (-16, -8), (0, -16), (16, -8)]


def rock_points():
    rnd = random.Random(7)
    pts = []
    while len(pts) < 14:
        u, v = rnd.uniform(-1, 1), rnd.uniform(0, 2 * math.pi)
        r = rnd.uniform(44, 60)
        s = math.sqrt(1 - u * u)
        p = (round(r * s * math.cos(v)), round(r * s * math.sin(v) * 0.8), round(r * u))
        if all(sum((p[t] - q[t]) ** 2 for t in range(3)) > 30 ** 2 for q in pts):
            pts.append(p)
    return pts


MODELS = [
    # a light fighter: a kite seen from above, its wings swept forward
    Model("KITE", [(0, 0, 60), (-60, -2, 6), (60, -2, 6), (-20, 0, -44), (20, 0, -44),
                   (0, 14, -20), (0, -10, -14), (0, 20, -44)], 0,
          decals=[((0, 0, -1), [])]),
    # an interceptor: a needle between two hexagonal rings
    Model("SPIRE", [(0, 0, 62)] + [(x, y, -6) for x, y in HEX]
          + [(x // 2, y // 2, -52) for x, y in HEX], 0),
    # a hauler: a long box with a chamfered nose, two engine ports
    Model("BARGE", [(x, y, -50) for x in (-26, 26) for y in (-18, 18)]
          + [(x, y, 22) for x in (-26, 26) for y in (-18, 18)]
          + [(x, y, 46) for x in (-15, 15) for y in (-9, 9)], 1,
          decals=[((0, 0, -1), rect(-21, -11, -6, 11, -50) + rect(6, -11, 21, 11, -50))]),
    # a rock
    Model("ROCK", rock_points(), 1),
    # a station: an octagonal drum, its docking slot facing ahead
    Model("DRUM", ring(8, 58, 30, math.pi / 8) + ring(8, 58, -30, math.pi / 8), 2,
          decals=[((0, 0, 1), rect(-20, -6, 20, 6, 30))]),
]

# The scene: per object, the model, its centre, the orbit's amplitudes, the
# orbit's phase speed, the start angles and the spin (8.8 per frame).
#           model  x0    y0    z0   ax  ay  az  dphi  a0  b0  c0   da    db    dc
SCENE = [(0, -210, 20, 250, 30, 6, 25, 150, 0, 20, 0, 260, 90, 170),
         (1, 230, -30, 290, 26, 8, 22, 110, 90, 200, 40, -200, 140, 300),
         (2, 30, 100, 540, 40, 5, 30, 70, 30, 240, 0, 120, -60, 40),
         (3, 40, -70, 330, 24, 6, 26, 90, 0, 0, 0, 380, 250, -150),
         (4, 880, 330, 1350, 20, 5, 24, 30, 128, 0, 0, 0, 0, 90)]
NOBJ = len(SCENE)
NVERT = sum(len(m.verts) for m in MODELS)
NFACE = sum(len(m.faces) for m in MODELS)

# --- tables -------------------------------------------------------------------


def sbyte(v):
    return v - 256 if v >= 128 else v


SIN = [round(127 * math.sin(2 * math.pi * i / 256)) for i in range(320)]
TQ = [(sbyte(i & 255) ** 2) // 4 for i in range(512)]          # signed: index n & 255
SQ1 = [(i * i) // 4 for i in range(512)]                        # unsigned: f(i)
SQ2 = [((i - 255) ** 2) // 4 for i in range(512)]               # unsigned: f(i - 255)
RZ = [min(255, round(32768 / z)) for z in range(128, 256)]
RY = [round(KY * 128 / z) for z in range(128, 256)]


def model_arrays():
    vx, vy, vz, e1, e2, ef1, ef2, nx, ny, nz, dl, dh = ([] for _ in range(12))
    info = []
    for m in MODELS:
        info.append((len(vx), len(m.verts), len(e1), len(m.edges), len(nx), len(m.faces), m.sh))
        for v in m.verts:
            vx.append(v[0])
            vy.append(v[1])
            vz.append(v[2])
        base_v, base_f = info[-1][0], info[-1][4]
        for a, b, f1, f2 in m.edges:
            e1.append(a + base_v)
            e2.append(b + base_v)
            ef1.append(f1 + base_f)
            ef2.append(f2 + base_f)
        for (n, d) in m.faces:
            nx.append(n[0])
            ny.append(n[1])
            nz.append(n[2])
            d <<= m.sh
            dl.append(d & 255)
            dh.append(d >> 8 & 255)
    return info, dict(VX=vx, VY=vy, VZ=vz, E1=e1, E2=e2, EF1=ef1, EF2=ef2,
                      NX=nx, NY=ny, NZ=nz, FDL=dl, FDH=dh)


def emit():
    info, arr = model_arrays()
    out = ["; generated by gen.py - do not edit", '        .segment "TABLES"', ""]

    def table(name, data, align=False):
        if align:
            out.append("        .align 256")
        out.append(f"{name}:")
        for i in range(0, len(data), 16):
            out.append("        .byte " + ", ".join(f"${v & 255:02X}" for v in data[i:i + 16]))
    table("TQL", [v & 255 for v in TQ], True)
    table("TQH", [v >> 8 for v in TQ], True)
    table("SQ1L", [v & 255 for v in SQ1], True)
    table("SQ1H", [v >> 8 for v in SQ1], True)
    table("SQ2L", [v & 255 for v in SQ2], True)
    table("SQ2H", [v >> 8 for v in SQ2], True)
    table("SIN", SIN, True)
    table("RZ", RZ)
    table("RY", RY)
    table("NSH", [i.bit_length() for i in range(128)])                # shifts to bring z < 256
    table("VROWL", [(80 * y) & 255 for y in range(200)], True)
    table("VROWH", [(80 * y) >> 8 for y in range(200)])
    for name, data in arr.items():
        table(name, data)
    for k, field in enumerate(("MVB", "MNV", "MEB", "MNE", "MFB", "MNF", "MSH")):
        table(field, [m[k] for m in info])
    cols = list(zip(*SCENE))
    names = ("OMOD", "OX0", "OY0", "OZ0", "OAX", "OAY", "OAZ", "ODPHI",
             "OA0", "OB0", "OC0", "ODA", "ODB", "ODC")
    for name, col in zip(names, cols):
        if name in ("OX0", "OY0", "OZ0", "ODPHI", "ODA", "ODB", "ODC"):
            table(name + "L", [v & 255 for v in col])
            table(name + "H", [v >> 8 & 255 for v in col])
        else:
            table(name, list(col))
    open(os.path.join(HERE, "tables.s"), "w").write("\n".join(out) + "\n")
    inc = [f"VIEWH = {VIEWH}", f"CX = {CX}", f"CY = {CY}", f"BUFP = ${BUFP:02X}",
           f"ZNEAR = {ZNEAR}", f"NOBJ = {NOBJ}", f"NSTARS = {NSTARS}", f"NVERT = {NVERT}",
           f"NFACE = {NFACE}",
           f"MAXV = {max(len(m.verts) for m in MODELS)}",
           f"MAXF = {max(len(m.faces) for m in MODELS)}"]
    open(os.path.join(HERE, "tables.inc"), "w").write("\n".join(inc) + "\n")


if __name__ == "__main__":
    emit()
    for m in MODELS:
        print(f"{m.name:6} sh {m.sh}: {len(m.verts)} vertices, {len(m.edges)} edges, "
              f"{len(m.faces)} faces")
