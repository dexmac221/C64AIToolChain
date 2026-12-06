#!/usr/bin/env python3
"""See VDC3D's sprites in the game: ref.py's frames, no emulator.

  scene.py OUT.png [ANIM [TYPE]]       (TYPE 1 the drone, 3 the heavy one)

Four views from the hall: a drone close, at mid range, far, and an
explosion; the drones awake, the colours at phase ANIM (0-31). Use it to
judge a picture in art/ (drone.png, explosion.png) where it will be seen.
"""
import sys
import tempfile

from PIL import Image

import gen
import ref

POSE = (10.5, 13.5, 0)          # in the hall, facing east down row 13 (open for 11 cells)


def view(dist, t=1, tm=gen.BOOM_TIME, anim=0):
    """The view with one object dist cells straight ahead."""
    x, y, a = POSE
    px, py = round(x * 256), round(y * 256)
    buf, attrs = ref.frame(px, py, a, [(px + round(dist * 256), py, t, 1, tm)], anim=anim)
    with tempfile.NamedTemporaryFile(suffix=".png") as f:
        ref.preview(*ref.full_screen(buf, attrs), f.name)
        return Image.open(f.name).crop((0, 0, 640, gen.VH * 16)).copy()


def main():
    out = sys.argv[1]
    anim = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    t = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    shots = [view(1.6, t, anim=anim), view(3.5, t, anim=anim), view(7, t, anim=anim),
             view(2.5, t=2, tm=3, anim=anim)]
    sheet = Image.new("RGB", (1280, 2 * shots[0].height + 8), (40, 40, 48))
    for i, im in enumerate(shots):
        sheet.paste(im, ((i % 2) * 640, (i // 2) * (im.height + 8)))
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
