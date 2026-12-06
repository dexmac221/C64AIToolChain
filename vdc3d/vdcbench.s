; VDCBENCH - how fast is the C128's VDC? CPU at 2 MHz, times from CIA 2
; timer A (microseconds, strictly CIA ticks), results on the 80-column screen.
;
;   the VDC version (status bits 0-2) and the registers that set the frame
;   1000 bytes: write waiting for "ready", write not waiting (then read back:
;     how many are wrong), block fill, block copy, read waiting
;   100 short block fills of 10 bytes (the cost of starting one)
;   writes waiting for "ready", while status bit 5 (vertical blank) is 0,
;     then while it is 1: how many bytes fit in each period; the first
;     again without the VDC's memory refresh cycles (R36 = 0)
;   block copy and block fill of 500, started with the display rows, then
;     with the vertical blank
;   256 bytes written without waiting inside the vertical blank, one every
;     6, 8, 12 CPU cycles, then read back: how many are wrong
;   bytes written without waiting over a whole frame, one every 18 ... 100
;     cycles, then read back: the slowest pace that loses bytes
;
; Then SPACE switches the screen to 80x50 cells (8x4 pixels each) with a
; colour test, the mode a "chunky" engine would use. Reset to leave.
;
; Run it on a real C128 and in an emulator, and compare.

VDC_A   = $D600
VDC_D   = $D601
AREA    = $1000         ; test bytes here (not on the screen shown)
AREA2   = $1400
NSLIDE  = 41            ; NOPs in the pacing slide
R4I     = 1             ; where R4 and R7 are in REGN / REGV
R7I     = 4
R36I    = 9

        .zeropage
va:     .res 2
cnt:    .res 2
t0:     .res 2
res:    .res 2
num:    .res 2
digit:  .res 1
bad:    .res 2
ptr:    .res 2
vl:     .res 2
want:   .res 1
line:   .res 1
tmp:    .res 1
xx:     .res 1
yy:     .res 1
slidev: .res 2          ; JMP (slidev): kept in zero page, away from a page end
nlo:    .res 1          ; byte count of a paced test, as X/Y loop counters
nhi:    .res 1

        .segment "LOADADDR"
        .word $1C01
        .segment "EXEHDR"
        .word @next
        .word 10
        .byte $9E, "7181", 0
@next:  .word 0

        .code
start:  sei
        lda #$0E                ; RAM in bank 0 up to $BFFF, KERNAL, I/O
        sta $FF00
        lda $D011
        and #$EF
        sta $D011
        lda #1                  ; 2 MHz
        sta $D030
        lda #$7F
        sta $DC0D
        sta $DD0D
        lda #$FF
        sta $DD04
        sta $DD05
        lda #$11
        sta $DD0E
        ldx #0                  ; the frame registers, before touching any
:       stx tmp
        lda REGN,x
        tax
        jsr vdcr
        ldx tmp
        sta REGV,x
        inx
        cpx #NREGS
        bne :-
        ldx #25                 ; text, attributes on
        jsr vdcr
        and #$0F
        ora #$40
        jsr vdcw
        ldx #12
        lda #0
        jsr vdcw
        ldx #13
        jsr vdcw
        ldx #20
        lda #$08
        jsr vdcw
        ldx #21
        lda #0
        jsr vdcw
        ldx #26
        lda #0
        jsr vdcw
        ldx #10
        lda #$20
        jsr vdcw
        lda #0                  ; clear the screen, light cyan text
        sta va
        sta va+1
        lda #<2000
        sta vl
        lda #>2000
        sta vl+1
        lda #$20
        jsr fill
        lda #<$0800
        sta va
        lda #>$0800
        sta va+1
        lda #<2000
        sta vl
        lda #>2000
        sta vl+1
        lda #7
        jsr fill
        jsr title
        jsr info

        ; 0. write, waiting
        jsr setarea
        jsr tstart
        ldx #<1000
        ldy #>1000+1
w1:     txa
:       bit VDC_A
        bpl :-
        sta VDC_D
        dex
        bne w1
        dey
        bne w1
        jsr tstop
        lda #0
        jsr report

        ; 1. write, not waiting; then read back
        jsr setarea
:       bit VDC_A
        bpl :-
        jsr tstart
        ldx #<1000
        ldy #>1000+1
w2:     txa
        eor #$5A
        sta VDC_D
        dex
        bne w2
        dey
        bne w2
        jsr tstop
        ldx #<1000
        ldy #>1000+1
        jsr verify
        lda #1
        jsr report
        jsr reportbad

        ; 2. block fill: one byte, then 999 more by the VDC
        jsr setarea
        ldx #24
        jsr vdcr
        and #$7F
        jsr vdcw
        lda #31
        sta VDC_A
        jsr tstart
        lda #$AA
