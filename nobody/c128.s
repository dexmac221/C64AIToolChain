; NOBODY - C128 helpers that need the KERNAL's bank switching.
;
;   setbnk(bank)        bank for the data of the next LOAD (filename in bank 0)
;   bank1_copy()        copy b1_len bytes from bank 1 b1_src to bank 0 b1_dst
;
; bank1_copy goes through INDFET, the KERNAL's "LDA (zp),Y in any bank"
; routine: about 60 cycles a byte, plenty for text and line pictures.

        .export _setbnk, _bank1_copy
        .export _b1_src, _b1_dst, _b1_len
        .importzp ptr1, ptr2, ptr3

SETBNK  = $FF68
INDFET  = $FF74

        .bss
_b1_src: .res 2
_b1_dst: .res 2
_b1_len: .res 2

        .code

; void __fastcall__ setbnk(unsigned char bank);
_setbnk:
        ldx     #0              ; filename lives in bank 0
        jmp     SETBNK

; void bank1_copy(void);
_bank1_copy:
        lda     _b1_src
        sta     ptr1
        lda     _b1_src+1
        sta     ptr1+1
        lda     _b1_dst
        sta     ptr2
        lda     _b1_dst+1
        sta     ptr2+1
        lda     _b1_len
        sta     ptr3
        lda     _b1_len+1
        sta     ptr3+1
        ldy     #0
@loop:  lda     ptr3
        ora     ptr3+1
        beq     @done
        lda     #ptr1           ; zero-page address of the pointer
        ldx     #1              ; bank 1
        jsr     INDFET          ; A = (ptr1),Y in bank 1; Y is kept
        sta     (ptr2),y
        iny
        bne     @cnt
        inc     ptr1+1
        inc     ptr2+1
@cnt:   lda     ptr3
        bne     @dec
        dec     ptr3+1
@dec:   dec     ptr3
        jmp     @loop
@done:  rts
