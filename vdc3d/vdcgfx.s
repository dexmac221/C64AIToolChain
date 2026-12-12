; VDCGFX - the C128's VDC written ten ways, live, on the 80-column screen.
;
; Ten striped rows, the same stripes in each, moving one column a pass.
; Every pass each row is written again in its own way, then read back the
; slow, safe way. A way the real chip keeps up with leaves straight
; stripes and a count of 0; one it doesn't breaks its stripes, and its
; count grows. The pass number on the top row shows the test is running.
;
;   the control: the address set again for every byte, slowly
;   waiting for "ready" (status bit 7) before every byte, with 13, 15, 17,
;     21, 25 and 45 CPU cycles from a write to the next look at ready
;     (13 is VDC3D's WAIT mode, 26 its RUNS mode, 45 STARWAKE)
;   the KERNAL's way: R31 selected again before every byte
;   no waiting: a byte every 13 cycles (VDC3D's NOWAIT), every 64 cycles
;
; CPU at 2 MHz, interrupts off. Reset to leave.

VDC_A   = $D600
VDC_D   = $D601
TXT     = $0400         ; the 80x25 text, in CPU RAM
PATX    = $0C00         ; the stripes are PATX+$B0..$FF: lda PATX,x, X = $B0
PAT     = PATX + $B0    ;   to $FF, never crosses a page
CNT     = $0D00         ; the counters, NB bytes each
TOT0    = CNT           ; wrong bytes, all passes (24 bits)
TOT1    = CNT + $10
TOT2    = CNT + $20
BP0     = CNT + $30     ; passes with a wrong byte (16 bits)
BP1     = CNT + $40
NOW     = CNT + $50     ; wrong bytes this pass
NB      = 10            ; striped rows
WHITE   = $0F
GREEN   = $05
RED     = $09
CYAN    = $07

        .zeropage
va:     .res 2          ; VDC address
ptr:    .res 2
cur:    .res 2          ; text cursor
rowp:   .res 2
sp:     .res 2
tmp:    .res 1
w:      .res 1
seen:   .res 1
tq:     .res 2
num:    .res 3
pass:   .res 3
band:   .res 1
bad:    .res 1
cnt:    .res 1
ver:    .res 1
DIG:    .res 8

        .segment "LOADADDR"
        .word $1C01
        .segment "EXEHDR"
        .word @next
        .word 10
        .byte $9E, "7181", 0
@next:  .word 0

.macro SCRB str
        .repeat .strlen(str), i
        .if .strat(str, i) >= 'A' && .strat(str, i) <= 'Z'
        .byte .strat(str, i) - 64
        .else
        .byte .strat(str, i)
        .endif
        .endrepeat
.endmacro
.macro SCR str
        SCRB str
        .byte $FF
.endmacro
.macro PRINT str
        jsr print
        SCR str
.endmacro

        .code
start:  sei
        lda #$0E                ; RAM in bank 0 up to $BFFF, KERNAL, I/O
        sta $FF00
        lda $D011               ; the 40-column screen off
        and #$EF
        sta $D011
        lda #1                  ; 2 MHz
        sta $D030
        lda #$7F
        sta $DC0D
        sta $DD0D
        lda VDC_A
        and #7
        sta ver
        jsr vdcset
        ldx #$5F                ; counters to 0
        lda #0
:       sta CNT,x
        dex
        bpl :-
        sta pass
        sta pass+1
        sta pass+2
        jsr clrtxt
        jsr labels
        jsr show                ; the whole screen once

loop:   inc pass
        bne :+
        inc pass+1
        bne :+
        inc pass+2
:       jsr mkpat
        lda #0
        sta band
bl:     jsr bandva              ; the row, its own way
        jsr sad
:       bit VDC_A
        bpl :-
        ldy #20
        jsr dly
        ldx band
        lda MJL,x
        sta mj+1
        lda MJH,x
        sta mj+2
mj:     jsr $FFFF
        jsr bandva              ; read back
        jsr vband
        ldx band
        lda bad
        sta NOW,x
        beq @ok
        clc
        adc TOT0,x
        sta TOT0,x
        lda TOT1,x
        adc #0
        sta TOT1,x
        lda TOT2,x
        adc #0
        sta TOT2,x
        inc BP0,x
        bne @ok
        inc BP1,x
@ok:    jsr bandtxt
        jsr bandatr
        inc band
        lda band
        cmp #NB
        beq :+
        jmp bl
:       jsr ttl
        lda #0                  ; the text rows that change
        jsr showrow
        lda #2
        sta tmp
:       lda tmp
        jsr showrow
        inc tmp
        inc tmp
        lda tmp
        cmp #2 + 2*NB
        bne :-
        jmp loop

; this pass's stripes: four blocks, four spaces, moving right
mkpat:  ldx #0
:       txa
        sec
        sbc pass
        and #7
        tay
        lda RAMP,y
        sta PAT,x
        inx
        cpx #80
        bne :-
        rts
RAMP:   .byte $A0, $A0, $A0, $A0, $20, $20, $20, $20

; va = the striped row of this band
bandva: lda band
        asl a
        tax
        lda PROW,x
        sta va
        lda PROW+1,x
        sta va+1
        rts
PROW:   .repeat NB, i
        .word (3 + 2*i) * 80
        .endrepeat

; read the row back byte by byte (address set for each), count the wrong
vband:  lda #0
        sta bad
        lda #$B0
        sta cnt
@l:     jsr sad
        ldy #60
        jsr dly
:       bit VDC_A
        bpl :-
        ldy #20
        jsr dly
        lda VDC_D
        ldx cnt
        cmp PATX,x
        beq :+
        inc bad
:       inc va
        bne :+
        inc va+1
:       inc cnt
        bne @l
        rts

; ---------------------------------------------------------------------------
; The ten ways. Each starts with the address set, R31 selected, ready.
MJL:    .byte <mctl, <mp0, <mp1, <mp2, <mp4, <mp6, <mp16, <mker, <mnw13, <mnw64
MJH:    .byte >mctl, >mp0, >mp1, >mp2, >mp4, >mp6, >mp16, >mker, >mnw13, >mnw64

; the control: every byte on its own, address and all, slowly
mctl:   lda #$B0
        sta cnt
@l:     jsr sad
        ldx cnt
        lda PATX,x
        jsr sw31
        inc va
        bne :+
        inc va+1
:       inc cnt
        bne @l
        rts

; The timed loops, each in its own 64 bytes of a page-aligned segment, so
; no branch and no lda PATX,x crosses a page: the cycle counts are exact.
        .segment "TABLES"
; n NOPs: 13 + 2n cycles from a write to the next look at ready
.macro PW n
        .local ld, wt
        ldx #$B0
ld:     lda PATX,x              ; 4
        .repeat n
        nop                     ; 2
        .endrepeat
wt:     bit VDC_A               ; (reads in its 4th cycle)
        bpl wt
        sta VDC_D               ; (writes in its 4th cycle)
        inx                     ; 2
        bne ld                  ; 3
        rts
.endmacro
        .align 64               ; (before the label, or it points at the padding)
mp0:    PW 0
        .align 64
mp1:    PW 1
        .align 64
mp2:    PW 2
        .align 64
mp4:    PW 4
        .align 64
mp6:    PW 6
        .align 64
mp16:   PW 16

; R31 selected again before every byte, as the KERNAL does
        .align 64
mker:   ldx #$B0
        ldy #31
@ld:    lda PATX,x
        sty VDC_A
@wt:    bit VDC_A
        bpl @wt
        sta VDC_D
        inx
        bne @ld
        rts

; no waiting: a byte every 13 cycles, as fast as the CPU goes
        .align 64
mnw13:  ldx #$B0
@l:     lda PATX,x              ; 4
        sta VDC_D               ; 4
        inx                     ; 2
        bne @l                  ; 3
        rts

; no waiting: a byte every 64 cycles
        .align 64
mnw64:  ldx #$B0
@l:     lda PATX,x              ; 4
        sta VDC_D               ; 4
        .repeat 24
        nop                     ; 48
        .endrepeat
        bit tmp                 ; 3
        inx                     ; 2
        bne @l                  ; 3
        rts
        .code

; ---------------------------------------------------------------------------
; Text
BLAB:   .word BL0, BL1, BL2, BL3, BL4, BL5, BL6, BL7, BL8, BL9
BL0:    SCR "CONTROL: ADDRESS EVERY BYTE"
BL1:    SCR "WAIT READY, GAP 13  VDC3D WAIT"
BL2:    SCR "WAIT READY, GAP 15"
BL3:    SCR "WAIT READY, GAP 17"
BL4:    SCR "WAIT READY, GAP 21"
BL5:    SCR "WAIT READY, GAP 25  VDC3D RUNS"
BL6:    SCR "WAIT READY, GAP 45  STARWAKE"
BL7:    SCR "KERNAL WAY: R31 EVERY BYTE"
BL8:    SCR "NO WAIT, 13 CY  VDC3D NOWAIT"
BL9:    SCR "NO WAIT, 64 CYCLES A BYTE"

labels: jsr ttl
        lda #1
        jsr at
        PRINT "    HOW THE ROW BELOW IS WRITTEN   WRONG BYTES READ BACK SLOWLY, 80 A PASS"
        lda #0
        sta band
@b:     lda band
        asl a
        clc
        adc #2
        jsr at
        lda #4
        jsr colA
        lda band
        asl a
        tax
        lda BLAB,x
        sta ptr
        lda BLAB+1,x
        sta ptr+1
        jsr pstr
        jsr bandtxt
        inc band
        lda band
        cmp #NB
        bne @b
        lda #22
        jsr at
        PRINT "ALL THE STRIPES SHOULD BE THE SAME AND MOVE TOGETHER.  GAP: CPU CYCLES"
        lda #23
        jsr at
        PRINT "FROM A WRITE TO THE NEXT LOOK AT THE READY BIT.  BAD: A BYTE WAS EVER WRONG."
        lda #24
        jsr at
        PRINT "LET IT RUN A FEW MINUTES, THEN A PHOTO PLEASE.          RESET TO LEAVE."
        rts

ttl:    lda #0
        jsr at
        PRINT "VDCGFX - THE VDC WRITTEN TEN WAYS.   VDC VERSION "
        lda ver
        ora #'0'
        jsr out
        PRINT ", CPU 2 MHZ.   PASS "
        lda pass
        sta num
        lda pass+1
        sta num+1
        lda pass+2
        sta num+2
        lda #7
        jmp pnum

; this band's text: OK/BAD and the numbers
bandtxt:
        lda band
        asl a
        clc
        adc #2
        jsr at
        ldx band
        lda TOT0,x
        ora TOT1,x
        ora TOT2,x
        bne :+
        PRINT "OK "
        jmp @n
:       PRINT "BAD"
@n:     lda #35
        jsr colA
        PRINT "NOW "
        ldx band
        lda NOW,x
        sta num
        lda #0
        sta num+1
        sta num+2
        lda #2
        jsr pnum
        PRINT "  ALL "
        ldx band
        lda TOT0,x
        sta num
        lda TOT1,x
        sta num+1
        lda TOT2,x
        sta num+2
        lda #8
        jsr pnum
        PRINT "  PASSES WITH ANY "
        ldx band
        lda BP0,x
        sta num
        lda BP1,x
        sta num+1
        lda #0
        sta num+2
        lda #6
        jmp pnum

; this band's OK/BAD colour (attributes at $0800)
bandatr:
        jsr bandva
        sec
        lda va
        sbc #80                 ; its text row
        sta va
        lda va+1
        sbc #0
        clc
        adc #$08
        sta va+1
        jsr sad
        ldx band
        lda TOT0,x
        ora TOT1,x
        ora TOT2,x
        beq :+
        lda #RED
        bne @c
:       lda #GREEN
@c:     sta tmp
        jsr sw31
        lda tmp
        jsr sw31
        lda tmp
        jmp sw31

; ---------------------------------------------------------------------------
; The VDC the slow way: 20 us before looking at ready, 75 us after.
swr:    stx VDC_A               ; register X = A
        ldy #8
        jsr dly
:       bit VDC_A
        bpl :-
        sta VDC_D
        ldy #30
        jmp dly
srd:    stx VDC_A               ; A = register X
        ldy #8
        jsr dly
:       bit VDC_A
        bpl :-
        ldy #30
        jsr dly
        lda VDC_D
        rts
sw31:   bit VDC_A               ; A to VDC RAM (R31 selected), then 75 us
        bpl sw31
        sta VDC_D
        ldy #30
        jmp dly
sad:    ldx #18                 ; the address va, R31 selected
        lda va+1
        jsr swr
        ldx #19
        lda va
        jsr swr
        lda #31
        sta VDC_A
        ldy #30
        jmp dly
dly:    dey                     ; 5 cycles a Y
        bne dly
        rts
dlong:  ldy #0                  ; 1280 cycles an X
:       dey
        bne :-
        dex
        bne dlong
        rts

vdcset: ldx #25                 ; text, attributes on
        jsr srd
        and #$0F
        ora #$40
        jsr swr
        ldx #12                 ; screen at 0, attributes at $0800
        lda #0
        jsr swr
        ldx #13
        jsr swr
        ldx #20
        lda #$08
        jsr swr
        ldx #21
        lda #0
        jsr swr
        ldx #26
        lda #0
        jsr swr
        ldx #10                 ; no cursor
        lda #$20
        jsr swr
        ldx #24                 ; block fill
        jsr srd
        and #$7F
        jsr swr
        lda #<$0800             ; attributes: light cyan
        sta va
        lda #>$0800
        sta va+1
        jsr sad
        lda #CYAN
        jsr sw31
        lda #7
        sta tmp
:       ldx #30
        lda #255
        jsr swr
        ldx #32
        jsr dlong
        dec tmp
        bne :-
        ldx #30
        lda #<(2000-1-7*255)
        jsr swr
        ldx #32
        jsr dlong
        lda #0                  ; white: the text rows
        jsr wrow80
        lda #1
        jsr wrow80
        lda #2
        sta tmp
:       lda tmp
        jsr wrow80
        inc tmp
        inc tmp
        lda tmp
        cmp #2 + 2*NB
        bne :-
        lda #22
        jsr wrow80
        lda #23
        jsr wrow80
        lda #24
        ; fall through
wrow80: tax                     ; attributes of row A: white
        lda #<$0800
        sta va
        lda #>$0800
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
:       jsr sad
        ldx #80
:       lda #WHITE
        jsr sw31
        dex
        bne :-
        rts

; the whole text to the screen, the slow way
show:   lda #0
        sta tmp
:       lda tmp
        jsr showrow
        inc tmp
        lda tmp
        cmp #25
        bne :-
        rts

; text row A to the screen, the slow way (keeps tmp)
showrow:
        jsr at
        lda rowp
        sta ptr
        sec
        sbc #<TXT
        sta va
        lda rowp+1
        sta ptr+1
        sbc #>TXT
        sta va+1
        jsr sad
        ldx #0
@c:     ldy #0
        lda (ptr),y
        jsr sw31
        inc ptr
        bne :+
        inc ptr+1
:       inx
        cpx #80
        bne @c
        rts

; ---------------------------------------------------------------------------
; Text in RAM
clrtxt: lda #<TXT
        sta ptr
        lda #>TXT
        sta ptr+1
        ldx #8                  ; 2048 bytes (2000 are the screen)
        ldy #0
        lda #' '
:       sta (ptr),y
        iny
        bne :-
        inc ptr+1
        dex
        bne :-
        rts
at:     tax                     ; cursor to the start of row A
        lda #<TXT
        sta rowp
        lda #>TXT
        sta rowp+1
:       cpx #0
        beq :+
        clc
        lda rowp
        adc #80
        sta rowp
        bcc *+4
        inc rowp+1
        dex
        jmp :-
:       lda rowp
        sta cur
        lda rowp+1
        sta cur+1
        rts
colA:   clc                     ; cursor to column A of its row
        adc rowp
        sta cur
        lda rowp+1
        adc #0
        sta cur+1
        rts
out:    ldy #0                  ; A at the cursor (keeps A and X)
        sta (cur),y
        inc cur
        bne :+
        inc cur+1
:       rts
pstr:   ldy #0                  ; the string at ptr, to $FF
@l:     lda (ptr),y
        cmp #$FF
        beq @e
        sty tmp
        jsr out
        ldy tmp
        iny
        bne @l
@e:     rts
print:  pla                     ; the string after the JSR, to $FF
        sta sp
        pla
        sta sp+1
@l:     inc sp
        bne :+
        inc sp+1
:       ldy #0
        lda (sp),y
        cmp #$FF
        beq @e
        jsr out
        jmp @l
@e:     lda sp+1
        pha
        lda sp
        pha
        rts

; num (24 bits) to DIG, eight digits
udec:   ldx #0
@d:     lda #'0'
        sta DIG,x
@s:     sec
        lda num
        sbc P0,x
        sta tq
        lda num+1
        sbc P1,x
        sta tq+1
        lda num+2
        sbc P2,x
        bcc @n
        sta num+2
        lda tq+1
        sta num+1
        lda tq
        sta num
        inc DIG,x
        jmp @s
@n:     inx
        cpx #7
        bne @d
        lda num
        ora #'0'
        sta DIG+7
        rts
.define POW10 10000000, 1000000, 100000, 10000, 1000, 100, 10
P0:     .lobytes POW10
P1:     .hibytes POW10
P2:     .bankbytes POW10

pnum:   sta w                   ; num in A places, no leading zeros
        jsr udec
        lda #8
        sec
        sbc w
        tax
        lda #0
        sta seen
@l:     lda DIG,x
        cpx #7
        beq @p
        ldy seen
        bne @p
        cmp #'0'
        bne @nz
        lda #' '
        jsr out
        jmp @nx
@nz:    inc seen
@p:     jsr out
@nx:    inx
        cpx #8
        bne @l
        rts
