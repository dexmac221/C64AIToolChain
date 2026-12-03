#!/bin/bash
# The 2026 Christmas demo in VICE (x64sc, PAL; its default C64 has a 6581 SID, like the SX-64).
#   ./run_xmas.sh            Italian, with sound
#   ./run_xmas.sh en         English
#   add "nosound" to keep it quiet. Remote monitor on port ${PORT:-6510}.
cd "$(dirname "$0")"
SND=-sound
PRG=xmas.prg
for a in "$@"; do
    case $a in
        nosound) SND=+sound ;;
        en)      PRG=xmas_en.prg ;;
        it)      PRG=xmas.prg ;;
    esac
done
env -u LD_LIBRARY_PATH -u GTK_PATH -u GTK_EXE_PREFIX -u GIO_MODULE_DIR \
    -u GTK_IM_MODULE_FILE -u GSETTINGS_SCHEMA_DIR -u LOCPATH \
    -u GDK_PIXBUF_MODULE_FILE -u GDK_PIXBUF_MODULEDIR -u XDG_DATA_HOME \
    nohup setsid x64sc -pal +warp -autostart-warp -speed 100 $SND +VICIIfull \
    -remotemonitor -remotemonitoraddress ip4://127.0.0.1:${PORT:-6510} \
    -autostart "$PRG" > /dev/null 2>&1 < /dev/null &
disown
