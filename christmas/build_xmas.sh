#!/bin/bash
# Build the 2026 Christmas demo, both versions, each with a .d64 for a real drive:
#   xmas.prg    / xmas.d64      Italian (made for the SX-64 video)
#   xmas_en.prg / xmas_en.d64   English, for any C64 and for sharing
# "./build_xmas.sh it" or "./build_xmas.sh en" builds one only.
cd "$(dirname "$0")"
python3 xmas_music.py || exit 1

build() {  # language, output name, disk name
    python3 xmasgen.py --lang "$1" || exit 1
    rm -f "$2.prg"
    if ! cl65 -t c64 -g -Or -C xmas.cfg -m "$2.map" -Ln "$2.lbl" -o "$2.prg" \
            xmas_main.c xmas.s xmas_sound.s xmas_music.s xmas_assets.s xmas_shift.s; then
        echo "Build FAILED ($1)"
        exit 1
    fi
    echo "Built $2.prg ($(stat -c%s "$2.prg") bytes)"
    rm -f "$2.d64"
    c1541 -format "$3,26" d64 "$2.d64" -write "$2.prg" "xmas" >/dev/null 2>&1 \
        && echo "Built $2.d64: LOAD\"XMAS\",8 then RUN"
}

for l in ${1:-en it}; do       # Italian last: the generated sources stay Italian
    case $l in
        it) build it xmas "buon natale" ;;
        en) build en xmas_en "merry christmas" ;;
        *)  echo "unknown language: $l (it, en)"; exit 1 ;;
    esac
done
