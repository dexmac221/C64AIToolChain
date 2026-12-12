#!/usr/bin/env python3
"""VDCWIRE reference: the 6502's pipeline in Python, integer for integer.

Scene().frame() advances the scene one frame and returns the view as the
VDC should show it: VIEWH rows of 80 bytes, a bit a pixel. The 6502 must
produce the same bytes (tests.py compares them).

  ref.py OUT.png [FRAMES] [SHIPS]   a frame as the VDC shows it
"""
import sys

import gen
from gen import CX, CY, VIEWH, ZNEAR, SIN, RZ, RY

W = 640


def asr(v, n):
    return v >> n               # Python's >> on negatives is the 6502's arithmetic shift


def smul(a, b):
    """Signed 8x8 -> 16 (the 6502 uses quarter squares; the product is exact)."""
    return a * b


def tmul(a, b):
    """The fast product: both operands -64..63 (quarter squares of the signed
    sum and difference, which then fit in a byte)."""
    assert -64 <= a <= 63 and -64 <= b <= 63, (a, b)
    return gen.TQ[(a + b) & 255] - gen.TQ[(b - a) & 255]


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def matrix(a, b, c):
    """Rz(c) Rx(b) Ry(a) with entries -64..63 (64 = 1)."""
    sa, ca = SIN[a], SIN[a + 64]
    sb, cb = SIN[b], SIN[b + 64]
    sc, cc = SIN[c], SIN[c + 64]
    t1 = asr(smul(sb, sa), 7)
    t2 = asr(smul(sb, ca), 7)
    t3 = asr(smul(cb, sa), 7)
    t4 = asr(smul(cb, ca), 7)
    m = [[asr(smul(cc, ca) - smul(sc, t1), 7), asr(-smul(sc, cb), 7),
          asr(smul(cc, sa) + smul(sc, t2), 7)],
         [asr(smul(sc, ca) + smul(cc, t1), 7), asr(smul(cc, cb), 7),
          asr(smul(sc, sa) - smul(cc, t2), 7)],
         [-t3, sb, t4]]
    return [[asr(clamp(v, -127, 127), 1) for v in row] for row in m]


def project(cx, cy, cz):
    """Screen x, y of a point in camera space (quarter units), or None when
    it is too near or too far to the side."""
    if cz < ZNEAR:
        return None
    s, zz = 0, cz
    while zz >= 256:
        zz >>= 1
        s += 1
    ax, ay = abs(cx) >> s, abs(cy) >> s
    if ax >= 1024 or ay >= 1024:
        return None
    xo = (ax * RZ[zz - 128]) >> 7
    yo = (ay * RY[zz - 128]) >> 7
    return (CX + xo if cx >= 0 else CX - xo, CY - yo if cy >= 0 else CY + yo)


def code(x, y):
    return (x < 0) | (x > W - 1) << 1 | (y < 0) << 2 | (y > VIEWH - 1) << 3


def search(lx, ly, hx, hy):
    """From an inside point towards an outside one: the last inside point."""
    while True:
        mx, my = (lx + hx) >> 1, (ly + hy) >> 1
        if (mx == lx and my == ly) or (mx == hx and my == hy):
            return lx, ly
        if code(mx, my) == 0:
            lx, ly = mx, my
        else:
            hx, hy = mx, my


def clip(x1, y1, x2, y2):
    c1, c2 = code(x1, y1), code(x2, y2)
    if c1 & c2:
        return None
    if c1 == 0 and c2 == 0:
        return x1, y1, x2, y2
    if c1 == 0:
        ix, iy = x1, y1
    elif c2 == 0:
        ix, iy = x2, y2
    else:                       # both outside: find a point inside, if any
        ax, ay, bx, by = x1, y1, x2, y2
        while True:
            mx, my = (ax + bx) >> 1, (ay + by) >> 1
            cm = code(mx, my)
            if cm == 0:
                ix, iy = mx, my
                break
            if (mx == ax and my == ay) or (mx == bx and my == by):
                return None
            if cm & code(ax, ay):
                ax, ay = mx, my
            else:
                bx, by = mx, my
    if c1:
        x1, y1 = search(ix, iy, x1, y1)
    if c2:
        x2, y2 = search(ix, iy, x2, y2)
    return x1, y1, x2, y2


def plot(buf, x, y):
    buf[y * 80 + (x >> 3)] |= 0x80 >> (x & 7)


def line(buf, x1, y1, x2, y2):
    if x1 > x2:
        x1, y1, x2, y2 = x2, y2, x1, y1
    dx = x2 - x1
    if dx > 255:
        mx, my = (x1 + x2) >> 1, (y1 + y2) >> 1
        line(buf, x1, y1, mx, my)
        line(buf, mx, my, x2, y2)
        return
    dy = y2 - y1
    sy = 1 if dy >= 0 else -1
    ady = abs(dy)
    x, y = x1, y1
    if dx >= ady:
        err = dx >> 1
        for _ in range(dx + 1):
            plot(buf, x, y)
            err -= ady
            if err < 0:
                y += sy
                err += dx
            x += 1
    else:
        err = ady >> 1
        for _ in range(ady + 1):
            plot(buf, x, y)
            err -= dx
            if err < 0:
                x += 1
                err += ady
            y += sy


