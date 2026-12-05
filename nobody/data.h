/* NOBODY - adventure data in bank 1: one file at a time (the menu, or one
 * chapter), loaded at $0400.
 *
 * Header (little-endian words, offsets relative to $0400):
 *   0 'N' 'B'   2 dict   4 strings index   6 string count
 *   8 pictures index   10 picture count   12 info block
 *   14 kind (0 menu, 1 chapter)   15 format version
 * An index holds count+1 offsets, so item i spans off[i]..off[i+1].
 */
#ifndef DATA_H
#define DATA_H

extern unsigned b1_src, b1_dst, b1_len;
void bank1_copy(void);
void __fastcall__ setbnk(unsigned char bank);

unsigned char data_load(const char* name);  /* 0 = ok */
unsigned data_word(unsigned off);       /* a word from the blob */
void data_read(void* dst, unsigned off, unsigned len);
void print_str(unsigned id);
/* decode a string into screen codes (markup dropped); returns its length */
unsigned char str_decode(unsigned id, unsigned char* out, unsigned char max);
extern unsigned info_off;               /* the info block (header word 12) */
void show_pic(unsigned id);

#endif
