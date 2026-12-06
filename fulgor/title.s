; FULGOR's title picture, the first file on the disk: a Koala picture
; (title.kla, made by ../retro.py from title_src.png) shown in VIC bank 3
; - bitmap $E000 in the RAM under the KERNAL, screen $CC00 - where the game
; does not load, so it stays up while the game comes in. Fire or a key
; loads FULGOR.GAME through the KERNAL and RUNs it.

        .segment "LOADADDR"
        .word $0801
        .segment "CODE"
        .org $0801

src     = $fb                   ; zero page pointers (BASIC's spare ones)
dst     = $fd

        .word @next, 10
        .byte $9e, "2061", 0
@next:  .word 0
start:  lda #0                  ; no stale key
        sta $c6
        lda #<pic               ; the bitmap: 8000 bytes to $E000
        sta src
        lda #>pic
        sta src+1
        lda #<$e000
        sta dst
        lda #>$e000
        sta dst+1
        ldx #31                 ; 31 pages...
        ldy #0
@page:  lda (src),y
        sta (dst),y
        iny
        bne @page
        inc src+1
        inc dst+1
        dex
        bne @page
@last:  lda (src),y             ; ... and 64 bytes
        sta (dst),y
        iny
        cpy #64
        bne @last
        ldx #0                  ; screen and colour RAM, 4 x 250 bytes
@sc:    .repeat 4, k
        lda pic + 8000 + k*250,x
        sta $cc00 + k*250,x
        lda pic + 9000 + k*250,x
        sta $d800 + k*250,x
        .endrepeat
        inx
        cpx #250
        bne @sc
        lda pic + 10000         ; background
        sta $d020
        sta $d021
        lda $dd00               ; VIC bank 3 ($C000)
        and #$fc
        sta $dd00
        lda #$38                ; screen $CC00, bitmap $E000
        sta $d018
        lda #$18                ; multicolour
        sta $d016
        lda #$3b                ; bitmap on
        sta $d011
        ldx #lend - lrun - 1    ; the loader to $C800, out of the game's way
@cp:    lda lsrc,x
        sta lrun,x
        dex
        bpl @cp
        jmp lrun

lsrc:                           ; assembled to run at $C800
        .org $c800
lrun:
@wait:  jsr $ffe4               ; a key...
        bne @go
        lda $dc00               ; ... or fire on joystick 2
        and #$10
        bne @wait
@go:    lda #name_end - name
        ldx #<name
        ldy #>name
        jsr $ffbd               ; SETNAM
        lda $ba                 ; the drive this came from (8 if unknown)
        cmp #8
        bcs :+
        lda #8
:       tax
        lda #1
        ldy #1                  ; to the file's own address
        jsr $ffba               ; SETLFS
        lda #0
        jsr $ffd5               ; LOAD
        bcs @fail
        stx $2d                 ; BASIC's end of program
        sty $2e
        ldx #3                  ; "RUN" + RETURN in the keyboard buffer...
:       lda run,x
        sta $0277,x
        dex
        bpl :-
        lda #4
        sta $c6
        jmp $a474               ; ... and BASIC's main loop types it
@fail:  inc $d020               ; no game on the disk: the border flashes
        jmp @fail
name:   .byte "FULGOR.GAME"
name_end:
run:    .byte "RUN", 13
lend:
        .org lsrc + (lend - lrun)

pic:    .incbin "title.kla", 2
