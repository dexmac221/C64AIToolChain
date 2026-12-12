#!/usr/bin/env python3
"""A small Commodore 128 for VDCWIRE's tests, without an emulator
(VDC3D's, with the character ROM added).

The 6502 is py65's. Around it:
- the MMU: $FF00 picks RAM bank 0 or 1 (bit 6) and I/O at $D000 (bit 0
  clear); $D506 sets the RAM the two banks share (bits 0-1 its size, bit 2
  at the bottom, bit 3 at the top);
- the VDC: its registers, 16 KB of memory, writes and reads through R31,
  block fill and block copy (R24 bit 7, R30, R32/R33), done the way VICE's
  src/vdc/vdc-mem.c does them. It is always ready (status bit 7); status
  bit 5, the vertical blank, follows the CPU's cycle count: the last
  7.2 ms of every 20 ms at 2 MHz;
- of the CIAs, what the program reads: joystick 2 and the keyboard matrix,
  the time of day's seconds, CIA 2's timer A (free-running at 1 MHz) and
  timer B's one-shot (bit 0 of $DD0F).

It is not cycle exact: it checks what the program does, not how fast the
real VDC takes it.
"""
import os

from py65.devices.mpu6502 import MPU

HERE = os.path.dirname(os.path.abspath(__file__))
CPU_HZ = 2_000_000
FRAME = CPU_HZ // 50            # a PAL frame, in CPU cycles
BLANK = FRAME * 72 // 200       # its vertical blank, 7.2 ms of 20


def labels(path=os.path.join(HERE, "vdcwire.lbl")):
    out = {}
    for line in open(path):
        p = line.split()
        if len(p) == 3 and p[0] == "al":
            out[p[2].lstrip(".")] = int(p[1], 16)
    return out


class VDC:
    def __init__(self):
        self.ram = bytearray(0x4000)
        self.regs = [0] * 64
        self.sel = 0

    def _upd(self):
        return self.regs[18] << 8 | self.regs[19]

    def _setupd(self, a):
        self.regs[18], self.regs[19] = a >> 8 & 255, a & 255

    @staticmethod
    def status(clk):
        return 0x80 | (0x20 if clk % FRAME >= FRAME - BLANK else 0) | 2

    def write(self, v):
        r = self.sel
        self.regs[r] = v
        if r == 31:                             # a byte at the update address
            a = self._upd()
            self.ram[a & 0x3FFF] = v
            self._setupd(a + 1)
        elif r == 30:                           # word count: fill or copy
            n, a = v or 256, self._upd()
            if self.regs[24] & 0x80:
                s = self.regs[32] << 8 | self.regs[33]
                for i in range(n):
                    self.ram[(a + i) & 0x3FFF] = self.ram[(s + i) & 0x3FFF]
                s += n
                self.regs[31] = self.ram[(s - 1) & 0x3FFF]
                self.regs[32], self.regs[33] = s >> 8 & 255, s & 255
            else:
                for i in range(n):
                    self.ram[(a + i) & 0x3FFF] = self.regs[31]
            self._setupd(a + n)

    def read(self):
        if self.sel == 31:
            a = self._upd()
            self._setupd(a + 1)
            return self.ram[a & 0x3FFF]
        return self.regs[self.sel]


class Memory:
    """The CPU's view: two RAM banks, the I/O page, the MMU's $FF00."""

    def __init__(self, machine):
        self.m = machine
        self.ram = (bytearray(0x10000), bytearray(0x10000))
        self.io = bytearray(0x1000)
        self.cr = 0x3E
        self._remap()

    def _remap(self):
        share = self.io[0x506]
        size = (0x400, 0x1000, 0x2000, 0x4000)[share & 3]
        self.lo = size if share & 4 else 0              # below: always bank 0
        self.hi = 0x10000 - size if share & 8 else 0x10000
        self.cur = self.ram[1] if self.cr & 0x40 else self.ram[0]
        self.io_on = not self.cr & 1

    def __len__(self):
        return 0x10000

    def __getitem__(self, a):
        if 0xD000 <= a < 0xE000:
            if self.io_on:
                return self.m.ioread(a)
            if self.cr & 0x30 == 0:                     # the character ROM
                return CHARGEN[a - 0xD000]
        if a == 0xFF00:
            return self.cr
        if a < self.lo or a >= self.hi:
            return self.ram[0][a]
        return self.cur[a]

    def __setitem__(self, a, v):
        if 0xD000 <= a < 0xE000 and self.io_on:
            self.m.iowrite(a, v)
        elif a == 0xFF00:
            self.cr = v
            self._remap()
        elif a < self.lo or a >= self.hi:
            self.ram[0][a] = v
        else:
            self.cur[a] = v


try:
    CHARGEN = open("/usr/share/vice/C128/chargen", "rb").read()[:4096]
except OSError:
    CHARGEN = bytes(4096)


def font_byte(i):
    """What the VDC holds at $2000 + i when the program starts: the KERNAL's
    font there, here a pattern to recognise after the program copies it."""
    return (i * 37 + 11) & 255


