#!/bin/sh
# Build NOBODY: the engine (a C128 program), the data files (menu and one
# file per chapter), and a double-sided 1571 disk image (.d71) with all of
# them: the chapters don't fit on one side of a 1541 disk any more.
set -e
cd "$(dirname "$0")"
python3 nobodygen.py --previews previews --out disk
cl65 -t c128 -C nobody.cfg -O -Oirs -o nobody.prg -m nobody.map \
     main.c engine.c gfx.c term.c data.c c128.s
rm -f nobody.d71
set -- -format "nobody,nb" d71 nobody.d71 -write nobody.prg nobody
for f in disk/*; do
    set -- "$@" -write "$f" "$(basename "$f")"
done
c1541 "$@" >/dev/null
c1541 nobody.d71 -list