:       bit VDC_A
        bpl :-
        sta VDC_D
        ldx #30
        lda #255
        jsr vdcw
        lda #255
        jsr vdcw
        lda #255
        jsr vdcw
        lda #<(1000-1-3*255)
        jsr vdcw
:       bit VDC_A               ; until the VDC has finished
        bpl :-
        jsr tstop
        lda #2
        jsr report

        ; 3. block copy, AREA to AREA2
        lda #<AREA2
        sta va
        lda #>AREA2
        sta va+1
        jsr vaddr
        ldx #24
        jsr vdcr
        ora #$80
        jsr vdcw
        ldx #32
        lda #>AREA
        jsr vdcw
        ldx #33
        lda #<AREA
        jsr vdcw
        jsr tstart
        ldx #30
        lda #250
        jsr vdcw
        lda #250
        jsr vdcw
        lda #250
        jsr vdcw
        lda #250
        jsr vdcw
:       bit VDC_A
        bpl :-
        jsr tstop
        ldx #24
        jsr vdcr
        and #$7F
        jsr vdcw
        lda #3
        jsr report

        ; 4. read, waiting
        jsr setarea
        jsr tstart
        ldx #<1000
        ldy #>1000+1
r5:
:       bit VDC_A
        bpl :-
        lda VDC_D
        dex
        bne r5
        dey
        bne r5
        jsr tstop
        lda #4
        jsr report

        ; 5. 100 short fills: one byte, then 9 more by the VDC
        jsr setarea
        jsr tstart
        lda #100
        sta cnt
f6:     lda #$55
:       bit VDC_A
        bpl :-
        sta VDC_D
        lda #30
        sta VDC_A
:       bit VDC_A
        bpl :-
        lda #9
        sta VDC_D
        lda #31
        sta VDC_A
        dec cnt
        bne f6
:       bit VDC_A
        bpl :-
        jsr tstop
        lda #5
        jsr report

        ; 6, 7. write, waiting, during one period of status bit 5 = 0, then 1
        lda #0
        jsr period
        lda #6
        jsr report
        jsr reportcnt
        lda #$20
        jsr period
        lda #7
        jsr report
        jsr reportcnt

        ; 8. the display rows again, without the memory refresh cycles
        ldx #36
        lda #0
        jsr vdcw
        lda #0
        jsr period
        ldx #36
        lda REGV+R36I
        and #$0F
        jsr vdcw
        lda #8
        jsr report
        jsr reportcnt

        ; 9..12. the VDC's own copy and fill, started with the display
        ; rows, then with the vertical blank
        lda #0
        jsr bcopy
        lda #9
        jsr report
        lda #$20
        jsr bcopy
        lda #10
        jsr report
        lda #0
        jsr bfill
        lda #11
        jsr report
        lda #$20
        jsr bfill
        lda #12
        jsr report

        ; 13..15. write without waiting, inside the vertical blank only
        jsr blank6
        lda #13
        jsr report
        jsr reportbad
        jsr blank8
        lda #14
        jsr report
        jsr reportbad
        jsr blank12
        lda #15
        jsr report
        jsr reportbad

        ; 16..20. write without waiting at a fixed pace, over a whole frame
        lda #0
        sta line
paced:  ldx line
        lda PACENL,x
        sta nlo
        lda PACENH,x
        sta nhi
        lda PACE,x
        jsr pacew
        ldx nlo
        ldy nhi
        jsr verify
        lda line
        clc
        adc #16
        jsr report
        jsr reportbad
        inc line
        lda line
        cmp #NPACE
        bne paced

        jmp mode8050

; ---------------------------------------------------------------------------
; Write, waiting for "ready", for one whole period of status bit 5 = want
; ($00 or $20). cnt = bytes written, res = microseconds.
period: sta want
        jsr setarea
        jsr waitst
        jsr tstart
        lda #0
        sta cnt
        sta cnt+1
perl:   .repeat 8
:       bit VDC_A
        bpl :-
        stx VDC_D
        .endrepeat
        lda cnt
        clc
        adc #8
        sta cnt
        bcc :+
        inc cnt+1
:       lda VDC_A
        and #$20
        cmp want
        beq perl
        jmp tstop

; Wait for status bit 5 to become want ($00 display rows, $20 vertical
; blank): for the other state first, then for this one to begin.
waitst:
:       lda VDC_A
        and #$20
        cmp want
        beq :-
