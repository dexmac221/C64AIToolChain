#!/usr/bin/env python3
"""VDC3D reference renderer: the C128 raycaster in Python, step for step.

render() gives the 1600 screen codes and 80 attributes the C128 sends to the
VDC for a pose, so a frame from x128 can be checked byte for byte; preview()
draws a frame the way the VDC shows it.

  ref.py X Y ANGLE OUT.png [FLOOR]   (X, Y in cells, e.g. 11.5; ANGLE 0..2047;
                                      FLOOR 0-3: off, wide, fine, with the ceiling)
"""
import sys

from PIL import Image

import gen

RGBI = [(0, 0, 0), (85, 85, 85), (0, 0, 170), (85, 85, 255), (0, 170, 0), (85, 255, 85),
        (0, 170, 170), (85, 255, 255), (170, 0, 0), (255, 85, 85), (170, 0, 170),
        (255, 85, 255), (170, 85, 0), (255, 255, 85), (170, 170, 170), (255, 255, 255)]


def render(px, py, ang, floor=None, lit=False):
    """floor: gen.FLMODES' number (None: the default); lit: the gun's flash
    lights the walls.

    A ray is cast for every other column. The column between two rays that
    hit the same face of the same block (and crossed the same lines of the
    floor) needs none: the wall's edges and the floor's lines are straight on
    the screen, so its heights are the mean of its neighbours'. Otherwise it
    gets a ray of its own."""
    every, ceiling = gen.floor_lines(gen.FLOORDEF if floor is None else floor)
    if px & 255 == 0:
        px += 1
    if py & 255 == 0:
        py += 1
    fx, fy, mx0, my0 = px & 255, py & 255, px >> 8, py >> 8
    buf, attr = [0] * (gen.VW * gen.VH), [0] * gen.VW
    zbuf = [0] * gen.VW
    last = [None, None]                 # the block and side of the column before
    rays = []

    def mul(f, d):
        return (f * (d >> 8) + ((f * (d & 255)) >> 8)) & 0xFFFF

    def cast(c):
        """Column c's ray: (cell, block, side, half-height, the floor's lines
        of each family - heights below the horizon, the nearest first - and
        the number of the last line of each)."""
        rays.append(c)
        a = (ang + gen.COLANG[c]) & (gen.ANG - 1)
        q = a >> 9
        xp, yp = q in (0, 3), q in (0, 1)
        dx, dy = gen.DX[a], gen.DY[a]
        sx = mul(256 - fx if xp else fx, dx)
        sy = mul(256 - fy if yp else fy, dy)
        mx, my = mx0, my0
        xs, ys, lastx, lasty = [], [], 0, 0
        corr = gen.CORR[min(c, gen.VW - 1 - c)]

        def noted(n, d):                # line n of its family, d away
            return every and n % every == 0 and 256 <= d < gen.FLFAR * 256

        while True:
            if sx < sy:
                mx += 1 if xp else -1
                if gen.MAP[my * 32 + mx]:
                    side, dist = 0, sx
                    break
                if noted(mx if xp else mx + 1, sx):
                    xs.append(corr[gen.RECIP[sx >> 2]])
                    lastx = mx
                sx = (sx + dx) & 0xFFFF
            else:
                my += 1 if yp else -1
                if gen.MAP[my * 32 + mx]:
                    side, dist = 1, sy
                    break
                if noted(my if yp else my + 1, sy):
                    ys.append(corr[gen.RECIP[sy >> 2]])
                    lasty = (my * 32) & 255
                sy = (sy + dy) & 0xFFFF
        h = corr[gen.RECIP[min(dist >> 2, 4095)]]
        return gen.MAP[my * 32 + mx], my * 32 + mx, side, h, xs, ys, lastx, lasty

    def draw(c, ray):
        cell, cid, side, h, xs, ys = ray[:6]
        zbuf[c] = h
        page = (cell * 2 + side) * 256
        hs = gen.LIT[h] if lit else h   # the shade: a step brighter in the flash
        attr[c] = gen.SHADE[page + hs]
        base = gen.SHADE[page + 128 + hs]
        if [cid, side] != last:
            last[:] = [cid, side]
            if h >= gen.SEAMMIN:
                base |= 0x10
        for r in range(gen.VH):
            buf[r * gen.VW + c] = gen.TMPL[r * 128 + h] | base
        for y in ys[::-1] + xs:         # the floor: a line where the wall isn't
            r, ch = gen.floor_cell(y)
            if r is not None and r >= gen.HALF + ((h + 7) >> 3):
                buf[r * gen.VW + c] = ch
                if ceiling:
                    r, ch = gen.ceil_cell(y)
                    buf[r * gen.VW + c] = ch
        if h >= gen.TRIMMIN:            # the trim, at half the half-height
            i, k = h >> 4, (h >> 1) & 7
            t = gen.TRIM0 | (base >> 2) & 0x18
            buf[(9 - i) * gen.VW + c] = t | (7 - k)
            buf[(10 + i) * gen.VW + c] = t | k

    def alike(a, b):
        """The same face, the same lines crossed - and not one of the two
        taller than the view (its height is cut there: no mean)."""
        return (a[1], a[2], len(a[4]), len(a[5]), a[6], a[7]) == \
               (b[1], b[2], len(b[4]), len(b[5]), b[6], b[7]) and \
               (a[3] == gen.HHMAX) == (b[3] == gen.HHMAX)

    left = cast(0)
    draw(0, left)
    for c in range(2, gen.VW, 2):
        right = cast(c)
        if alike(left, right):
            mid = (right[0], right[1], right[2], (left[3] + right[3]) >> 1,
                   [(a + b) >> 1 for a, b in zip(left[4], right[4])],
                   [(a + b) >> 1 for a, b in zip(left[5], right[5])])
        else:
            mid = cast(c - 1)
        draw(c - 1, mid)
        draw(c, right)
        left = right
    draw(gen.VW - 1, cast(gen.VW - 1))
    render.zbuf = zbuf
    render.rays = rays
    return buf, attr


