#!/usr/bin/env python3
"""VDCWIRE tests, without an emulator: the 6502 program runs in c128sim.py
and the VDC's bitmap is compared with ref.py's frames byte for byte.

  tests.py           all tests
  tests.py --cycles  also the cycles a frame for 1 to 5 ships
"""
import sys
import time

import gen
import ref
from c128sim import C128

VIEW = 80 * gen.VIEWH


def machine(ships, mode=0, cull=1):
    m = C128()
    m.boot()
    m.poke("mode", mode)
    m.poke("nships", ships)
    m.poke("cull", cull)
    return m


def bad_bytes(m, want):
    got = m.vdc.ram[:VIEW]
    return sum(1 for i in range(VIEW) if got[i] != want[i])


def frames(ships, n, cull=1):
    """n frames sent at once (WAIT): the VDC equals the reference each time."""
    m, sc = machine(ships, 0, cull), ref.Scene(ships, bool(cull))
    for f in range(n):
        m.frames(1)
        want = sc.frame()
        bad = bad_bytes(m, want)
        if bad:
            return f"frame {f + 1}: {bad} bytes differ"
    return None


def blank(ships, n):
    """n frames sent in the vertical blanks, then one at once: the VDC must
    equal the reference's last frame."""
    m, sc = machine(ships, 1), ref.Scene(ships)
    m.frames(n)
    m.poke("mode", 0)
    m.frames(1)
    for _ in range(n + 1):
        want = sc.frame()
    bad = bad_bytes(m, want)
    return f"{bad} bytes differ" if bad else None


def ships_change():
    """5 ships, then 2: the three that go are erased."""
    m, sc5 = machine(5), ref.Scene(5)
    m.frames(6)
    for _ in range(6):
        sc5.frame()
    m.poke("nships", 2)
    m.frames(1)
    sc5.ships = 2
    bad = bad_bytes(m, sc5.frame())
    return f"{bad} bytes differ" if bad else None


def hud():
    """The HUD's fixed line is on the bitmap, below the view; and from the
    start a field (F3's ON, columns 52-54 of the second line) is whole: the
    fixed lines overflow the queue, and their queued blanks must not land
    on it after it is drawn."""
    m = C128()
    m.boot()
    field = lambda: bytes(m.vdc.ram[r * 80 + c] for r in range(152, 160) for c in range(52, 55))
    first = field()
    m.frames(2)
    row = gen.VIEWH + 8                     # HUDR1 = 136: the title line
    if not any(m.vdc.ram[row * 80:(row + 8) * 80]):
        return "no title text under the view"
    if first != field():
        return "the ON field is not whole at the start"
    return None


TESTS = [
    ("frames, 1 ship", lambda: frames(1, 30)),
    ("frames, 3 ships", lambda: frames(3, 30)),
    ("frames, 5 ships", lambda: frames(5, 60)),
    ("frames, hidden lines off", lambda: frames(5, 20, cull=0)),
    ("blank mode", lambda: blank(5, 12)),
    ("fewer ships", ships_change),
    ("hud", hud),
]


def main():
    fails = 0
    for name, fn in TESTS:
        t = time.time()
        err = fn()
        fails += bool(err)
        print(f"  {'FAIL' if err else 'ok  '} {name}{': ' + err if err else ''} "
              f"({time.time() - t:.1f} s)")
    if "--cycles" in sys.argv:
        for n in range(1, 6):
            m = machine(n)
            m.frames(3)
            c = m.clk
            m.frames(20)
            print(f"  {n} ships: {(m.clk - c) // 20} cycles a frame")
    print("all passed" if not fails else f"{fails} failed")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