:       lda VDC_A
        and #$20
        cmp want
        bne :-
        rts

; Block copy of 500 bytes, AREA to AREA2, started when period A begins.
bcopy:  sta want
        lda #<AREA2
        sta va
        lda #>AREA2
        sta va+1
        jsr vaddr
        ldx #24
        jsr vdcr
        ora #$80
        jsr vdcw
        ldx #32
        lda #>AREA
        jsr vdcw
        ldx #33
        lda #<AREA
        jsr vdcw
        jsr waitst
        jsr tstart
        ldx #30
        lda #250
        jsr vdcw
        lda #250
        jsr vdcw
:       bit VDC_A
        bpl :-
        jsr tstop
        ldx #24
        jsr vdcr
        and #$7F
        jmp vdcw

; Block fill of 500 bytes at AREA2, started when period A begins.
bfill:  sta want
        ldx #24
        jsr vdcr
        and #$7F
        jsr vdcw
        lda #<AREA2
        sta va
        lda #>AREA2
        sta va+1
        jsr vaddr
        jsr waitst
        jsr tstart
        lda #$33
        jsr vput
        ldx #30
        lda #250
        jsr vdcw
        lda #249
        jsr vdcw
:       bit VDC_A
        bpl :-
        jmp tstop

; 256 bytes at AREA without waiting, from the start of the vertical blank,
; one every 6 + 2*nops cycles; then read back (bad = the wrong ones).
.macro BLANKW nops
        .repeat 256
        stx VDC_D               ; 4
        inx                     ; 2
        .repeat nops
        nop
        .endrepeat
        .endrepeat
.endmacro

blank6: jsr blankpre
        BLANKW 0
        jmp blankpost
blank8: jsr blankpre
        BLANKW 1
        jmp blankpost
blank12:
        jsr blankpre
        BLANKW 3
        jmp blankpost

blankpre:
        jsr setarea
        lda #$20
        sta want
        jsr waitst
        jsr tstart
        ldx #0
        rts
blankpost:
        jsr tstop
        jsr setarea
        lda #0
        sta bad
        sta bad+1
        ldx #0
bpl1:   bit VDC_A
        bpl bpl1
        cpx VDC_D
        beq bpl2
        inc bad
        bne bpl2
        inc bad+1
bpl2:   inx
        bne bpl1
        rts

; Write bytes at AREA without waiting (count in nlo/nhi as loop counters),
; one every 18 + 2*A cycles (A NOPs, 0..NSLIDE). res = microseconds.
pacew:  sta tmp
        lda #<(slide+NSLIDE)
        sec
        sbc tmp
        sta slidev
        lda #>(slide+NSLIDE)
        sbc #0
        sta slidev+1
        jsr setarea
:       bit VDC_A               ; start with the VDC ready
        bpl :-
        jsr tstart
        ldx nlo
        ldy nhi
ploop:  txa                     ; 2
        eor #$5A                ; 2
        sta VDC_D               ; 4
        jmp (slidev)            ; 5
slide:  .res NSLIDE, $EA        ; 2 each
        dex                     ; 2
        bne ploop               ; 3
        dey
        bne ploop
        jmp tstop

; Read back the bytes the writers above put at AREA (X, Y: count as they
; had it) and count the wrong ones in bad.
verify: stx tmp
        jsr setarea
        ldx tmp
        lda #0
        sta bad
        sta bad+1
vloop:
:       bit VDC_A
        bpl :-
        txa
        eor #$5A
        cmp VDC_D
        beq :+
        inc bad
        bne :+
        inc bad+1
:       dex
        bne vloop
        dey
        bne vloop
        rts

; ---------------------------------------------------------------------------
; SPACE: 80x50 cells of 8x4 pixels, a colour in each (the attribute),
; the same number of scan lines per frame as before.
mode8050:
        lda #24
        jsr rowaddr
        lda #<TXT_SPACE
        sta ptr
        lda #>TXT_SPACE
        sta ptr+1
        jsr putstr
        lda #$7F
        sta $DC00
:       lda $DC01
        and #$10
        bne :-
go8050: lda #0                  ; screen codes: reverse space, a full block
        sta va
        sta va+1
        lda #<4000
        sta vl
        lda #>4000
        sta vl+1
        lda #$A0
        jsr fill
        lda #<$1000             ; attributes at $1000: the colour test
        sta va
        lda #>$1000
        sta va+1
        jsr vaddr
        lda #0
        sta yy
cty:    lda #0
        sta xx
ctx:    lda xx                  ; top half: bands 4 cells wide;
        lsr a                   ; bottom half: diagonals
        lsr a
        ldy yy
        cpy #25
        bcc :+
        clc
        adc yy
