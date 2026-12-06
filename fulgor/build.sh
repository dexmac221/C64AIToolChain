#!/bin/bash
# Build FULGOR: assets from assetgen.py, then C and assembly through cl65.
cd "$(dirname "$0")"
python3 assetgen.py || exit 1
python3 music.py || exit 1
rm -f fulgor.prg
if ! cl65 -t c64 -g -Or -Cl ${CFLAGS} ${PROFILE:+--asm-define PROFILE} -C fulgor.cfg -m fulgor.map -Ln fulgor.lbl \
        -o fulgor.prg main.c engine.s game.s sound.s music.s assets.s; then
    echo "Build FAILED (compiler/linker error)"
    exit 1
fi
echo "Built fulgor.prg ($(stat -c%s fulgor.prg) bytes)"
# The disk: the title picture first (title.s shows title.kla, then loads the
# game and RUNs it), the game as FULGOR.GAME.
ca65 -o title.o title.s && ld65 -C title.cfg -o title.prg title.o || exit 1
rm -f fulgor.d64
c1541 -format "fulgor,f2" d64 fulgor.d64 -write title.prg fulgor \
      -write fulgor.prg fulgor.game > /dev/null || exit 1
echo "Built fulgor.d64 (title picture, then the game)"
