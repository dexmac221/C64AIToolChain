#!/usr/bin/env python3
"""Rebuild the VIC-II picture of NOBODY from C128 memory (x128's monitor
screenshot only captures the VDC window).

vicshot.py PORT OUT.png
Multicolour bitmap at $A000, colour matrix $8000, colour RAM $D800, $D021.
"""
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from vice_monitor import ViceMonitor  # noqa: E402

PORT, OUT = int(sys.argv[1]), sys.argv[2]
C64_RGB = [
    (0, 0, 0), (255, 255, 255), (129, 51, 56), (117, 206, 200),
    (142, 60, 151), (86, 172, 77), (46, 44, 155), (237, 241, 113),
    (142, 80, 41), (85, 56, 0), (196, 108, 113), (74, 74, 74),
    (123, 123, 123), (169, 255, 159), (112, 109, 235), (178, 178, 178),
]


def dump(lo, hi):
    cmd = f"m {lo:04x} {hi:04x}"
    out = ViceMonitor(port=PORT, timeout=8.0).command_sequence([cmd])[cmd]
    data = {}
    for line in out.splitlines():
        line = line.strip()
        if not line.startswith(">C:"):
            continue
        addr = int(line[3:7], 16)
        for i, tok in enumerate(line[7:].split()[:16]):
            if len(tok) == 2:
                try:
                    data[addr + i] = int(tok, 16)
                except ValueError:
                    break
    return bytes(data.get(a, 0) for a in range(lo, hi + 1))


bm = dump(0xA000, 0xBF3F)
sm = dump(0x8000, 0x83E7)
cr = dump(0xD800, 0xDBE7)
bg = dump(0xD021, 0xD021)[0] & 15
img = Image.new("RGB", (160, 200))
px = img.load()
for cy in range(25):
    for cx in range(40):
        i = cy * 40 + cx
        cols = [bg, sm[i] >> 4, sm[i] & 15, cr[i] & 15]
        for r in range(8):
            b = bm[cy * 320 + cx * 8 + r]
            for p in range(4):
                v = (b >> (6 - 2 * p)) & 3
                px[cx * 4 + p, cy * 8 + r] = C64_RGB[cols[v]]
img.resize((640, 400), Image.NEAREST).save(OUT)
print(OUT, "bg", bg, "matrix[0]", hex(sm[0]), "colram[0]", hex(cr[0] & 15))
