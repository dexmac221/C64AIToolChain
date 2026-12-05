#!/usr/bin/env python3
"""Film both screens of NOBODY in x128 and make one GIF of them, side by
side like the two monitors: the VIC-II picture on the left, the VDC text on
the right, each at its own resolution: 320x200 and 640x200.

x128's monitor screenshot only captures the VDC window, so every frame is
two things taken through the remote monitor:
- a VDC screenshot;
- the VIC-II bitmap, colour matrix, colour RAM and background colour, saved
  with bsave and drawn again here, like vicshot.py.

The commands go one at a time (a batch wedges x128's monitor). The emulator
is paused while a frame is taken and runs for --interval seconds between
frames, so each GIF frame is --interval seconds of the C128's time, whatever
the capture costs.

  dualgif.py capture PORT DIR --seconds 70 [--interval 0.25] \\
      [--at "30:keybuf \\x0d" ...]       (times in the C128's seconds)
  dualgif.py build DIR OUT.gif [--from N] [--to N] [--skip N,N] [--hold 3.0]

build drops the frames where nothing changed (or only the cursor blinked),
and holds a still picture for at most --hold seconds. --skip leaves out
frames taken while the KERNAL was loading a file: the monitor then sees
another memory bank, and the VIC-II picture comes out as stripes.
"""
import argparse
import glob
import os
import sys
import time

from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from vice_monitor import ViceMonitor  # noqa: E402

C64_RGB = [
    (0, 0, 0), (255, 255, 255), (129, 51, 56), (117, 206, 200),
    (142, 60, 151), (86, 172, 77), (46, 44, 155), (237, 241, 113),
    (142, 80, 41), (85, 56, 0), (196, 108, 113), (74, 74, 74),
    (123, 123, 123), (169, 255, 159), (112, 109, 235), (178, 178, 178),
]
PARTS = [("bm", 0xA000, 0xBF3F), ("sm", 0x8000, 0x83E7), ("cr", 0xD800, 0xDBE7),
         ("bg", 0xD021, 0xD021)]


def capture(args):
    os.makedirs(args.dir, exist_ok=True)
    sched = sorted((float(a.split(":", 1)[0]), a.split(":", 1)[1]) for a in args.at)
    t, n = 0.0, 0
    while t < args.seconds:
        while sched and sched[0][0] <= t:
            _, cmd = sched.pop(0)
            ViceMonitor(port=args.port, timeout=8.0).command_sequence([cmd])
            print(f"{t:5.1f}s  {cmd}", flush=True)
        base = os.path.join(os.path.abspath(args.dir), f"f{n:04d}")
        cmds = [f'screenshot "{base}_vdc.png" 2']
        cmds += [f'bsave "{base}_{k}.bin" 0 {lo:04x} {hi:04x}' for k, lo, hi in PARTS]
        ViceMonitor(port=args.port, timeout=8.0).command_sequence(cmds)
        n += 1
        time.sleep(args.interval)
        t += args.interval
    with open(os.path.join(args.dir, "interval"), "w") as f:
        f.write(str(args.interval))
    print(n, "frames")


def vic_frame(base):
    bm, sm, cr, bg = (open(f"{base}_{k}.bin", "rb").read() for k, _, _ in PARTS)
    bg = bg[0] & 15
    img = Image.new("RGB", (160, 200))
    px = img.load()
    for cy in range(25):
        for cx in range(40):
            i = cy * 40 + cx
            cols = [bg, sm[i] >> 4, sm[i] & 15, cr[i] & 15]
            for r in range(8):
                b = bm[cy * 320 + cx * 8 + r]
                for p in range(4):
                    px[cx * 4 + p, cy * 8 + r] = C64_RGB[cols[(b >> (6 - 2 * p)) & 3]]
    return img


def build(args):
    interval = float(open(os.path.join(args.dir, "interval")).read())
    bases = sorted(f[:-8] for f in glob.glob(os.path.join(args.dir, "f*_vdc.png")))
    skip = {int(k) for k in args.skip.split(",") if k}
    frames, durs = [], []
    for n, base in enumerate(bases):
        if n < args.from_ or (args.to is not None and n >= args.to) or n in skip:
            continue
        try:
            vdc = Image.open(base + "_vdc.png").convert("RGB")
            vic = vic_frame(base)
        except (OSError, ValueError, IndexError):
            continue                                  # a frame that wasn't written in full
        m = 4                                         # a margin round each screen
        vdc = vdc.crop((112 - m, 39 - m, 752 + m, 239 + m))   # the 640x200 text area
        vic = vic.resize((320, 200), Image.NEAREST)
        out = Image.new("RGB", (320 + 2 * m + 6 + vdc.width, vdc.height), (40, 40, 40))
        out.paste((0, 0, 0), (0, 0, 320 + 2 * m, vdc.height))
        out.paste(vic, (m, m))
        out.paste(vdc, (320 + 2 * m + 6, 0))
        if frames and sum(1 for a, b in zip(out.convert("L").tobytes(),
                                            frames[-1].convert("L").tobytes())
                          if a != b) <= args.still:     # only the cursor blinked
            durs[-1] = min(durs[-1] + interval, args.hold)
            continue
        frames.append(out)
        durs.append(interval)
    # one palette for every frame: the colours that appear, exactly
    colours = set()
    for f in frames:
        colours.update(c for _, c in f.getcolors(1 << 16))
    colours = sorted(colours)
    assert len(colours) <= 256, len(colours)
    pal = Image.new("P", (1, 1))
    pal.putpalette([v for c in colours for v in c] + [0] * 3 * (256 - len(colours)))
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    durs[-1] = max(durs[-1], args.hold)
    q[0].save(args.out, save_all=True, append_images=q[1:], loop=0,
              duration=[round(d * 1000) for d in durs], optimize=True)
    print(args.out, len(q), "frames", f"{sum(durs):.1f}s", os.path.getsize(args.out), "bytes")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture")
    c.add_argument("port", type=int)
    c.add_argument("dir")
    c.add_argument("--seconds", type=float, default=60)
    c.add_argument("--interval", type=float, default=0.25)
    c.add_argument("--at", action="append", default=[])
    b = sub.add_parser("build")
    b.add_argument("dir")
    b.add_argument("out")
    b.add_argument("--from", dest="from_", type=int, default=0)
    b.add_argument("--to", type=int, default=None)
    b.add_argument("--hold", type=float, default=3.0)
    b.add_argument("--skip", default="", help="frame numbers to leave out, e.g. 64,65")
    b.add_argument("--still", type=int, default=100,
                   help="frames that differ in fewer pixels than this are the same frame")
    args = ap.parse_args()
    capture(args) if args.cmd == "capture" else build(args)


if __name__ == "__main__":
    main()
