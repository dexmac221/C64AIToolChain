/* NOBODY - VDC side: the 80-column terminal.
 *
 * Row 0 status bar, row 1 a rule, rows 2-24 the text window. Text always
 * enters on row 24 and the window scrolls up (VDC block copy), so the
 * newest line and the input prompt are at the bottom, like Infocom.
 *
 * Text is VDC screen codes of the lower/upper character set, plus:
 */
#ifndef TERM_H
#define TERM_H

#define T_END    0x00
#define T_NL     0x7F   /* new line */
#define T_PARA   0x7E   /* blank line */
#define T_HI     0x7D   /* highlight colour on */
#define T_LO     0x7C   /* back to the body colour */
#define T_ROOM   0x7B   /* room-name colour on */
#define T_DIM    0x7A   /* dim colour on */

void term_init(void);
void term_status(const unsigned char* left, unsigned char llen,
                 const unsigned char* right, unsigned char rlen);
void term_putc(unsigned char c);
void term_flush(void);
void term_newline(void);
void term_break(void);       /* new line unless already at the start of one */
void term_num(unsigned n);
void term_clear(void);
/* read a line; returns its length; buf gets upper-case ASCII */
unsigned char term_input(char* buf, unsigned char max);

#endif
