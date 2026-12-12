#!/bin/sh
# Build VDC3D: tables (gen.py), then the program (ca65/ld65), a C128 PRG,
# and the disks (.d64, .d71) with it, vdcbench, vdcprobe and vdcgfx.
set -e
cd "$(dirname "$0")"
python3 gen.py
ca65 -g -o engine.o engine.s
ca65 -o tables.o tables.s
ld65 -C vdc3d.cfg -m vdc3d.map -Ln vdc3d.lbl -o vdc3d.prg engine.o tables.o
ls -l vdc3d.prg
ca65 -o vdcbench.o vdcbench.s
ld65 -C vdc3d.cfg -o vdcbench.prg vdcbench.o 2>/dev/null
ca65 -o vdcprobe.o vdcprobe.s
ld65 -C vdc3d.cfg -o vdcprobe.prg vdcprobe.o 2>/dev/null
ca65 -o vdcgfx.o vdcgfx.s
ld65 -C vdc3d.cfg -o vdcgfx.prg vdcgfx.o 2>/dev/null
rm -f vdc3d.d64 vdc3d.d71        # the same programs, for a 1541 and a 1571
for t in d64 d71; do
    c1541 -format "vdc3d,v3" $t vdc3d.$t -write vdc3d.prg vdc3d -write vdcbench.prg vdcbench -write vdcprobe.prg vdcprobe -write vdcgfx.prg vdcgfx >/dev/null
done
c1541 vdc3d.d71 -list