def s8(v):
    return v - 256 if v >= 128 else v


def sprites(px, py, ang, buf, attro, zbuf, objects, anim=0):
    """Project and draw the objects like the C128 does (after render).
    An object is (x, y, type) or (x, y, type, awake, frames left)."""
    if px & 255 == 0:
        px += 1
    if py & 255 == 0:
        py += 1
    c, s = s8(gen.COS8[ang]), s8(gen.COS8[(ang - 512) & (gen.ANG - 1)])
    vis = []
    for ob in objects:
        ox, oy, t = ob[:3]
        aw, tm = (ob[3], ob[4]) if len(ob) > 3 else (0, gen.BOOM_TIME)
        if not t:
            continue
        dx, dy = ox - px, oy - py
        if not (-4096 <= dx <= 4095 and -4096 <= dy <= 4095):
            continue
        depth = (dx * c + dy * s) >> 7
        lat = (dy * c - dx * s) >> 7
        if depth < 64:
            continue
        hs = gen.RECIP[depth >> 2]
        k = gen.SIZEIDX[hs]
        if k == 255:
            continue
        if t == 2:                      # an explosion grows as it burns
            k = min(k + ((gen.BOOM_TIME - tm) >> 1), len(gen.SIZES) - 1)
        k += (t - 1) * len(gen.SIZES)
        t8 = (abs(lat) * hs) >> 8
        if t8 >= 256:
            continue
        off = (t8 * 138) >> 8
        vis.append((depth, 40 + (off if lat >= 0 else -off), hs, k,
                    {**gen.pal_frame(anim), **gen.pal_object(t, aw, tm)}))
    vis.sort(key=lambda v: -v[0])
    for depth, cx, hs, k, pal in vis:
        w, h, codes, attrs = gen.SPR[k]
        col0, row0 = cx - (w >> 1), gen.VH // 2 - (h >> 1)
        for sc in range(w):
            col = col0 + sc
            if 0 <= col < gen.VW and zbuf[col] < hs:
                for r in range(h):
                    code = codes[sc * h + r]
                    if code:
                        a = attrs[sc * h + r]
                        buf[(row0 + r) * gen.VW + col] = code
                        attro[(row0 + r) * gen.VW + col] = pal.get(a, a)
    return vis


