/* NOBODY - an odyssey for the Commodore 128.
 *
 * The 40-column VIC-II screen shows the pictures, the 80-column VDC screen
 * is the hero's terminal. The engine knows nothing of the story: it loads
 * a menu file and chapter files into bank 1 (see engine.c, and nb.py for
 * the data format). */
#include "gfx.h"
#include "term.h"
#include "engine.h"

int main(void)
{
    term_init();
    gfx_init();
    engine_init();
    engine_run();
    return 0;
}
