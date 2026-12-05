/* NOBODY - VDC 80-column terminal (see term.h). */
#include <cbm.h>
#include "term.h"

#define VDC_A (*(volatile unsigned char*)0xD600)
#define VDC_D (*(volatile unsigned char*)0xD601)

#define SCR   0x0000
#define ATR   0x0800
#define WTOP  2
#define WBOT  24
#define LEFT  1
#define RIGHT 79                    /* text uses columns 1..78 */

/* attributes: bit 7 lower/upper set, bit 6 reverse, low nibble RGBI colour */
#define A_BODY   (0x80 | 7)         /* light cyan */
#define A_HI     (0x80 | 15)        /* white */
#define A_ROOM   (0x80 | 13)        /* light yellow */
#define A_PROMPT (0x80 | 11)        /* light purple */
#define A_STATUS (0xC0 | 6)         /* reverse, dark cyan */
#define A_RULE   (0x80 | 2)         /* dark blue */
#define A_DIM    (0x80 | 6)         /* dark cyan */

static void vw(unsigned char r, unsigned char v)
{
    VDC_A = r;
    while (!(VDC_A & 0x80));
    VDC_D = v;
}

static unsigned char vr(unsigned char r)
{
    VDC_A = r;
    while (!(VDC_A & 0x80));
    return VDC_D;
}

static void vaddr(unsigned a)
{
    vw(18, a >> 8);
    vw(19, (unsigned char)a);
}

static void vput(unsigned char v)
{
    VDC_A = 31;
    while (!(VDC_A & 0x80));
    VDC_D = v;
}

static void vfill(unsigned a, unsigned char v, unsigned n)
{
    unsigned char k;
    vaddr(a);
    vw(24, vr(24) & 0x7F);          /* block write */
    vput(v);
    --n;
    while (n) {
        k = n > 255 ? 255 : (unsigned char)n;
        vw(30, k);
        n -= k;
    }
}

static void vcopy(unsigned dst, unsigned src, unsigned n)
{
    unsigned char k;
    vaddr(dst);
    vw(24, vr(24) | 0x80);          /* block copy */
    vw(32, src >> 8);
    vw(33, (unsigned char)src);
    while (n) {
        k = n > 255 ? 255 : (unsigned char)n;
        vw(30, k);
        n -= k;
    }
    vw(24, vr(24) & 0x7F);
}

static unsigned char tcol = LEFT;
static unsigned char tattr = A_BODY;
static unsigned char wbuf[80], wattr[80], wlen;

static void cursor(unsigned char on)
{
    unsigned a = SCR + WBOT * 80 + tcol;
    vw(14, a >> 8);
    vw(15, (unsigned char)a);
    vw(10, on ? 0x60 : 0x20);       /* blink 1/32 from line 0, or off */
}

void term_init(void)
{
    vw(12, SCR >> 8);  vw(13, 0);   /* display start */
    vw(20, ATR >> 8);  vw(21, 0);   /* attribute start */
    vw(25, 0x47);                   /* text mode, attributes on */
    vw(26, 0xF0);                   /* background black */
    vw(11, 7);                      /* cursor ends on line 7: a block */
    cursor(0);
    vfill(SCR, 32, 2000);
    vfill(ATR, A_BODY, 2000);
    vfill(SCR + 80, 64, 80);        /* rule: horizontal line character */
    vfill(ATR + 80, A_RULE, 80);
    tcol = LEFT;
}

void term_status(const unsigned char* left, unsigned char llen,
                 const unsigned char* right, unsigned char rlen)
{
    unsigned char i;
    vfill(SCR, 32, 80);
    vfill(ATR, A_STATUS, 80);
    vaddr(SCR + 1);
    for (i = 0; i < llen; ++i)
        vput(left[i]);
    vaddr(SCR + 79 - rlen);
    for (i = 0; i < rlen; ++i)
        vput(right[i]);
}