def weapon(buf, attro, firing, anim=0, swph=0):
    pal = gen.pal_frame(anim)
    ph = swph >> 1
    w, h, codes, attrs = gen.WPN[1 if firing else gen.SWPIC[ph]]
    col0, row0 = gen.VW // 2 - (gen.WPN[0][0] >> 1) + gen.SWCOL[ph], gen.VH - h
    for sc in range(w):
        for r in range(h):
            code = codes[sc * h + r]
            if code:
                buf[(row0 + r) * gen.VW + col0 + sc] = code
                attro[(row0 + r) * gen.VW + col0 + sc] = pal.get(attrs[sc * h + r],
                                                                 attrs[sc * h + r])


def frame(px, py, ang, objects=None, firing=False, anim=0, swph=0, floor=None):
    """The whole view: screen codes and the 1600 attributes the VDC gets."""
    objects = gen.OBJ if objects is None else objects
    buf, attr = render(px, py, ang, floor, firing)
    attro = [0] * (gen.VW * gen.VH)
    sprites(px, py, ang, buf, attro, render.zbuf, objects, anim)
    weapon(buf, attro, firing, anim, swph)
    attrs = [attro[i] or attr[i % gen.VW] for i in range(gen.VW * gen.VH)]
    return buf, attrs


def rom_font():
    try:
        return open("/usr/share/vice/C128/chargen", "rb").read()[:2048]
    except OSError:
        return bytes(2048)


def preview(screen, attrs, out, scale_y=2):
    """screen, attrs: 2000 bytes each (80x25); draws them like the VDC."""
    font = rom_font()
    img = Image.new("RGB", (640, 200))
    px = img.load()
    for i in range(2000):
        cy, cx = divmod(i, 80)
        a, code = attrs[i], screen[i]
        if a & 0x80:        # alternate set: 3D characters, then the HUD font
            rows = (gen.VCHARS[code * 8:code * 8 + 8] if code < 128
                    else gen.TRIMCH[(code - gen.TRIM0) * 8:(code - gen.TRIM0) * 8 + 8]
                    if code >= gen.TRIM0
                    else gen.FLOORCH[(code - gen.FLOORCH0) * 8:(code - gen.FLOORCH0) * 8 + 8]
                    if code >= gen.FLOORCH0
                    else font[(code - 128) * 8:(code - 128) * 8 + 8])
        else:               # main set: 2x4 mosaic blocks
            rows = [(0xF0 if code >> (2 * (r // 2)) & 1 else 0) |
                    (0x0F if code >> (2 * (r // 2) + 1) & 1 else 0) for r in range(8)]
        fg = RGBI[a & 15]
        for r, bits in enumerate(rows):
            for b in range(8):
                if bits & (0x80 >> b):
                    px[cx * 8 + b, cy * 8 + r] = fg
    img.resize((640, 200 * scale_y), Image.NEAREST).save(out)


def full_screen(buf, attr):
    """attr: one row of 80 (walls only) or all 1600."""
    screen = buf + gen.HUDS
    attrs = (attr * gen.VH if len(attr) == gen.VW else list(attr)) + gen.HUDA
    return screen, attrs


def main():
    x, y, a, out = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    floor = int(sys.argv[5]) if len(sys.argv) > 5 else None
    buf, attrs = frame(round(x * 256), round(y * 256), a, floor=floor)
    preview(*full_screen(buf, attrs), out)


if __name__ == "__main__":
    main()
