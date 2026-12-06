#!/bin/sh
# Build VDC3D: tables (gen.py), then the program (ca65/ld65), a C128 PRG.
set -e
cd "$(dirname "$0")"
python3 gen.py
ca65 -g -o engine.o engine.s
ca65 -o tables.o tables.s
ld65 -C vdc3d.cfg -m vdc3d.map -Ln vdc3d.lbl -o vdc3d.prg engine.o tables.o
ls -l vdc3d.prg
ca65 -o vdcbench.o vdcbench.s
ld65 -C vdc3d.cfg -o vdcbench.prg vdcbench.o 2>/dev/null
rm -f vdc3d.d64
c1541 -format "vdc3d,v3" d64 vdc3d.d64 -write vdc3d.prg vdc3d -write vdcbench.prg vdcbench >/dev/null
c1541 vdc3d.d64 -list
