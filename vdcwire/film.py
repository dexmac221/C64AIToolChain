#!/usr/bin/env python3
"""film.py OUT.gif [--sheet SHEET.png]: a GIF of VDCWIRE running.

No emulator: the program runs in c128sim.py, in BLANK mode as it starts.
A frame is taken when the previous frame's queue has gone out to the VDC
(in handover, after its wait), so the GIF holds only whole pictures, each
for as long as the model's C128 showed it: the film runs at the speed the
HUD's FPS says. The model's VDC is always ready, so it is not the real
chip's speed (see README.md).

The film: one ship, then three, then five, chosen with the keys 1, 3, 5.
--sheet writes every tenth frame side by side, to look the film over.
"""
import os
import sys

import numpy as np
from PIL import Image

from c128sim import C128, CPU_HZ

KEY = {1: 0x04, 3: 0x10, 5: 0x40}       # KINJ's bits for the keys 1, 3, 5
SEQ = [(1, 4.0), (3, 5.0), (5, 6.0)]    # ships, seconds


def picture(vram):
    """The VDC's 640x200 bitmap (white on black, R26 = $F0) at 640x400."""
    bits = np.unpackbits(np.frombuffer(bytes(vram[:16000]), dtype=np.uint8)).reshape(200, 640)
    img = Image.fromarray(np.repeat(bits, 2, axis=0) * 255, "L").convert("1")
    return img.convert("P")


def film():
    m = C128()
    m.boot()
    after = m.L["handover"] + 15        # past the wait: the queue is empty
    frames, times = [], []
    for ships, secs in SEQ:
        m.mem.ram[0][0x033C] = KEY[ships]   # KINJ: a key for one frame
        t_end = m.clk + secs * CPU_HZ
        while m.clk < t_end:
            m.run_to(after)
            frames.append(picture(m.vdc.ram))
            times.append(m.clk / CPU_HZ)
    return frames, times


def save(frames, times, out):
    ms, acc = [], 0.0
    ends = times[1:] + [times[-1] + 2.0]
    for t0, t1 in zip(times, ends):     # a GIF counts in 1/100 s
        acc += (t1 - t0) * 1000
        d = max(20, round(acc / 10) * 10)
        acc -= d
        ms.append(d)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=ms, loop=0)
    return sum(ms) / 1000


def main():
    out = sys.argv[1]
    frames, times = film()
    secs = save(frames, times, out)
    print(f"{out}: {len(frames)} frames, {secs:.1f} s, {os.path.getsize(out) // 1024} KB")
    if "--sheet" in sys.argv:
        sel = frames[::10]
        sheet = Image.new("L", (3 * 640, (len(sel) + 2) // 3 * 400))
        for k, im in enumerate(sel):
            sheet.paste(im.convert("L"), ((k % 3) * 640, (k // 3) * 400))
        sheet.resize((sheet.width // 2, sheet.height // 2)).save(
            sys.argv[sys.argv.index("--sheet") + 1])


if __name__ == "__main__":
    main()