class Rng:
    """16-bit xorshift (7, 9, 8)."""

    def __init__(self, seed=0xACE1):
        self.s = seed

    def next(self):
        s = self.s
        s ^= (s << 7) & 0xFFFF
        s ^= s >> 9
        s ^= (s << 8) & 0xFFFF
        self.s = s
        return s




class Scene:
    def __init__(self, ships=gen.NOBJ, cull=True):
        self.ships, self.cull = ships, cull
        self.phi = [0] * gen.NOBJ
        self.ang = [[o[8] << 8, o[9] << 8, o[10] << 8] for o in gen.SCENE]
        self.rng = Rng()
        self.stars = [self.newstar() for _ in range(gen.NSTARS)]

    def newstar(self):
        """Near the centre, in eighths of a pixel from it."""
        r = self.rng.next()
        x = (r & 0x7F) + 16
        if r & 0x80:
            x = -x
        r = self.rng.next()
        y = (r & 0x3F) + 8
        if r & 0x40:
            y = -y
        return [x, y]

    def advance(self):
        for i, o in enumerate(gen.SCENE):
            self.phi[i] = (self.phi[i] + o[7]) & 0xFFFF
            for k in range(3):
                self.ang[i][k] = (self.ang[i][k] + o[11 + k]) & 0xFFFF

    def position(self, i):
        o, p = gen.SCENE[i], self.phi[i] >> 8
        return (o[1] + asr(smul(o[4], SIN[p]), 5),
                o[2] + asr(smul(o[5], SIN[(2 * p) & 255]), 5),
                o[3] + asr(smul(o[6], SIN[p + 64]), 5))

    def draw_object(self, buf, i):
        """The faces that look at the camera first; then only the vertices
        of the edges to draw are projected. None (nothing drawn) when one
        of them is too near or too far to the side."""
        o = gen.SCENE[i]
        m = gen.MODELS[o[0]]
        mt = matrix(*(a >> 8 for a in self.ang[i]))
        px, py, pz = self.position(i)
        # the camera's direction in the model's space: pm = M^T ps >> 7, with
        # ps the position brought within -64..63 (>> k); a face looks at the
        # camera when pm . n + (d >> (k + 1)) < 0
        k, big = 0, max(abs(px), abs(py), abs(pz))
        while big >> k > 63:
            k += 1
        ps = (asr(px, k), asr(py, k), asr(pz, k))
        pm = [asr(sum(smul(mt[i][j], ps[i]) for i in range(3)), 7) for j in range(3)]
        vis = []
        for n, d in m.faces:
            dot = sum(tmul(pm[j], n[j]) for j in range(3)) + asr(d << m.sh, k + 1)
            vis.append(dot < 0 or not self.cull)
        edges = [e for e in m.edges if vis[e[2]] or vis[e[3]]]
        need = sorted({e[0] for e in edges} | {e[1] for e in edges})
        shift = 4 - m.sh
        pts = {}
        for v in need:
            vv = m.verts[v]
            r = [sum(tmul(mt[row][k], vv[k]) for k in range(3)) for row in range(3)]
            p = project(4 * px + asr(r[0], shift), 4 * py + asr(r[1], shift),
                        4 * pz + asr(r[2], shift))
            if p is None:
                return None
            pts[v] = p
        for a, b, f1, f2 in edges:
            c = clip(*pts[a], *pts[b])
            if c:
                line(buf, *c)
        return pts

    def draw_stars(self, buf):
        """Stars fly out of the centre, 1/16 farther each frame, as they
        would ahead of a moving ship; a new one when one leaves the view."""
        for st in self.stars:
            st[0] += st[0] >> 4
            st[1] += st[1] >> 4
            x, y = CX + (st[0] >> 3), CY + (st[1] >> 3)
            if code(x, y):
                st[:] = self.newstar()
                x, y = CX + (st[0] >> 3), CY + (st[1] >> 3)
            plot(buf, x, y)

    def frame(self):
        self.advance()
        buf = bytearray(80 * VIEWH)
        for i in range(self.ships):
            self.draw_object(buf, i)
        self.draw_stars(buf)
        return buf


def image(buf, rows=VIEWH):
    from PIL import Image
    img = Image.new("1", (W, rows))
    px = img.load()
    for y in range(rows):
        for c in range(80):
            b = buf[y * 80 + c]
            if b:
                for k in range(8):
                    if b & (0x80 >> k):
                        px[c * 8 + k, y] = 1
    return img.resize((W, rows * 2))


if __name__ == "__main__":
    out = sys.argv[1]
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    sc = Scene(int(sys.argv[3]) if len(sys.argv) > 3 else gen.NOBJ)
    for _ in range(n):
        buf = sc.frame()
    image(buf).save(out)
    print(out, sum(bin(b).count("1") for b in buf), "pixels", sum(1 for b in buf if b), "bytes")
