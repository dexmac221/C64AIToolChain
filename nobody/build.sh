#!/bin/sh
# Build NOBODY: the engine (a C128 program), the data files (menu and one
# file per chapter), and a disk image with all of them.
set -e
cd "$(dirname "$0")"
python3 nobodygen.py --previews previews --out disk
cl65 -t c128 -C nobody.cfg -O -Oirs -o nobody.prg -m nobody.map \
     main.c engine.c gfx.c term.c data.c c128.s
rm -f nobody.d64
set -- -format "nobody,nb" d64 nobody.d64 -write nobody.prg nobody
for f in disk/*; do
    set -- "$@" -write "$f" "$(basename "$f")"
done
c1541 "$@" >/dev/null
c1541 nobody.d64 -list
