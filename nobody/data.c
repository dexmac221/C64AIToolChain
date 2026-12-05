/* NOBODY - access to the data blob in bank 1 (see data.h). */
#include <cbm.h>
#include "data.h"
#include "term.h"
#include "gfx.h"

#define BASE 0x0400

static unsigned dict_off, str_idx, pic_idx;
unsigned info_off;
static unsigned char dict[1400];        /* 128 x2-byte offsets + words */
static unsigned char buf[1200];         /* one string or one picture */

void data_read(void* dst, unsigned off, unsigned len)
{
    b1_src = BASE + off;
    b1_dst = (unsigned)dst;
    b1_len = len;
    bank1_copy();
}

unsigned data_word(unsigned off)
{
    unsigned w;
    data_read(&w, off, 2);
    return w;
}

unsigned char data_load(const char* name)
{
    unsigned end, n;
    setbnk(1);
    cbm_k_setlfs(1, 8, 0);
    cbm_k_setnam(name);
    end = cbm_k_load(0, BASE);
    setbnk(0);
    if (end < BASE + 16 || data_word(0) != 0x424E)    /* "NB" */
        return 1;
    dict_off = data_word(2);
    str_idx = data_word(4);
    pic_idx = data_word(8);
    info_off = data_word(12);
    n = str_idx - dict_off;
    if (n > sizeof dict)
        n = sizeof dict;
    data_read(dict, dict_off, n);
    return 0;
}

static unsigned item(unsigned idx, unsigned id, unsigned* len)
{
    unsigned o[2];
    data_read(o, idx + id * 2, 4);
    *len = o[1] - o[0];
    return o[0];
}

static unsigned text(unsigned id)
{
    unsigned len, off = item(str_idx, id, &len);
    if (len > sizeof buf)
        len = sizeof buf;
    data_read(buf, off, len);
    return len;
}

void print_str(unsigned id)
{
    unsigned len = text(id), i;
    unsigned char c, j, n;
    const unsigned char* w;
    for (i = 0; i < len; ++i) {
        c = buf[i];
        if (!c)
            break;
        if (c & 0x80) {                 /* dictionary word */
            w = dict + *(unsigned*)(dict + (c & 0x7F) * 2);
            n = *w++;
            for (j = 0; j < n; ++j)
                term_putc(w[j]);
        } else {
            term_putc(c);
        }
    }
}

/* pictures are streamed from bank 1 through a small window */
static unsigned pic_pos, pic_left;
static unsigned char pic_i, pic_n;

unsigned char pic_byte(void)
{
    if (pic_i == pic_n) {
        if (!pic_left)
            return 0;                   /* PIC_END */
        pic_n = pic_left > 128 ? 128 : (unsigned char)pic_left;
        data_read(buf, pic_pos, pic_n);
        pic_pos += pic_n;
        pic_left -= pic_n;
        pic_i = 0;
    }
    return buf[pic_i++];
}

void show_pic(unsigned id)
{
    pic_pos = item(pic_idx, id, &pic_left);
    pic_i = pic_n = 0;
    gfx_draw();
}

unsigned char str_decode(unsigned id, unsigned char* out, unsigned char max)
{
    unsigned len = text(id), i;
    unsigned char c, j, n, o = 0;
    const unsigned char* w;
    for (i = 0; i < len && o < max; ++i) {
        c = buf[i];
        if (!c)
            break;
        if (c & 0x80) {
            w = dict + *(unsigned*)(dict + (c & 0x7F) * 2);
            n = *w++;
            for (j = 0; j < n && o < max; ++j)
                out[o++] = w[j];
        } else if (c < 0x7A) {
            out[o++] = c;
        }
    }
    while (o && out[o - 1] == ' ')
        --o;
    return o;
}
