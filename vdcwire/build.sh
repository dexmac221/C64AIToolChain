#!/bin/sh
# Build VDCWIRE: tables (gen.py), the C128-mode program (vdcwire.prg), the
# C64-mode one (vdcwire64.prg, for a C128 started in C64 mode, as with a
# Kung Fu Flash), and a disk with both and VDC3D's vdcbench.
set -e
cd "$(dirname "$0")"
python3 gen.py
ca65 -g -o main.o main.s
ld65 -C vdcwire.cfg -m vdcwire.map -Ln vdcwire.lbl -o vdcwire.prg main.o
ca65 -g -D C64 -o main64.o main.s
ld65 -C vdcwire64.cfg -m vdcwire64.map -Ln vdcwire64.lbl -o vdcwire64.prg main64.o
ls -l vdcwire.prg vdcwire64.prg
rm -f vdcwire.d64
c1541 -format "vdcwire,v1" d64 vdcwire.d64 -write vdcwire.prg vdcwire \
      -write vdcwire64.prg vdcwire64 -write ../vdc3d/vdcbench.prg vdcbench >/dev/null
c1541 vdcwire.d64 -list