class C128:
    def __init__(self, prg=os.path.join(HERE, "vdcwire.prg"), lbl=None):
        self.L = labels(lbl) if lbl else labels()
        self.mem = Memory(self)
        self.vdc = VDC()
        self.cpu = MPU(memory=self.mem)
        data = open(prg, "rb").read()
        load = data[0] | data[1] << 8
        self.mem.ram[0][load:load + len(data) - 2] = data[2:]
        for i in range(0x1000):
            self.vdc.ram[0x2000 + i] = font_byte(i)
        self.joy = 0            # joystick 2: up 1, down 2, left 4, right 8, fire 16
        self.keys = set()       # keys down: (column, row) of the matrix; F1 = (0, 4)
        self.tb_end = 0

    # --- I/O ---------------------------------------------------------------
    @property
    def clk(self):
        return self.cpu.processorCycles

    def ioread(self, a):
        io = self.mem.io
        if a == 0xD600:
            return self.vdc.status(self.clk)
        if a == 0xD601:
            return self.vdc.read()
        if a == 0xDC00:
            return io[0xC00] & ~self.joy & 255
        if a == 0xDC01:
            col, v = io[0xC00], 0xFF
            for c, r in self.keys:
                if not col >> c & 1:
                    v &= ~(1 << r)
            return v
        if a == 0xDC09:
            s = self.clk // CPU_HZ % 60
            return s // 10 << 4 | s % 10
        if a in (0xDD04, 0xDD05):
            t = (0xFFFF - self.clk // 2) & 0xFFFF
            return t & 255 if a == 0xDD04 else t >> 8
        if a == 0xDD0F:
            return io[0xD0F] & (0xFF if self.clk < self.tb_end else 0xFE)
        return io[a - 0xD000]

    def iowrite(self, a, v):
        if a == 0xD600:
            self.vdc.sel = v & 63
        elif a == 0xD601:
            self.vdc.write(v)
        else:
            self.mem.io[a - 0xD000] = v
            if a == 0xD506:
                self.mem._remap()
            elif a == 0xDD0F and v & 1:
                io = self.mem.io
                self.tb_end = self.clk + (io[0xD06] | io[0xD07] << 8) * 2

    # --- running -----------------------------------------------------------
    def run_to(self, addr, limit=20_000_000):
        cpu, start = self.cpu, self.cpu.processorCycles
        cpu.step()
        while cpu.pc != addr:
            cpu.step()
            if cpu.processorCycles - start > limit:
                raise RuntimeError(f"{addr:04x} not reached in {limit} cycles, pc={cpu.pc:04x}")

    def boot(self):
        """From the program's start to the main loop's first pass."""
        cpu = self.cpu
        cpu.pc, cpu.sp = self.L["start"], 0xFF
        start = cpu.processorCycles
        while cpu.pc != self.L["mainloop"]:
            cpu.step()
            if cpu.processorCycles - start > 30_000_000:
                raise RuntimeError(f"no main loop, pc={cpu.pc:04x}")

    def frames(self, n=1):
        """n passes of the main loop: n frames."""
        for _ in range(n):
            self.run_to(self.L["mainloop"])

    def save(self):
        c = self.cpu
        return (bytes(self.mem.ram[0]), bytes(self.mem.ram[1]), bytes(self.mem.io), self.mem.cr,
                bytes(self.vdc.ram), list(self.vdc.regs), self.vdc.sel, self.tb_end,
                (c.pc, c.sp, c.a, c.x, c.y, c.p, c.processorCycles))

    def load(self, s):
        r0, r1, io, cr, vram, regs, sel, tb, regs6502 = s
        self.mem.ram[0][:], self.mem.ram[1][:], self.mem.io[:] = r0, r1, io
        self.mem.cr = cr
        self.mem._remap()
        self.vdc.ram[:], self.vdc.regs[:], self.vdc.sel, self.tb_end = vram, regs, sel, tb
        c = self.cpu
        c.pc, c.sp, c.a, c.x, c.y, c.p, c.processorCycles = regs6502
        self.joy, self.keys = 0, set()

    # --- looking -----------------------------------------------------------
    def peek(self, name, n=1, bank=0):
        a = self.L[name]
        data = self.mem.ram[bank if a >= 0x4000 else 0][a:a + n]
        return data[0] if n == 1 else list(data)

    def peekw(self, name):
        a = self.L[name]
        return self.mem.ram[0][a] | self.mem.ram[0][a + 1] << 8

    def poke(self, name, *values):
        a = self.L[name]
        for i, v in enumerate(values):
            self.mem.ram[0][a + i] = v & 255

    def shown(self):
        """The screen the VDC shows: 2000 screen codes, 2000 attributes."""
        r, ram = self.vdc.regs, self.vdc.ram
        s, a = r[12] << 8 | r[13], r[20] << 8 | r[21]
        return list(ram[s:s + 2000]), list(ram[a:a + 2000])

    def text(self, row, screen=None):
        """A row of the shown screen as text (the HUD font's codes)."""
        codes = (screen or self.shown()[0])[row * 80:row * 80 + 80]
        out = ""
        for c in codes:
            c &= 0x7F
            out += "@" if c == 0 else chr(c + 64) if c <= 26 else chr(c) if c < 64 else "-"
        return out
