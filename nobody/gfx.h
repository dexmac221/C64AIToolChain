/* NOBODY - VIC-II side: one multicolour bitmap picture, 160x200.
 *
 * Bitmap at $A000, colour matrix at $8000 (VIC bank 2), colour RAM $D800.
 * Every picture sets one palette for the whole screen (background + three
 * pens), so the neon lines never clash inside a 4x8 cell.
 */
#ifndef GFX_H
#define GFX_H

/* picture opcodes (same numbers in nobodygen.py) */
#define PIC_END     0
#define PIC_PAL     1   /* bg c1 c2 c3 */
#define PIC_CLEAR   2
#define PIC_PEN     3   /* 0..3 */
#define PIC_MOVE    4   /* x y */
#define PIC_LINE    5   /* x y  (from the pen position) */
#define PIC_RECT    6   /* x0 y0 x1 y1, filled */
#define PIC_DITHER  7   /* x0 y0 x1 y1, checkerboard */
#define PIC_PLOT    8   /* x y */

void gfx_init(void);
void gfx_blank(unsigned char on);
void gfx_draw(void);         /* reads the picture through pic_byte() */

#endif
