#!/usr/bin/env python3
"""Pictures side by side as VDC3D's drone, to pick one: each source next to
the game's view of it close up and at mid range (scene.py), converted the
way the build will (img2mosaic.py, gen.art_remap).

  candidates.py A.png B.png ... --out SHEET.png [--opts '{"smooth": false}']

The pictures come from anywhere - comfygen.py, say - and are converted with
gen.ART_OPTS, as the build will. The chosen one goes to art/drone.png.
"""
import argparse
import os
import sys

from PIL import Image, ImageDraw

import gen
import scene

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import img2mosaic  # noqa: E402


def row(path, opts):
    n = len(gen.SIZES)
    saved = gen.SPR[:n]
    gen.SPR[:n] = img2mosaic.sizes(path, gen.SIZES, "vdc", remap=gen.art_remap("drone"),
                                   keep=gen.ART_KEEP["drone"], **opts)
    try:
        near = scene.view(1.6).crop((160, 0, 480, 320))
        mid = scene.view(3.5).crop((160, 0, 480, 320))
    finally:
        gen.SPR[:n] = saved
    out = Image.new("RGB", (240 + 2 * 320 + 30, 320), (40, 40, 48))
    out.paste(Image.open(path).convert("RGB").resize((240, 240), Image.NEAREST), (5, 40))
    out.paste(near, (255, 0))
    out.paste(mid, (585, 0))
    ImageDraw.Draw(out).text((8, 8), os.path.basename(path), fill=(255, 255, 0))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("pictures", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--opts", default="{}",
                    help="img2mosaic options over gen.ART_OPTS, as JSON: '{\"smooth\": false}'")
    a = ap.parse_args()
    import json
    opts = {**gen.ART_OPTS, **json.loads(a.opts)}
    rows = [row(p, opts) for p in a.pictures]
    w, h = rows[0].size
    sheet = Image.new("RGB", (2 * w + 10, (h + 6) * ((len(rows) + 1) // 2)), (90, 90, 90))
    for i, r in enumerate(rows):
        sheet.paste(r, ((i % 2) * (w + 10), (i // 2) * (h + 6)))
    sheet.save(a.out)
    print(a.out)


if __name__ == "__main__":
    main()