:       and #$0F
        jsr vput
        inc xx
        lda xx
        cmp #80
        bne ctx
        inc yy
        lda yy
        cmp #50
        bne cty
        ldx #20
        lda #>$1000
        jsr vdcw
        ldx #21
        lda #<$1000
        jsr vdcw
        lda REGV+R4I            ; rows of 4 lines: twice as many
        clc
        adc #1
        asl a
        sec
        sbc #1
        ldx #4
        jsr vdcw
        lda REGV+R7I
        asl a
        ldx #7
        jsr vdcw
        lda #50
        ldx #6
        jsr vdcw
        lda #4
        ldx #23
        jsr vdcw
        lda #3
        ldx #9
        jsr vdcw
done:   jmp done

; ---------------------------------------------------------------------------
vdcw:   stx VDC_A
:       bit VDC_A
        bpl :-
        sta VDC_D
        rts
vdcr:   stx VDC_A
:       bit VDC_A
        bpl :-
        lda VDC_D
        rts
vaddr:  ldx #18
        lda va+1
        jsr vdcw
        ldx #19
        lda va
        jsr vdcw
        lda #31
        sta VDC_A
        rts
vput:   bit VDC_A
        bpl vput
        sta VDC_D
        rts
setarea:
        lda #<AREA
        sta va
        lda #>AREA
        sta va+1
        jmp vaddr

; vl bytes (at least 1) of A at va, by block fill
fill:   pha
        ldx #24
        jsr vdcr
        and #$7F
        jsr vdcw
        jsr vaddr
        pla
        jsr vput
        lda vl
        bne :+
        dec vl+1
:       dec vl
fillp:  lda vl+1
        bne fill255
        lda vl
        beq filld
        ldx #30
        jsr vdcw
        jmp filld
fill255:
        lda #255
        ldx #30
        jsr vdcw
        lda vl
        sec
        sbc #255
        sta vl
        bcs fillp
        dec vl+1
        jmp fillp
filld:
:       bit VDC_A
        bpl :-
        rts

readt:  lda $DD05
        ldx $DD04
        cmp $DD05
        bne readt
        rts
tstart: jsr readt
        sta t0+1
        stx t0
        rts
tstop:  jsr readt
        stx res
        sta res+1
        sec
        lda t0
        sbc res
        sta res
        lda t0+1
        sbc res+1
        sta res+1
        rts

; text line A (0..15) with the result in microseconds, on screen row 3+A
report: pha
        clc
        adc #3
        jsr rowaddr
        pla
        asl a
        tax
        lda LINES,x
        sta ptr
        lda LINES+1,x
        sta ptr+1
        jsr putstr
        lda res
        sta num
        lda res+1
        sta num+1
        jsr putnum
        lda #<TXT_US
        sta ptr
        lda #>TXT_US
        sta ptr+1
        jmp putstr

reportbad:
        lda #<TXT_BAD
        sta ptr
        lda #>TXT_BAD
        sta ptr+1
        jsr putstr
        lda bad
        sta num
        lda bad+1
        sta num+1
        jmp putnum

reportcnt:
        lda #<TXT_CNT
        sta ptr
        lda #>TXT_CNT
        sta ptr+1
        jsr putstr
        lda cnt
        sta num
        lda cnt+1
        sta num+1
        jmp putnum

title:  lda #0
        jsr rowaddr
        lda #<TXT_TITLE
        sta ptr
        lda #>TXT_TITLE
        sta ptr+1
        jmp putstr

info:   lda #1                  ; the version and the frame registers
        jsr rowaddr
        lda #<TXT_VER
        sta ptr
        lda #>TXT_VER
        sta ptr+1
        jsr putstr
        lda VDC_A
        and #7
        ora #$30
        jsr vput
        ldx #0
:       stx tmp
        lda #<TXT_R
        sta ptr
        lda #>TXT_R
        sta ptr+1
        jsr putstr
        ldx tmp
        lda REGN,x
        jsr putdec2
        lda #$3D                ; =
        jsr vput
        ldx tmp
        lda REGV,x
        jsr puthex
        ldx tmp
        inx
        cpx #NREGS
        bne :-
        rts

rowaddr:                        ; VDC address = row A * 80 + 1
        tax
        lda #1
        sta va
        lda #0
        sta va+1
:       cpx #0
        beq :+
        clc
        lda va
        adc #80
        sta va
        bcc *+4
        inc va+1
        dex
        jmp :-
:       jmp vaddr

