#!/usr/bin/env python3
"""Run VDC3D's 6502 code without the emulator (py65), to check it against
ref.py quickly: render() for a pose, and the cycles it takes.

  sim.py X Y ANGLE        compare one pose
  sim.py --sweep N [FLOOR]   N random poses in open cells (FLOOR 0-3: off,
                             wide, fine, with the ceiling; default: the game's)
"""
import random
import sys

from py65.devices.mpu6502 import MPU
from py65.memory import ObservableMemory

import gen
import ref
from check import labels

L = labels()
PRG = open(__file__.rsplit("/", 1)[0] + "/vdc3d.prg", "rb").read()


def machine():
    mem = ObservableMemory()
    mem.subscribe_to_read([0xD600], lambda addr: 0x80)     # the VDC is always ready
    mpu = MPU(memory=mem)
    load = PRG[0] | PRG[1] << 8
    for i, b in enumerate(PRG[2:]):
        mem[load + i] = b
    for i in range(256):            # the palette, as the start sets it
        mem[L["PAL"] + i] = i
    mem[L["animoff"]] = 1           # its animated colours at phase 0
    call(mpu, L["tabinit"])         # the tables the start makes
    floor(mpu, gen.FLOORDEF)
    call(mpu, L["animate"])
    call(mpu, L["newgame"])         # the objects' working copies
    return mpu


def floor(mpu, mode):
    """The floor, as F3 sets it (gen.FLMODES)."""
    mpu.a = mode
    call(mpu, L["floormode"])


def call(mpu, addr, limit=2_000_000):
    """jsr addr; return the cycles."""
    mpu.sp = 0xFD
    mpu.memory[0x01FF], mpu.memory[0x01FE] = 0xFF, 0xFE   # returns to $FFFF
    mpu.pc = addr
    start = mpu.processorCycles
    while mpu.pc != 0xFFFF:
        mpu.step()
        if mpu.processorCycles - start > limit:
            raise RuntimeError(f"no return, pc={mpu.pc:04x}")
    return mpu.processorCycles - start


def render(px, py, a, mpu=None):
    mpu = mpu or machine()
    m = mpu.memory
    m[L["posx"]], m[L["posx"] + 1] = px & 255, px >> 8
    m[L["posy"]], m[L["posy"] + 1] = py & 255, py >> 8
    m[L["ang"]], m[L["ang"] + 1] = a & 255, a >> 8
    cyc = call(mpu, L["render"])
    cyc2 = call(mpu, L["sprites"])
    call(mpu, L["drawweapon"])
    n = gen.VW * gen.VH
    buf = list(m[L["BUF"]:L["BUF"] + n])
    attr = list(m[L["ATTRROW"]:L["ATTRROW"] + gen.VW])
    attro = list(m[L["ATTRO"]:L["ATTRO"] + n])
    for i in range(n):              # what overlays() does after the copy
        m[L["ATTRO"] + i] = 0
    attrs = [attro[i] or attr[i % gen.VW] for i in range(n)]
    render.sprite_cycles = cyc2
    return buf, attrs, cyc


def compare(px, py, a, mpu=None, verbose=True, mode=None):
    """mode: the floor (None: as the machine is, the default)."""
    if mode is not None:
        mpu = mpu or machine()
        floor(mpu, mode)
    buf, attr, cyc = render(px, py, a, mpu)
    rbuf, rattr = ref.frame(px, py, a, floor=mode)
    bad = [i for i in range(len(rbuf)) if buf[i] != rbuf[i]]
    bada = [i for i in range(len(rattr)) if attr[i] != rattr[i]]
    if verbose:
        print(f"pose {px / 256:.3f} {py / 256:.3f} {a}: {cyc} + {render.sprite_cycles} cycles, "
              f"{len(bad)} cells and {len(bada)} attributes differ")
        for c in sorted({i % gen.VW for i in bad})[:6]:
            print(f"  col {c}: c128 {[buf[r * gen.VW + c] for r in range(gen.VH)]}")
            print(f"  {'':6} ref  {[rbuf[r * gen.VW + c] for r in range(gen.VH)]}")
    return not bad and not bada, cyc


def main():
    if sys.argv[1] == "--sweep":
        rnd = random.Random(1)
        mpu, ok, cycles = machine(), 0, []
        n = int(sys.argv[2])
        mode = int(sys.argv[3]) if len(sys.argv) > 3 else None
        for _ in range(n):
            while True:
                px, py = rnd.randrange(256, 31 * 256), rnd.randrange(256, 31 * 256)
                if gen.MAP[(py >> 8) * 32 + (px >> 8)] == 0:
                    break
            a = rnd.randrange(2048)
            good, cyc = compare(px, py, a, mpu, verbose=False, mode=mode)
            ok += good
            cycles.append(cyc)
            if not good:
                compare(px, py, a, mpu, mode=mode)
        print(f"{ok}/{n} poses identical; cycles min {min(cycles)} "
              f"mean {sum(cycles) // n} max {max(cycles)}")
    else:
        x, y, a = float(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3])
        compare(round(x * 256), round(y * 256), a)


if __name__ == "__main__":
    main()