void term_newline(void)
{
    vcopy(SCR + WTOP * 80, SCR + (WTOP + 1) * 80, (WBOT - WTOP) * 80);
    vcopy(ATR + WTOP * 80, ATR + (WTOP + 1) * 80, (WBOT - WTOP) * 80);
    vfill(SCR + WBOT * 80, 32, 80);
    vfill(ATR + WBOT * 80, A_BODY, 80);
    tcol = LEFT;
}

void term_num(unsigned n)
{
    unsigned char d[5], k = 0;
    do {
        d[k++] = '0' + n % 10;
        n /= 10;
    } while (n);
    while (k)
        term_putc(d[--k]);
}

void term_clear(void)
{
    vfill(SCR + WTOP * 80, 32, (WBOT - WTOP + 1) * 80);
    vfill(ATR + WTOP * 80, A_BODY, (WBOT - WTOP + 1) * 80);
    tcol = LEFT;
}

/* finish the current line, if anything is on it */
void term_break(void)
{
    term_flush();
    if (tcol > LEFT)
        term_newline();
}

void term_flush(void)
{
    unsigned char i;
    if (!wlen)
        return;
    if (tcol + wlen > RIGHT)
        term_newline();
    vaddr(SCR + WBOT * 80 + tcol);
    for (i = 0; i < wlen; ++i)
        vput(wbuf[i]);
    vaddr(ATR + WBOT * 80 + tcol);
    for (i = 0; i < wlen; ++i)
        vput(wattr[i]);
    tcol += wlen;
    wlen = 0;
}

void term_putc(unsigned char c)
{
    switch (c) {
    case ' ':
        term_flush();
        if (tcol > LEFT && tcol < RIGHT) {
            vaddr(SCR + WBOT * 80 + tcol);
            vput(32);
            ++tcol;
        }
        break;
    case T_NL:
        term_flush();
        term_newline();
        break;
    case T_PARA:
        term_flush();
        term_newline();
        term_newline();
        break;
    case T_HI:   term_flush(); tattr = A_HI;   break;
    case T_LO:   term_flush(); tattr = A_BODY; break;
    case T_ROOM: term_flush(); tattr = A_ROOM; break;
    case T_DIM:  term_flush(); tattr = A_DIM;  break;
    default:
        if (wlen < RIGHT - LEFT) {
            wbuf[wlen] = c;
            wattr[wlen] = tattr;
            ++wlen;
        }
        break;
    }
}

unsigned char term_input(char* buf, unsigned char max)
{
    unsigned char k, len = 0;
    term_flush();
    if (tcol > LEFT)
        term_newline();
    tattr = A_PROMPT;
    term_putc('>' );
    term_flush();
    tcol += 1;
    cursor(1);
    for (;;) {
        k = cbm_k_getin();
        if (!k)
            continue;
        if (k == 13)
            break;
        if (k == 20) {                      /* DEL */
            if (len) {
                --len;
                --tcol;
                vaddr(SCR + WBOT * 80 + tcol);
                vput(32);
                cursor(1);
            }
            continue;
        }
        if (len >= max || tcol >= RIGHT)
            continue;
        if (k >= 0x20 && k <= 0x3F) {       /* space, digits, punctuation */
            buf[len] = k;
        } else if (k >= 0x41 && k <= 0x5A) {    /* unshifted letter */
            buf[len] = k;
            k -= 0x40;                          /* lower-case screen code */
        } else if (k >= 0xC1 && k <= 0xDA) {    /* shifted letter */
            buf[len] = k - 0x80;
            k -= 0x80;                          /* upper-case screen code */
        } else {
            continue;
        }
        ++len;
        vaddr(SCR + WBOT * 80 + tcol);
        vput(k);
        vaddr(ATR + WBOT * 80 + tcol);
        vput(A_PROMPT);
        ++tcol;
        cursor(1);
    }
    cursor(0);
    buf[len] = 0;
    tattr = A_BODY;
    term_newline();
    return len;
}
