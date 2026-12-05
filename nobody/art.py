"""Drawing helpers for NOBODY's neon line pictures (160x200, fat pixels)."""
import math
import random

from nb import Pic  # noqa: F401  (re-exported for the episode files)


def ellipse(cx, cy, rx, ry, n=24, a0=0.0, a1=2 * math.pi):
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    return pts


def smoke(p, x0, y0, x1, y1, pen=1, seed=1, holes=0.25):
    """Ragged dithered band: a few dither rectangles with gaps."""
    rnd = random.Random(seed)
    x = x0
    while x < x1:
        w = rnd.randint(10, 26)
        h0 = y0 + rnd.randint(0, 6)
        h1 = y1 - rnd.randint(0, 8)
        if rnd.random() > holes:
            p.rect(x, h0, min(x1, x + w), h1, pen=pen, dither=True)
        x += w + 1


def rain(p, n, x0, y0, x1, y1, pen=1, seed=3, length=4):
    rnd = random.Random(seed)
    p.pen(pen)
    for _ in range(n):
        x = rnd.randint(x0, x1)
        y = rnd.randint(y0, y1)
        p.move(x, y).line(x - 1, y + length)


def dots(p, n, x0, y0, x1, y1, pen=3, seed=5):
    rnd = random.Random(seed)
    p.pen(pen)
    for _ in range(n):
        p.plot(rnd.randint(x0, x1), rnd.randint(y0, y1))


# a stroke font for titles: each glyph is a list of polylines in a 4x6 box
FONT = {
    "N": [[(0, 6), (0, 0), (4, 6), (4, 0)]],
    "O": [[(0, 0), (4, 0), (4, 6), (0, 6), (0, 0)]],
    "B": [[(0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)], [(3, 3), (4, 4), (4, 5), (3, 6), (0, 6), (0, 0)]],
    "D": [[(0, 0), (3, 0), (4, 1), (4, 5), (3, 6), (0, 6), (0, 0)]],
    "Y": [[(0, 0), (2, 3), (4, 0)], [(2, 3), (2, 6)]],
    "I": [[(1, 0), (3, 0)], [(2, 0), (2, 6)], [(1, 6), (3, 6)]],
    "V": [[(0, 0), (2, 6), (4, 0)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "R": [[(0, 6), (0, 0), (3, 0), (4, 1), (4, 2), (3, 3), (0, 3)], [(2, 3), (4, 6)]],
    "E": [[(4, 0), (0, 0), (0, 6), (4, 6)], [(0, 3), (3, 3)]],
    "A": [[(0, 6), (0, 2), (2, 0), (4, 2), (4, 6)], [(0, 4), (4, 4)]],
    ".": [[(2, 5), (2, 6)]],
}


def neon_text(p, text, x, y, sx, sy, gap, core=3, halo=1):
    for ch in text:
        for stroke in FONT.get(ch, []):
            p.glow([(x + px * sx, y + py * sy) for px, py in stroke], core=core, halo=halo)
        x += 4 * sx + gap
    return x


def text_width(text, sx, gap):
    return len(text) * 4 * sx + (len(text) - 1) * gap


def persp(vp, pt, t):
    """Point pt moved a fraction t of the way towards the vanishing point."""
    return (pt[0] + (vp[0] - pt[0]) * t, pt[1] + (vp[1] - pt[1]) * t)