putstr: ldy #0                  ; screen codes until $FF
:       lda (ptr),y
        cmp #$FF
        beq :+
        jsr vput
        iny
        bne :-
:       rts

putnum: ldx #0                  ; five digits
@next:  lda #$30
        sta digit
@sub:   lda num
        sec
        sbc powl,x
        tay
        lda num+1
        sbc powh,x
        bcc @nod
        sta num+1
        sty num
        inc digit
        bne @sub
@nod:   lda digit
        jsr vput
        inx
        cpx #4
        bne @next
        lda num
        ora #$30
        jmp vput
powl:   .byte <10000, <1000, <100, <10
powh:   .byte >10000, >1000, >100, >10

putdec2:                        ; A (0..99), no leading zero
        ldx #$30
:       cmp #10
        bcc :+
        sbc #10
        inx
        bne :-
:       pha
        cpx #$30
        beq :+
        txa
        jsr vput
:       pla
        ora #$30
        jmp vput

puthex: pha
        lsr a
        lsr a
        lsr a
        lsr a
        jsr hexd
        pla
        and #$0F
hexd:   cmp #10
        bcc :+
        sbc #9                  ; A-F: screen codes 1-6
        jmp vput
:       ora #$30
        jmp vput

; the registers read at the start
REGN:   .byte 0, 4, 5, 6, 7, 9, 22, 23, 25, 36
NREGS   = * - REGN
REGV:   .res NREGS

; NOPs for the paced writes: 18, 32, 50, 80, 100 cycles a byte
; and how many bytes: at least one 20 ms frame, under the timer's 65 ms
PACE:   .byte 0, 7, 16, 31, 41
NPACE   = * - PACE
PACENL: .byte <2000, <2000, <1000, <1000, <1000
PACENH: .byte >2000+1, >2000+1, >1000+1, >1000+1, >1000+1

.macro SCR str
        .repeat .strlen(str), i
        .if .strat(str, i) >= 'A' && .strat(str, i) <= 'Z'
        .byte .strat(str, i) - 64
        .else
        .byte .strat(str, i)
        .endif
        .endrepeat
        .byte $FF
.endmacro

TXT_TITLE: SCR "VDC BENCHMARK 3 - CPU AT 2 MHZ, TIMES IN MICROSECONDS (CIA TICKS)"
TXT_VER:   SCR "VDC VERSION "
TXT_R:     SCR " R"
TXT_US:    SCR " US"
TXT_BAD:   SCR "  WRONG: "
TXT_CNT:   SCR "  BYTES: "
TXT_SPACE: SCR "SPACE: 80X50 CELLS, COLOUR TEST (RESET TO LEAVE)"
L0:        SCR "1000 WRITES, WAITING FOR READY:          "
L1:        SCR "1000 WRITES, NOT WAITING:                "
L2:        SCR "BLOCK FILL OF 1000:                      "
L3:        SCR "BLOCK COPY OF 1000:                      "
L4:        SCR "1000 READS, WAITING FOR READY:           "
L5:        SCR "100 BLOCK FILLS OF 10:                   "
L6:        SCR "WRITES WAITING, WHILE STATUS BIT 5 = 0:  "
L7:        SCR "WRITES WAITING, WHILE STATUS BIT 5 = 1:  "
L8:        SCR "WRITES WAITING, BIT 5 = 0, WITH R36 = 0: "
L9:        SCR "BLOCK COPY OF 500 FROM DISPLAY START:    "
L10:       SCR "BLOCK COPY OF 500 FROM BLANK START:      "
L11:       SCR "BLOCK FILL OF 500 FROM DISPLAY START:    "
L12:       SCR "BLOCK FILL OF 500 FROM BLANK START:      "
L13:       SCR "256 WRITES NOT WAITING IN BLANK,  6 CYC: "
L14:       SCR "256 WRITES NOT WAITING IN BLANK,  8 CYC: "
L15:       SCR "256 WRITES NOT WAITING IN BLANK, 12 CYC: "
L16:       SCR "2000 WRITES NOT WAITING, EVERY  18 CYC:  "
L17:       SCR "2000 WRITES NOT WAITING, EVERY  32 CYC:  "
L18:       SCR "1000 WRITES NOT WAITING, EVERY  50 CYC:  "
L19:       SCR "1000 WRITES NOT WAITING, EVERY  80 CYC:  "
L20:       SCR "1000 WRITES NOT WAITING, EVERY 100 CYC:  "
LINES:     .word L0, L1, L2, L3, L4, L5, L6, L7
           .word L8, L9, L10, L11, L12, L13, L14, L15
           .word L16, L17, L18, L19, L20
