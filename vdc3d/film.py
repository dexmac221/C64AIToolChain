#!/usr/bin/env python3
"""film.py OUT.gif [--sheet SHEET.png]: a GIF of VDC3D playing.

No emulator: the program runs in c128sim.py (its 6502 code, the two RAM
banks, the VDC's memory and registers) with a bot on the joystick. Every
frame the VDC shows is drawn as ref.py's preview draws it - which x128's
picture matches pixel for pixel (tests.py --vice) - and lasts in the GIF
as long as it took the model's C128, so the film runs at the speed the
HUD's FPS says.

The bot reads the pose and the drones' places from memory: it turns to a
drone and fires until it is down, and walks from one point to the next.
--sheet writes every twelfth frame side by side, to look the film over.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

import gen
import ref
from c128sim import C128

UP, DOWN, LEFT, RIGHT, FIRE = 1, 2, 4, 8, 16
FONT = ref.rom_font()


def glyph(alt, code):
    """A character's 8x8 bits: the alternate set (3D characters, HUD font,
    the floor's lines, the trim) or the main one (2x4 mosaic blocks)."""
    if alt:
        rows = (gen.VCHARS[code * 8:code * 8 + 8] if code < 128
                else gen.TRIMCH[(code - gen.TRIM0) * 8:(code - gen.TRIM0) * 8 + 8]
                if code >= gen.TRIM0
                else gen.FLOORCH[(code - gen.FLOORCH0) * 8:(code - gen.FLOORCH0) * 8 + 8]
                if code >= gen.FLOORCH0
                else FONT[(code - 128) * 8:(code - 128) * 8 + 8])
    else:
        rows = [(0xF0 if code >> (2 * (r // 2)) & 1 else 0) |
                (0x0F if code >> (2 * (r // 2) + 1) & 1 else 0) for r in range(8)]
    return np.array([[bits >> (7 - b) & 1 for b in range(8)] for bits in rows], dtype=bool)


GLYPH = {(alt, code): glyph(alt, code) for alt in (0, 1) for code in range(256)}
PALETTE = [v for rgb in ref.RGBI for v in rgb]


def picture(codes, attrs, bg):
    """The VDC's screen (80x25 codes and attributes, the background colour
    of register 26) as a 640x400 picture, each line twice."""
    arr = np.full((200, 640), bg, dtype=np.uint8)
    for i in range(2000):
        g = GLYPH[(attrs[i] >> 7, codes[i])]
        cy, cx = divmod(i, 80)
        arr[cy * 8:cy * 8 + 8, cx * 8:cx * 8 + 8][g] = attrs[i] & 15
    img = Image.fromarray(np.repeat(arr, 2, axis=0), "P")
    img.putpalette(PALETTE)
    return img


class Film:
    def __init__(self):
        self.m = C128()
        self.m.boot()
        self.frames, self.times = [], []

    def shot(self, joy=0):
        """A frame of the game with the joystick held so, and its picture."""
        m = self.m
        m.joy = joy
        m.frames(1)
        codes, attrs = m.shown()
        if not self.frames and not any(codes[:gen.VW * gen.VH]):
            self.t0 = m.clk                     # nothing on show yet
            return
        self.frames.append(picture(codes, attrs, m.vdc.regs[26] & 15))
        self.times.append((m.clk - self.t0) / 2e6)

    # --- the bot -----------------------------------------------------------
    def pose(self):
        m = self.m
        return m.peekw("posx") / 256, m.peekw("posy") / 256, m.peekw("ang")

    def steer(self, tx, ty, tol):
        """The joystick bit that turns towards (tx, ty); 0 when it is ahead,
        within tol (2048 a full turn)."""
        x, y, a = self.pose()
        want = math.atan2(ty - y, tx - x) * 1024 / math.pi
        d = (want - a + 1024) % 2048 - 1024
        return 0 if abs(d) <= tol else (RIGHT if d > 0 else LEFT)

    def wait(self, n, joy=0):
        for _ in range(n):
            self.shot(joy)

    def go(self, tx, ty, near=0.35, limit=120):
        """Walk to (tx, ty): turning on the spot when it is well to one
        side, turning while walking when it is nearly ahead."""
        for _ in range(limit):
            x, y, _ = self.pose()
            if math.hypot(tx - x, ty - y) < near:
                return
            t = self.steer(tx, ty, 40)
            self.shot(UP if not t else t | UP if not self.steer(tx, ty, 200) else t)

    def drone(self, i):
        m = self.m
        if m.peek("OBJT", gen.MAXOBJ)[i] not in gen.DRONES:
            return None
        return ((m.peek("OBJXL", gen.MAXOBJ)[i] | m.peek("OBJXH", gen.MAXOBJ)[i] << 8) / 256,
                (m.peek("OBJYL", gen.MAXOBJ)[i] | m.peek("OBJYH", gen.MAXOBJ)[i] << 8) / 256)

    def kill(self, i, limit=90):
        """Turn to drone i and fire until it is down."""
        for _ in range(limit):
            d = self.drone(i)
            if d is None:
                return
            self.shot(self.steer(*d, 20) or FIRE)

    def save(self, out):
        ms, acc, prev = [], 0.0, 0.0
        for t in self.times:                    # a GIF counts in 1/100 s
            acc += (t - prev) * 1000
            prev = t
            d = max(20, round(acc / 10) * 10)
            acc -= d
            ms.append(d)
        self.frames[0].save(out, save_all=True, append_images=self.frames[1:], duration=ms,
                            loop=0, optimize=False, disposal=1)
        return sum(ms) / 1000


def main():
    out = sys.argv[1]
    f = Film()
    f.wait(26)                      # the title, the view turning
    f.shot(FIRE)                    # a game: the start of the hall
    f.wait(3)
    f.kill(0)                       # the drone in the hall wakes up at once
    f.wait(8)                       # (its explosion)
    f.go(13.5, 17.6)
    f.kill(1)                       # the one behind the pillars
    f.wait(6)
    f.go(18.0, 17.6)                # across the hall and into the east wing
    f.go(20.5, 15.6)
    f.go(24.0, 15.6)
    f.wait(4)
    secs = f.save(out)
    m = f.m
    print(f"{out}: {len(f.frames)} frames, {secs:.1f} s, {os.path.getsize(out) // 1024} KB; "
          f"health {m.peek('health')}, ammo {m.peek('ammo')}, drones left {m.peek('left')}")
    if "--sheet" in sys.argv:
        sel = f.frames[::12]
        sheet = Image.new("RGB", (4 * 320, (len(sel) + 3) // 4 * 200))
        for k, im in enumerate(sel):
            sheet.paste(im.convert("RGB").resize((320, 200)), ((k % 4) * 320, (k // 4) * 200))
        sheet.save(sys.argv[sys.argv.index("--sheet") + 1])


if __name__ == "__main__":
    main()
