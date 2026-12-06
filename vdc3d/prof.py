#!/usr/bin/env python3
"""Profile render() in the 6502 simulator: cycles by code label."""
import random
import sys

import gen
import sim
from check import labels

L = labels()
labs = sorted((a, n) for n, a in L.items() if 0x1C00 <= a < 0x2800 and not n.startswith("@"))


def where(pc):
    name = None
    for a, n in labs:
        if a > pc:
            break
        name = n
    return name


def main(n=10, groups=None):
    mpu = sim.machine()
    m = mpu.memory
    prof = {}
    rnd = random.Random(3)
    for _ in range(n):
        while True:
            px, py = rnd.randrange(256, 31 * 256), rnd.randrange(256, 31 * 256)
            if gen.MAP[(py >> 8) * 32 + (px >> 8)] == 0:
                break
        a = rnd.randrange(2048)
        for k, v in (("posx", px), ("posy", py), ("ang", a)):
            m[L[k]], m[L[k] + 1] = v & 255, v >> 8
        mpu.sp = 0xFD
        m[0x1FF], m[0x1FE] = 0xFF, 0xFE
        mpu.pc = L["render"]
        while mpu.pc != 0xFFFF:
            c0, pc = mpu.processorCycles, mpu.pc
            mpu.step()
            k = where(pc)
            prof[k] = prof.get(k, 0) + mpu.processorCycles - c0
    tot = sum(prof.values())
    for k, v in sorted(prof.items(), key=lambda kv: -kv[1])[:25]:
        print(f"{k:12} {v / n:8.0f} {100 * v / tot:5.1f}%")
    print("per frame", tot / n)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
