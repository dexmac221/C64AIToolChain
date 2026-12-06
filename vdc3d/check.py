#!/usr/bin/env python3
"""Check VDC3D in a running x128 against ref.py.

  check.py PORT X Y ANGLE [OUT.png]

Writes the pose through the monitor, lets a few frames render, saves BUF and
ATTRROW with bsave and compares them with ref.render(); OUT.png gets a VDC
screenshot. Labels come from vdc3d.lbl.
"""
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from vice_monitor import ViceMonitor  # noqa: E402

import gen  # noqa: E402
import ref  # noqa: E402


def labels():
    out = {}
    for line in open(os.path.join(HERE, "vdc3d.lbl")):
        p = line.split()
        if len(p) == 3 and p[0] == "al":
            out[p[2].lstrip(".")] = int(p[1], 16)
    return out


def mon(port, cmds):
    return ViceMonitor(port=port, timeout=8.0).command_sequence(cmds)


def picture_diff(png, rbuf, rattr):
    """Pixels of the 3D view (rows 0-159) where x128's VDC screenshot and
    ref.preview() disagree, colours matched to the nearest RGBI colour."""
    from PIL import Image
    shot = Image.open(png).convert("RGB")
    tmp = png + ".ref.png"
    ref.preview(*ref.full_screen(rbuf, rattr), tmp, scale_y=1)
    want = Image.open(tmp).convert("RGB").load()
    got = shot.load()

    def idx(c):
        return min(range(16), key=lambda i: sum((a - b) ** 2 for a, b in zip(c, ref.RGBI[i])))
    cache, n = {}, 0
    for yy in range(gen.VH * 8):
        for xx in range(640):
            c = got[112 + xx, 39 + yy]
            if c not in cache:
                cache[c] = idx(c)
            n += cache[c] != ref.RGBI.index(want[xx, yy])
    return n


def main():
    port, x, y, a = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
    out = sys.argv[5] if len(sys.argv) > 5 else None
    L = labels()
    px, py = round(x * 256), round(y * 256)
    data = [px & 255, px >> 8, py & 255, py >> 8, a & 255, a >> 8]
    mon(port, ["> 033c 80"])          # ignore keyboard and joystick
    if "animoff" in L:                # the colours at phase 0, as ref.py's
        mon(port, [f"> {L['animoff']:04x} 01"])
    mon(port, [f"> {L['posx']:04x} " + " ".join(f"{v:02x}" for v in data)])
    time.sleep(1.0)
    tmp = tempfile.mkdtemp(dir=os.environ.get("TMPDIR"))
    fb, fa = os.path.join(tmp, "buf.bin"), os.path.join(tmp, "attr.bin")
    mon(port, [f'bsave "{fb}" 0 {L["BUF"]:04x} {L["BUF"] + gen.VW * gen.VH - 1:04x}'])
    mon(port, [f'bsave "{fa}" 0 {L["ATTRROW"]:04x} {L["ATTRROW"] + gen.VW - 1:04x}'])
    if out:
        mon(port, [f'screenshot "{os.path.abspath(out)}" 2'])
    time.sleep(0.3)
    buf, attr = list(open(fb, "rb").read()), list(open(fa, "rb").read())
    rbuf, rattr = ref.render(px, py, a)
    rbuf, rattrs = ref.frame(px, py, a)
    bad = [i for i in range(len(rbuf)) if buf[i] != rbuf[i]]
    bada = [c for c in range(gen.VW) if attr[c] != rattr[c]]
    print(f"pose {x} {y} {a}: BUF {len(bad)} cells differ (read mid-frame: informative), "
          f"wall attributes {len(bada)} columns differ")
    if out:
        npx = picture_diff(out, rbuf, rattrs)
        print(f"  the VDC picture: {npx} pixels of the view differ from ref.py")
        if npx:
            return 1
    for c in bada[:8]:
        print(f"  attr col {c}: c128 {attr[c]:02x} ref {rattr[c]:02x}")
    return 1 if bada else 0


if __name__ == "__main__":
    sys.exit(main())
