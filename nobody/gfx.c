/* NOBODY - VIC-II picture renderer (see gfx.h). */
#include <string.h>
#include "gfx.h"

#define POKE(a, v) (*(volatile unsigned char*)(a) = (v))
#define PEEK(a)    (*(volatile unsigned char*)(a))

#define BITMAP ((unsigned char*)0xA000)
#define SCRMAT ((unsigned char*)0x8000)
#define COLRAM ((unsigned char*)0xD800)

static unsigned char* rowptr[200];
static const unsigned char pmask[4] = { 0xC0, 0x30, 0x0C, 0x03 };
static unsigned char pen = 0xFF;            /* pen colour repeated: c * $55 */
static unsigned char curx, cury;

void gfx_blank(unsigned char on)
{
    POKE(0xD011, on ? 0x0B : 0x3B);
}

void gfx_init(void)
{
    unsigned char y;
    for (y = 0; y < 200; ++y)
        rowptr[y] = BITMAP + (unsigned)(y >> 3) * 320 + (y & 7);

    POKE(0xD8, 0xFF);                       /* GRAPHM: KERNAL IRQ leaves the VIC alone */
    gfx_blank(1);
    POKE(0xDD02, PEEK(0xDD02) | 3);
    POKE(0xDD00, (PEEK(0xDD00) & 0xFC) | 0x01);   /* VIC bank 2: $8000-$BFFF */
    POKE(0xD018, 0x08);                     /* matrix $8000, bitmap $A000 */
    POKE(0xD016, 0x18);                     /* multicolour, 40 columns */
    POKE(0xD015, 0);                        /* no sprites */
    POKE(0xD020, 0);
    POKE(0xD021, 0);
    memset(BITMAP, 0, 8000);
    memset(SCRMAT, 0, 1000);
    memset(COLRAM, 0, 1000);
    gfx_blank(0);
}

static void plot(unsigned char x, unsigned char y)
{
    unsigned char* p;
    unsigned char m;
    if (x >= 160 || y >= 200)
        return;
    p = rowptr[y] + ((unsigned)(x & 0xFC) << 1);
    m = pmask[x & 3];
    *p = (*p & ~m) | (pen & m);
}

static void line_to(unsigned char x1, unsigned char y1)
{
    static int dx, dy, err, e2;
    static signed char sx, sy;
    static unsigned char x, y;
    x = curx;
    y = cury;
    if (x1 >= x) { dx = x1 - x; sx = 1; } else { dx = x - x1; sx = -1; }
    if (y1 >= y) { dy = y1 - y; sy = 1; } else { dy = y - y1; sy = -1; }
    err = dx - dy;
    for (;;) {
        plot(x, y);
        if (x == x1 && y == y1)
            break;
        e2 = err << 1;
        if (e2 > -dy) { err -= dy; x += sx; }
        if (e2 < dx)  { err += dx; y += sy; }
    }
    curx = x1;
    cury = y1;
}

static void rect(unsigned char x0, unsigned char y0,
                 unsigned char x1, unsigned char y1, unsigned char dith)
{
    unsigned char x, y;
    for (y = y0;; ++y) {
        for (x = x0;;) {
            if (!dith && (x & 3) == 0 && (unsigned)x + 3 <= x1) {
                *(rowptr[y] + ((unsigned)x << 1)) = pen;
                if (x + 3 == x1)
                    break;
                x += 4;
            } else {
                if (!dith || ((x ^ y) & 1) == 0)
                    plot(x, y);
                if (x == x1)
                    break;
                ++x;
            }
        }
        if (y == y1)
            break;
    }
}

/* the picture is read a byte at a time from bank 1 (data.c) */
extern unsigned char pic_byte(void);

void gfx_draw(void)
{
    unsigned char op, a, b, c, d;
    for (;;) {
        switch (op = pic_byte()) {
        case PIC_PAL:
            a = pic_byte(); b = pic_byte(); c = pic_byte(); d = pic_byte();
            POKE(0xD021, a);
            memset(SCRMAT, (b << 4) | c, 1000);
            memset(COLRAM, d, 1000);
            break;
        case PIC_CLEAR:
            memset(BITMAP, 0, 8000);
            break;
        case PIC_PEN:
            pen = pic_byte() * 0x55;
            break;
        case PIC_MOVE:
            curx = pic_byte();
            cury = pic_byte();
            break;
        case PIC_LINE:
            a = pic_byte(); b = pic_byte();
            line_to(a, b);
            break;
        case PIC_RECT:
        case PIC_DITHER:
            a = pic_byte(); b = pic_byte(); c = pic_byte(); d = pic_byte();
            rect(a, b, c, d, op == PIC_DITHER);
            break;
        case PIC_PLOT:
            a = pic_byte(); b = pic_byte();
            plot(a, b);
            break;
        default:                            /* PIC_END or garbage */
            return;
        }
    }
}
