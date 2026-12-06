; VDCBENCH - how fast is the C128's VDC? CPU at 2 MHz, times from CIA 2
; timer A (microseconds), 1000 bytes each, results on the 80-column screen.
;
;   write, waiting for "ready" before each byte
;   write, not waiting (then the bytes are read back: how many are wrong)
;   block fill (the VDC writes the same byte itself)
;   block copy (the VDC copies inside its own memory)
;   read, waiting before each byte
;
;   100 short block fills of 10 bytes (the cost of starting one)
;
; Run it on a real C128 and in an emulator, and compare.

VDC_A   = $D600
VDC_D   = $D601
N       = 1000
AREA    = $1000         ; test bytes here (not on the screen shown)
AREA2   = $1400

        .zeropage
va:     .res 2
cnt:    .res 2
t0:     .res 2
res:    .res 2
num:    .res 2
digit:  .res 1
bad:    .res 2
line:   .res 1
ptr:    .res 2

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
        lda #<$0000             ; clear the screen, light cyan text
        sta va
        lda #>$0000
        sta va+1
        jsr vaddr
        ldy #<2000
        ldx #>2000+1
:       lda #$20
        jsr vput
        dey
        bne :-
        dex
        bne :-
        lda #<$0800
        sta va
        lda #>$0800
        sta va+1
        jsr vaddr
        ldy #<2000
        ldx #>2000+1
:       lda #7
        jsr vput
        dey
        bne :-
        dex
        bne :-
        lda #0
        sta line
        jsr title

        ; 1. write, waiting
        jsr setarea
        jsr tstart
        ldx #<N
        ldy #>N+1
@w1:    txa
:       bit VDC_A
        bpl :-
        sta VDC_D
        dex
        bne @w1
        dey
        bne @w1
        jsr tstop
        lda #0
        jsr report

        ; 2. write, not waiting; then read back
        jsr setarea
        jsr tstart
        ldx #<N
        ldy #>N+1
@w2:    txa
        eor #$5A
        sta VDC_D
        dex
        bne @w2
        dey
        bne @w2
        jsr tstop
        jsr setarea             ; read back and count the wrong ones
        lda #0
        sta bad
        sta bad+1
        ldx #<N
        ldy #>N+1
@r2:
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
        bne @r2
        dey
        bne @r2
        lda #1
        jsr report
        jsr reportbad

        ; 3. block fill: one byte, then 999 more by the VDC
        ldx #24
        jsr vdcr
        and #$7F
        jsr vdcw
        jsr setarea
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
        lda #N-1-3*255
        jsr vdcw
:       bit VDC_A               ; until the VDC has finished
        bpl :-
        jsr tstop
        lda #2
        jsr report

        ; 4. block copy, AREA to AREA2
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

        ; 5. read, waiting
        jsr setarea
        jsr tstart
        ldx #<N
        ldy #>N+1
@r5:
:       bit VDC_A
        bpl :-
        lda VDC_D
        dex
        bne @r5
        dey
        bne @r5
        jsr tstop
        lda #4
        jsr report

        ; 6. 100 short fills: one byte, then 9 more by the VDC
        jsr setarea
        jsr tstart
        lda #100
        sta cnt
@f6:    lda #$55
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
        bne @f6
:       bit VDC_A
        bpl :-
        jsr tstop
        lda #5
        jsr report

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

; text line A (0..4) with the result in microseconds, on screen row 3+2A
report: pha
        asl a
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

title:  lda #1
        jsr rowaddr
        lda #<TXT_TITLE
        sta ptr
        lda #>TXT_TITLE
        sta ptr+1
        jmp putstr

rowaddr:                        ; VDC address = row A * 80 + 2
        tax
        lda #2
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

TXT_TITLE: SCR "VDC BENCHMARK - 1000 BYTES, CPU AT 2 MHZ, TIMES IN MICROSECONDS"
TXT_US:    SCR " US"
TXT_BAD:   SCR "   WRONG BYTES: "
L0:        SCR "WRITE, WAITING FOR READY:   "
L1:        SCR "WRITE, NOT WAITING:         "
L2:        SCR "BLOCK FILL:                 "
L3:        SCR "BLOCK COPY:                 "
L4:        SCR "READ, WAITING FOR READY:    "
L5:        SCR "100 FILLS OF 10 BYTES:      "
LINES:     .word L0, L1, L2, L3, L4, L5
