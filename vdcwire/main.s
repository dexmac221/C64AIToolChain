; VDCWIRE - a wireframe test for the C128's VDC: original ships in 3D,
; hidden lines removed, on the 640x200 bitmap, the CPU at 2 MHz.
;
; Two builds of this file. vdcwire.prg runs in C128 mode (BASIC stub at
; $1C01). vdcwire64.prg (-D C64, stub at $0801) runs in C64 mode on a C128:
; the VDC and the 2 MHz are still there, and a C128 that starts in C64 mode
; because of a cartridge (a Kung Fu Flash) never had its VDC set up by the
; KERNAL, so that build sets it up itself.
;
; A frame:
;   draw  each ship: its matrix, the faces that look at the camera, the
;         vertices of the edges to draw, the lines, into one half of the
;         RAM bitmap. The bitmap is column-major: page BUFP+c is 8-pixel
;         column c; offsets 0-127 are the rows of one frame, 128-255 the
;         rows of the other. So a line steps a row with INY.
;   diff  in the screen areas the ships cover now or covered a frame ago,
;         the new half is compared with the old one (what the VDC shows,
;         or will once the queue before is sent). Changed bytes go to a
;         queue as runs (VDC address, count, bytes); the old half is
;         cleared on the way and becomes the next frame's.
;   send  the queue goes to the VDC: at once, waiting for "ready" (WAIT),
;         or only during the vertical blank, while the next frame is drawn
;         (BLANK, the default; pump is called all through the drawing).
;
; The numbers are integers end to end; ref.py does the same arithmetic and
; tests.py checks the VDC's bitmap against it byte for byte.

        .include "tables.inc"

VDC_A   = $D600
VDC_D   = $D601
MMUCR   = $FF00
KINJ    = $033C             ; keys from the monitor: bit 7 set + key bits (see keys)
HUDR1   = 136               ; the HUD's text rows (pixel rows of the bitmap)
HUDR2   = 152
HUDR3   = 168
HUDR4   = 184
SEPROW  = 130               ; the line under the view
QLIMA   = $7F               ; a queue stops taking runs at this page
QLIMB   = $F3

        .charmap $40, $00   ; text in screen codes: @ A-Z
        .repeat 26, i
        .charmap $41 + i, $01 + i
        .endrepeat

.macro COL3 lo, hi              ; A = (hi:lo) >> 3, for values under 2048
        lda hi
        asl
        asl
        asl
        asl
        asl
        sta tmp
        lda lo
        lsr
        lsr
        lsr
        ora tmp
.endmacro

; ---------------------------------------------------------------------------
        .zeropage
tmp:    .res 1
tmp2:   .res 1
t16:    .res 2
prodl:  .res 1
prodh:  .res 1
ma:     .res 1
mb:     .res 1
vl:     .res 1              ; fin's input
vh:     .res 1
sp1:    .res 2              ; a saved product
sa:     .res 1              ; sines and cosines of the three angles
ca:     .res 1
sb:     .res 1
cb:     .res 1
sc:     .res 1
cc:     .res 1
t1:     .res 1
t2:     .res 1
t3:     .res 1
t4:     .res 1
cv0:    .res 1              ; xform's input (a vertex or a normal) ...
cv1:    .res 1
cv2:    .res 1
r0:     .res 2              ; ... and output (the matrix times it)
r1:     .res 2
r2:     .res 2
psx:    .res 1              ; the position brought within -64..63
psy:    .res 1
psz:    .res 1
dot:    .res 2
cx:     .res 2              ; project's input: camera space, quarter units
cy:     .res 2
cz:     .res 2
zl:     .res 1
zh:     .res 1
axl:    .res 1
axh:    .res 1
ayl:    .res 1
ayh:    .res 1
sft:    .res 1
rr:     .res 1
b1:     .res 1
b2:     .res 1
sx:     .res 2              ; project's output: screen x, y
sy:     .res 2
obj:    .res 1              ; the object being drawn and its model's numbers
vbase:  .res 1
nv:     .res 1
ebase:  .res 1
ne:     .res 1
fbase:  .res 1
nf:     .res 1
sh:     .res 1
kk:     .res 1
tag:    .res 1
cur:    .res 1
px:     .res 2              ; the object's position (world units) ...
py:     .res 2
pz:     .res 2
p4x:    .res 2              ; ... in quarter units
p4y:    .res 2
p4z:    .res 2
bx0:    .res 2              ; its screen box: x min, x max, y min, y max
bx1:    .res 2
by0:    .res 2
by1:    .res 2
pt:     .res 24             ; points of the line code: P1, P2, A, B, M, I
c1:     .res 1
c2:     .res 1
cm:     .res 1
ptr:    .res 2              ; a column of the half being drawn
err:    .res 1
dx:     .res 1
ady:    .res 1
lm:     .res 1
dxh:    .res 1
qp:     .res 2
erow:   .res 1              ; the queue being filled: the row of its last marker
qi:     .res 1              ; ... and the entry in its block
ecol:   .res 1
ecol2:  .res 1
etmp:   .res 1
etmp2:  .res 1
pi:     .res 1              ; the pump: the entry in the block it sends
pnext:  .res 1              ; the column that follows the last byte sent
pbl:    .res 1              ; the VDC address of its row
pbh:    .res 1
pcl:    .res 1              ; the VDC's address now
pch:    .res 1
tmp3:   .res 1
hf0:    .res 1              ; a HUD field: first and last+1 column, pixel row
hf1:    .res 1
hrow:   .res 1
parity: .res 1              ; the half being drawn: 0 or 1
half:   .res 1              ; ... as an offset: 0 or 128
mode:   .res 1              ; 0 WAIT, 1 BLANK
cull:   .res 1              ; hidden lines removed
nships: .res 1
paused: .res 1
pact:   .res 1              ; the pump has a queue to send
qsel:   .res 1              ; the queue being filled: 0 or 1
qover:  .res 1
rs:     .res 2              ; random numbers
pal:    .res 1
phase:  .res 1              ; where the time goes (see setphase)
tlast:  .res 2
keyold: .res 1
lastsec: .res 1
fcount: .res 1
hudon:  .res 1
rcnt:   .res 1
ri:     .res 1
fp:     .res 2
num:    .res 2
qbytes: .res 2
psave:  .res 1
hcol:   .res 1
eidx:   .res 1

P1      = pt
P2      = pt + 4
PA      = pt + 8
PB      = pt + 12
PM      = pt + 16
PI      = pt + 20

; ---------------------------------------------------------------------------
        .bss
SXL:    .res NVERT          ; the screen position of each vertex (global numbers)
SXH:    .res NVERT
SYL:    .res NVERT
SYH:    .res NVERT
VTAG:   .res NVERT          ; = tag: the vertex is needed by an edge to draw
FVIS:   .res NFACE          ; 1: the face looks at the camera
VCODE:  .res NVERT          ; each projected vertex's outcode (left 1, right 2, up 4, down 8)
PHIL:   .res NOBJ           ; each object's orbit phase and three angles, 8.8
PHIH:   .res NOBJ
ANAL:   .res NOBJ
ANAH:   .res NOBJ
ANBL:   .res NOBJ
ANBH:   .res NOBJ
ANCL:   .res NOBJ
ANCH:   .res NOBJ
OBV:    .res NOBJ           ; the box drawn a frame ago: valid, columns, rows
OBC0:   .res NOBJ
OBC1:   .res NOBJ
OBR0:   .res NOBJ
OBR1:   .res NOBJ
NBV:    .res NOBJ           ; the box drawn now
NBC0:   .res NOBJ
NBC1:   .res NOBJ
NBR0:   .res NOBJ
NBR1:   .res NOBJ
STXL:   .res NSTARS         ; the stars: eighths of a pixel from the view's centre
STXH:   .res NSTARS
STYL:   .res NSTARS
STYH:   .res NSTARS
SOV:    .res NSTARS         ; a star's byte a frame ago: valid, column, row
SOC:    .res NSTARS
SOR:    .res NSTARS
SNV:    .res NSTARS         ; and now
SNC:    .res NSTARS
SNR:    .res NSTARS

        .segment "QUEUEA"
QA:     .res $1400

        .segment "HIGH"
QB:     .res $1400          ; $E000-$F3FF
FRAW:   .res $200           ; characters 0-63 from the character ROM
FONTP:  .res $200           ; the same by pixel row: row r of char c at r*64+c
R4L:    .res 256            ; (hi:lo) >> 4: lo's part of the low byte (made by init)
R4H:    .res 256            ; hi's part of the low byte
R4S:    .res 256            ; the high byte
RCC0:   .res 64             ; the diff's rectangles
RCC1:   .res 64
RCR0:   .res 64
RCR1:   .res 64
HTXT:   .res 80             ; a HUD line being written
SUMS:   .res 15             ; 24-bit sums: ticks in draw, diff, send, wait; queue entries
AVG:    .res 10             ; the last second's averages a frame
FPS:    .res 1

; ---------------------------------------------------------------------------
        .segment "LOADADDR"
.ifdef C64
        .word $0801
.else
        .word $1C01
.endif
        .segment "EXEHDR"
        .word @next
        .word 10
.ifdef C64
        .byte $9E, "2061", 0
.else
        .byte $9E, "7181", 0
.endif
@next:  .word 0

; ---------------------------------------------------------------------------
        .code
start:  sei
        cld
        ldx #$FF
        txs
.ifdef C64
        lda #$35                ; RAM everywhere, I/O at $D000
        sta $01
.else
        lda $0A03               ; the KERNAL's PAL flag
        sta pal
        lda #$3E                ; RAM bank 0 everywhere, I/O at $D000
        sta MMUCR
.endif
        lda #$7F                ; no interrupts from the CIAs or the VIC-II
        sta $DC0D
        sta $DD0D
        lda $DC0D
        lda $DD0D
        lda #0
        sta $D01A
        lda #$FF
        sta $D019
        lda #<nmi
        sta $FFFA
        sta $FFFE
        lda #>nmi
        sta $FFFB
        sta $FFFF
.ifdef C64
        jsr palcheck
.endif
        lda $D011               ; 40-column screen off, CPU at 2 MHz
        and #$EF
        sta $D011
        lda #1
        sta $D030
.ifdef C64
        jsr vdcsetup            ; all the registers, as the C128 KERNAL sets them
        lda #$33                ; the character ROM at $D000
        sta $01
.else
        lda #$0F                ; the character ROM at $D000
        sta MMUCR
.endif
        ldx #0
@font:  lda $D000,x
        sta FRAW,x
        lda $D100,x
        sta FRAW+$100,x
        inx
        bne @font
.ifdef C64
        lda #$35
        sta $01
.else
        lda #$3E
        sta MMUCR
.endif
        jsr init
mainloop:
        jsr keys
        lda paused
        bne :+
        jsr advance
:       lda #0
        sta obj
@obj:   ldx obj
        cpx nships
        bcs @none
        jsr drawobj
        jsr pump
        jmp @next
@none:  lda #0
        sta NBV,x
@next:  inc obj
        lda obj
        cmp #NOBJ
        bne @obj
        jsr stars
        jsr rects
        lda #1
        jsr setphase
        jsr diff
        lda #0
        jsr setphase
        jsr clock
        jsr endq
        jsr handover
        lda parity
        eor #1
        sta parity
        lsr
        ror
        sta half
        lda mode
        bne :+
        jsr flush
:       jmp mainloop

nmi:    rti

; ---------------------------------------------------------------------------
; Set-up
.ifdef C64
palcheck:                       ; pal = 1 when the raster goes past line 287
@w1:    bit $D011
        bpl @w1
        lda #0
        sta tmp
@w2:    lda $D012
        cmp tmp
        bcc @lo
        sta tmp
@lo:    bit $D011
        bmi @w2
        lda tmp
        cmp #$20
        lda #0
        rol
        sta pal
        rts

vdcsetup:
        ldy #0
@r:     ldx VDCINIT,y
        bmi @tab
        lda VDCINIT+1,y
        jsr vdcw
        iny
        iny
        bne @r
@tab:   lda VDC_A               ; the chip's version: 0 has its own scroll
        and #7
        beq :+
        ldx #25
        lda #$47
        jsr vdcw
:       lda pal
        beq :+
        ldx #4
        lda #$26
        jsr vdcw
        ldx #7
        lda #$20
        jsr vdcw
:       rts

; the C128 KERNAL's table ($E2F8 in ROM 318020-05): register, value
VDCINIT:
        .byte 0,$7E, 1,$50, 2,$66, 3,$49, 4,$20, 5,$00, 6,$19, 7,$1D
        .byte 8,$00, 9,$07, 10,$20, 11,$07, 12,$00, 13,$00, 14,$00, 15,$00
        .byte 20,$08, 21,$00, 23,$08, 24,$20, 25,$40, 26,$F0, 27,$00, 28,$20
        .byte 29,$07, 34,$7D, 35,$64, 36,$05, 22,$78, $FF
.endif

init:   lda #0                  ; no keys from the monitor yet
        sta KINJ
        lda #$FF                ; keyboard: CIA 1 port A out, port B in
        sta $DC02
        lda #0
        sta $DC03
        lda #$FF
        sta $DC00
        sta $D02F               ; the C128's extra key lines: none
        lda $DC0E               ; time of day at 50 Hz (PAL) or 60, started
        and #$7F
        ldx pal
        beq :+
        ora #$80
:       sta $DC0E
        lda $DC0F
        and #$7F
        sta $DC0F
        lda #0
        sta $DC0B
        sta $DC0A
        sta $DC09
        sta $DC08
        lda #$FF                ; CIA 2 timer A: free-running, a tick a microsecond
        sta $DD04
        sta $DD05
        lda #$11
        sta $DD0E
        ; the font by pixel rows
        ldx #0
@fr:    txa
        and #7
        sta tmp                 ; row
        txa
        lsr
        lsr
        lsr
        sta tmp2                ; character
        lda tmp
        asl
        asl
        asl
        asl
        asl
        asl                     ; row * 64 (rows 0-3)
        ora tmp2
        tay
        lda tmp
        and #4
        bne @hi
        lda FRAW,x
        sta FONTP,y
        jmp @fn
@hi:    lda FRAW,x
        sta FONTP+$100,y
@fn:    inx
        bne @fr
@fr2:   txa                     ; characters 32-63
        and #7
        sta tmp
        txa
        lsr
        lsr
        lsr
        ora #32
        sta tmp2
        lda tmp
        asl
        asl
        asl
        asl
        asl
        asl
        ora tmp2
        tay
        lda tmp
        and #4
        bne @hi2
        lda FRAW+$100,x
        sta FONTP,y
        jmp @fn2
@hi2:   lda FRAW+$100,x
        sta FONTP+$100,y
@fn2:   inx
        bne @fr2
        ldx #0                  ; the tables for >> 4
@r4:    txa
        lsr
        lsr
        lsr
        lsr
        sta R4L,x
        txa
        asl
        asl
        asl
        asl
        sta R4H,x
        txa
        cmp #$80
        ror
        cmp #$80
        ror
        cmp #$80
        ror
        cmp #$80
        ror
        sta R4S,x
        inx
        bne @r4
        ; both halves of the RAM bitmap clear
        lda #0
        sta ptr
        lda #BUFP
        sta ptr+1
        ldx #80
        lda #0
        ldy #0
@clr:   sta (ptr),y
        iny
        bne @clr
        inc ptr+1
        dex
        bne @clr
        jsr vdcinit
        ; the scene
        ldx #NOBJ-1
@obj:   lda #0
        sta PHIL,x
        sta PHIH,x
        sta ANAL,x
        sta ANBL,x
        sta ANCL,x
        sta OBV,x
        sta NBV,x
        lda OA0,x
        sta ANAH,x
        lda OB0,x
        sta ANBH,x
        lda OC0,x
        sta ANCH,x
        dex
        bpl @obj
        lda #$E1
        sta rs
        lda #$AC
        sta rs+1
        ldx #0
@st:    jsr newstar
        lda #0
        sta SOV,x
        sta SNV,x
        inx
        cpx #NSTARS
        bne @st
        lda #0
        sta parity
        sta half
        sta paused
        sta pact
        sta qsel
        sta qover
        sta keyold
        sta fcount
        sta phase
        sta tag
        lda #1
        sta mode
        sta cull
        lda #3                  ; ships at the start (keys 1-5)
        sta nships
        ldx #14
        lda #0
@sm:    sta SUMS,x
        dex
        bpl @sm
        ldx #9
@av:    sta AVG,x
        dex
        bpl @av
        sta FPS
        lda $DC09
        sta lastsec
        jsr gettime
        lda t16
        sta tlast
        lda t16+1
        sta tlast+1
        lda #1
        sta hudon
        ; the HUD's fixed lines, sent at once
        jsr qinit
        lda #<TXT1
        ldx #>TXT1
        ldy #HUDR1
        jsr hudtext
        lda #<TXT2
        ldx #>TXT2
        ldy #HUDR2
        jsr hudtext
        lda #<TXT3
        ldx #>TXT3
        ldy #HUDR3
        jsr hudtext
        lda #<TXT4
        ldx #>TXT4
        ldy #HUDR4
        jsr hudtext
        jsr endq                ; out before the fields: the lines overflow
        jsr handover            ; the queue, and the part written directly
        jsr flush               ; must not be followed by the queued part's
        jsr qinit               ; blanks where the fields go
        jsr hud2
        jsr hud3
        jsr endq
        jsr handover
        jsr flush
        rts

vdcinit:
        ldx #25                 ; bitmap, no attributes (keep the scroll)
        jsr vdcr
        and #$0F
        ora #$80
        jsr vdcw
        ldx #26                 ; white on black
        lda #$F0
        jsr vdcw
        ldx #10                 ; no cursor
        lda #$20
        jsr vdcw
        ldx #12
        lda #0
        jsr vdcw
        ldx #13
        jsr vdcw
        ldx #27
        jsr vdcw
        ldx #24                 ; block writes fill
        jsr vdcr
        and #$7F
        jsr vdcw
        ldx #18                 ; clear the whole 16 KB
        lda #0
        jsr vdcw
        ldx #19
        jsr vdcw
        ldy #64
@f:     ldx #31
        lda #0
        jsr vdcw
        ldx #30
        lda #255
        jsr vdcw
        dey
        bne @f
        ldx #18                 ; the line under the view
        lda #>(SEPROW*80)
        jsr vdcw
        ldx #19
        lda #<(SEPROW*80)
        jsr vdcw
        ldx #31
        lda #$FF
        jsr vdcw
        ldx #30
        lda #79
        jsr vdcw
        rts

; ---------------------------------------------------------------------------
; VDC access
vdcw:   stx VDC_A               ; register X = A
:       bit VDC_A
        bpl :-
        sta VDC_D
        rts

vdcr:   stx VDC_A               ; A = register X
:       bit VDC_A
        bpl :-
        lda VDC_D
        rts

; ---------------------------------------------------------------------------
; Multiplication
umul:   sta um1+1               ; prod = A * Y, unsigned (quarter squares)
        sta um3+1
        eor #$FF
        sta um2+1
        sta um4+1
        sec
um1:    lda SQ1L,y
um2:    sbc SQ2L,y
        sta prodl
um3:    lda SQ1H,y
um4:    sbc SQ2H,y
        sta prodh
        rts

smul:   sta ma                  ; prod = A * Y, signed
        sty mb
        lda ma
        bpl :+
        eor #$FF
        clc
        adc #1
:       sta tmp
        lda mb
        bpl :+
        eor #$FF
        clc
        adc #1
:       tay
        lda tmp
        jsr umul
        lda ma
        eor mb
        bpl :+
        sec
        lda #0
        sbc prodl
        sta prodl
        lda #0
        sbc prodh
        sta prodh
:       rts

sh7:    lda prodl               ; A = prod >> 7 (it fits)
        asl
        lda prodh
        rol
        rts

; A = clamp(v >> 7, -127, 127) >> 1: a matrix entry, -64..63
fin:    lda vl
        asl
        lda vh
        rol
        bcs @neg
        bpl @ok
        lda #$7F
        bne @ok
@neg:   cmp #$81
        bcs @ok
        lda #$81
@ok:    cmp #$80
        ror
        rts

; The matrix times a vector, the products from quarter squares of the
; signed sum and difference: m*v = T(m+v) - T(v-m), with T indexed by the
; byte, so m and v must stay in -64..63. Each product's four table reads
; have m (or -m) patched into their addresses' low bytes.
.macro TP i, j, first
.ident(.sprintf("tpl%d%d", i, j)):
        lda TQL,y
        sec
.ident(.sprintf("tql%d%d", i, j)):
        sbc TQL,y
  .if first
        sta .ident(.sprintf("r%d", i))
  .else
        tax
  .endif
.ident(.sprintf("tph%d%d", i, j)):
        lda TQH,y
.ident(.sprintf("tqh%d%d", i, j)):
        sbc TQH,y
  .if first
        sta .ident(.sprintf("r%d", i))+1
  .else
        sta tmp
        txa
        clc
        adc .ident(.sprintf("r%d", i))
        sta .ident(.sprintf("r%d", i))
        lda tmp
        adc .ident(.sprintf("r%d", i))+1
        sta .ident(.sprintf("r%d", i))+1
  .endif
.endmacro

.macro SETM i, j                ; matrix entry (i, j) = A
        sta .ident(.sprintf("tpl%d%d", i, j))+1
        sta .ident(.sprintf("tph%d%d", i, j))+1
        eor #$FF
        clc
        adc #1
        sta .ident(.sprintf("tql%d%d", i, j))+1
        sta .ident(.sprintf("tqh%d%d", i, j))+1
.endmacro

xform:  ldy cv0
        TP 0, 0, 1
        TP 1, 0, 1
        TP 2, 0, 1
        ldy cv1
        TP 0, 1, 0
        TP 1, 1, 0
        TP 2, 1, 0
        ldy cv2
        TP 0, 2, 0
        TP 1, 2, 0
        TP 2, 2, 0
        rts

; dot = pm . (NX, NY, NZ) of face X, pm patched in the same way (X kept)
.macro DP j, first, src
        ldy src,x
.ident(.sprintf("dpl%d", j)):
        lda TQL,y
        sec
.ident(.sprintf("dql%d", j)):
        sbc TQL,y
  .if first
        sta dot
  .else
        sta tmp3
  .endif
.ident(.sprintf("dph%d", j)):
        lda TQH,y
.ident(.sprintf("dqh%d", j)):
        sbc TQH,y
  .if first
        sta dot+1
  .else
        sta tmp
        clc
        lda tmp3
        adc dot
        sta dot
        lda tmp
        adc dot+1
        sta dot+1
  .endif
.endmacro

.macro SETD j
        sta .ident(.sprintf("dpl%d", j))+1
        sta .ident(.sprintf("dph%d", j))+1
        eor #$FF
        clc
        adc #1
        sta .ident(.sprintf("dql%d", j))+1
        sta .ident(.sprintf("dqh%d", j))+1
.endmacro

dotf:   DP 0, 1, NX
        DP 1, 0, NY
        DP 2, 0, NZ
        rts

; ---------------------------------------------------------------------------
; The scene
advance:
        ldx #NOBJ-1
@o:     clc
        lda PHIL,x
        adc ODPHIL,x
        sta PHIL,x
        lda PHIH,x
        adc ODPHIH,x
        sta PHIH,x
        clc
        lda ANAL,x
        adc ODAL,x
        sta ANAL,x
        lda ANAH,x
        adc ODAH,x
        sta ANAH,x
        clc
        lda ANBL,x
        adc ODBL,x
        sta ANBL,x
        lda ANBH,x
        adc ODBH,x
        sta ANBH,x
        clc
        lda ANCL,x
        adc ODCL,x
        sta ANCL,x
        lda ANCH,x
        adc ODCH,x
        sta ANCH,x
        dex
        bpl @o
        rts

.macro ASR5                     ; prod >>= 5, arithmetic
        .repeat 5
        lda prodh
        cmp #$80
        ror prodh
        ror prodl
        .endrepeat
.endmacro

; the object X's position: x0 + (ax*sin(p) >> 5), y0 + (ay*sin(2p) >> 5),
; z0 + (az*cos(p) >> 5)
position:
        lda PHIH,x
        tay
        lda SIN,y
        tay
        lda OAX,x
        jsr smul
        ASR5
        clc
        lda OX0L,x
        adc prodl
        sta px
        lda OX0H,x
        adc prodh
        sta px+1
        lda PHIH,x
        asl
        tay
        lda SIN,y
        tay
        lda OAY,x
        jsr smul
        ASR5
        clc
        lda OY0L,x
        adc prodl
        sta py
        lda OY0H,x
        adc prodh
        sta py+1
        lda PHIH,x
        tay
        lda SIN+64,y
        tay
        lda OAZ,x
        jsr smul
        ASR5
        clc
        lda OZ0L,x
        adc prodl
        sta pz
        lda OZ0H,x
        adc prodh
        sta pz+1
        .repeat 3, i            ; quarter units
        lda px+2*i
        asl
        sta p4x+2*i
        lda px+2*i+1
        rol
        sta p4x+2*i+1
        asl p4x+2*i
        rol p4x+2*i+1
        .endrepeat
        rts

; Rz(c) Rx(b) Ry(a) for the object X, into xform's table reads
.macro PROD a1, b1, dest        ; dest = a1 * b1 (zero page bytes)
        lda a1
        ldy b1
        jsr smul
  .ifnblank dest
        lda prodl
        sta dest
        lda prodh
        sta dest+1
  .endif
.endmacro

.macro VSUB                     ; v = sp1 - prod
        sec
        lda sp1
        sbc prodl
        sta vl
        lda sp1+1
        sbc prodh
        sta vh
.endmacro

.macro VADD                     ; v = sp1 + prod
        clc
        lda sp1
        adc prodl
        sta vl
        lda sp1+1
        adc prodh
        sta vh
.endmacro

matrix: lda ANAH,x
        tay
        lda SIN,y
        sta sa
        lda SIN+64,y
        sta ca
        lda ANBH,x
        tay
        lda SIN,y
        sta sb
        lda SIN+64,y
        sta cb
        lda ANCH,x
        tay
        lda SIN,y
        sta sc
        lda SIN+64,y
        sta cc
        PROD sb, sa
        jsr sh7
        sta t1
        PROD sb, ca
        jsr sh7
        sta t2
        PROD cb, sa
        jsr sh7
        sta t3
        PROD cb, ca
        jsr sh7
        sta t4
        ; m00 = (cc*ca - sc*t1) >> 7
        PROD cc, ca, sp1
        PROD sc, t1
        VSUB
        jsr fin
        SETM 0, 0
        ; m01 = (-(sc*cb)) >> 7
        PROD sc, cb
        lda #0
        sta sp1
        sta sp1+1
        VSUB
        jsr fin
        SETM 0, 1
        ; m02 = (cc*sa + sc*t2) >> 7
        PROD cc, sa, sp1
        PROD sc, t2
        VADD
        jsr fin
        SETM 0, 2
        ; m10 = (sc*ca + cc*t1) >> 7
        PROD sc, ca, sp1
        PROD cc, t1
        VADD
        jsr fin
        SETM 1, 0
        ; m11 = (cc*cb) >> 7
        PROD cc, cb
        lda prodl
        sta vl
        lda prodh
        sta vh
        jsr fin
        SETM 1, 1
        ; m12 = (sc*sa - cc*t2) >> 7
        PROD sc, sa, sp1
        PROD cc, t2
        VSUB
        jsr fin
        SETM 1, 2
        ; m20 = -t3, m21 = sb, m22 = t4 (each >> 1)
        lda #0
        sec
        sbc t3
        cmp #$80
        ror
        SETM 2, 0
        lda sb
        cmp #$80
        ror
        SETM 2, 1
        lda t4
        cmp #$80
        ror
        SETM 2, 2
        rts

; ---------------------------------------------------------------------------
; An object: X = its slot
drawobj:
        stx obj
        lda OMOD,x
        tay
        lda MVB,y
        sta vbase
        lda MNV,y
        sta nv
        lda MEB,y
        sta ebase
        lda MNE,y
        sta ne
        lda MFB,y
        sta fbase
        lda MNF,y
        sta nf
        lda MSH,y
        sta sh
        jsr position
        ldx obj
        jsr matrix
        jsr cullset
        jsr faces
        jsr marks
        jsr verts
        bcs @rej
        jsr box
        bcs @rej
        jsr edges
        rts
@rej:   ldx obj
        lda #0
        sta NBV,x
        rts

.macro ABS16 src, dst           ; dst = |src| (16-bit)
        lda src+1
        bpl :+
        sec
        lda #0
        sbc src
        sta dst
        lda #0
        sbc src+1
        sta dst+1
        jmp :++
:       lda src
        sta dst
        lda src+1
        sta dst+1
:
.endmacro

; The camera seen from the model: k brings the position within -64..63
; (ps = p >> k), then pm = M^T ps >> 7. A face looks at the camera when
; pm . n + (d >> (k+1)) < 0: three products a face, not twelve.
cullset:
        ABS16 px, t16
        lda t16
        sta sp1
        lda t16+1
        sta sp1+1
        ABS16 py, t16
        lda t16
        ora sp1
        sta sp1
        lda t16+1
        ora sp1+1
        sta sp1+1
        ABS16 pz, t16
        lda t16
        ora sp1
        sta sp1
        lda t16+1
        ora sp1+1
        sta sp1+1
        ldx #0
@k:     lda sp1+1
        bne @more
        lda sp1
        cmp #64
        bcc @kd
@more:  lsr sp1+1
        ror sp1
        inx
        bne @k
@kd:    stx kk
        .repeat 3, i
        lda px+2*i
        sta t16
        lda px+2*i+1
        sta t16+1
        ldx kk
        beq :++
:       lda t16+1
        cmp #$80
        ror t16+1
        ror t16
        dex
        bne :-
:       lda t16
        sta psx+i
        .endrepeat
        .repeat 3, j
        lda .ident(.sprintf("tpl0%d", j))+1     ; m(0,j), the matrix as patched
        ldy psx
        jsr smul
        lda prodl
        sta sp1
        lda prodh
        sta sp1+1
        lda .ident(.sprintf("tpl1%d", j))+1
        ldy psy
        jsr smul
        clc
        lda prodl
        adc sp1
        sta sp1
        lda prodh
        adc sp1+1
        sta sp1+1
        lda .ident(.sprintf("tpl2%d", j))+1
        ldy psz
        jsr smul
        clc
        lda prodl
        adc sp1
        sta sp1
        lda prodh
        adc sp1+1
        sta sp1+1
        lda sp1                 ; >> 7
        asl
        lda sp1+1
        rol
        SETD j
        .endrepeat
        rts

faces:  ldx fbase
        lda nf
        sta cur
@f:     jsr dotf
        lda FDL,x
        sta t16
        lda FDH,x
        sta t16+1
        ldy kk
        iny
:       lda t16+1
        cmp #$80
        ror t16+1
        ror t16
        dey
        bne :-
        clc                     ; the sign is all that counts
        lda dot
        adc t16
        lda dot+1
        adc t16+1
        bvc :+
        eor #$80
:       bmi @vis
        lda cull
        beq @vis
        lda #0
        beq @set
@vis:   lda #1
@set:   sta FVIS,x
        inx
        dec cur
        bne @f
        rts

; VTAG = tag for the vertices of the edges to draw
marks:  inc tag
        bne :++
        ldx #NVERT-1            ; the tag came round: forget the old ones
        lda #0
:       sta VTAG,x
        dex
        bpl :-
        inc tag
:       ldx ebase
        lda ne
        sta cur
@e:     ldy EF1,x
        lda FVIS,y
        ldy EF2,x
        ora FVIS,y
        beq @n
        lda tag
        ldy E1,x
        sta VTAG,y
        ldy E2,x
        sta VTAG,y
@n:     inx
        dec cur
        bne @e
        rts

; (r << sh) >> 4 for the r in t16
scale:  ldx sh
        beq @s
@l:     asl t16
        rol t16+1
        dex
        bne @l
@s:     ldx t16
        lda R4L,x
        ldx t16+1
        ora R4H,x
        sta t16
        lda R4S,x
        sta t16+1
        rts

.macro BMIN src, dst            ; dst = min(dst, src), signed 16-bit
        lda src
        cmp dst
        lda src+1
        sbc dst+1
        bvc :+
        eor #$80
:       bpl :+
        lda src
        sta dst
        lda src+1
        sta dst+1
:
.endmacro

.macro BMAX src, dst
        lda dst
        cmp src
        lda dst+1
        sbc src+1
        bvc :+
        eor #$80
:       bpl :+
        lda src
        sta dst
        lda src+1
        sta dst+1
:
.endmacro

; the needed vertices turned, placed and projected; carry set: one is not
; on the screen's side of things (too near, too far to the side)
verts:  lda #$FF
        sta bx0
        sta by0
        lda #$7F
        sta bx0+1
        sta by0+1
        lda #0
        sta bx1
        sta by1
        lda #$80
        sta bx1+1
        sta by1+1
        ldx vbase
        lda nv
        sta cur
@v:     lda VTAG,x
        cmp tag
        beq :+
        jmp @n
:       stx tmp2
        lda VX,x
        sta cv0
        lda VY,x
        sta cv1
        lda VZ,x
        sta cv2
        jsr xform
        .repeat 3, i
        lda .ident(.sprintf("r%d", i))
        sta t16
        lda .ident(.sprintf("r%d", i))+1
        sta t16+1
        jsr scale
        clc
        lda t16
        adc p4x+2*i
        sta cx+2*i
        lda t16+1
        adc p4x+2*i+1
        sta cx+2*i+1
        .endrepeat
        jsr project
        bcc :+
        rts
:       ldx tmp2
        lda sx
        sta SXL,x
        lda sx+1
        sta SXH,x
        lda sy
        sta SYL,x
        lda sy+1
        sta SYH,x
        BMIN sx, bx0
        BMAX sx, bx1
        BMIN sy, by0
        BMAX sy, by1
        jsr scode
        ldx tmp2
        sta VCODE,x
@n:     inx
        dec cur
        beq :+
        jmp @v
:       clc
        rts

; the box in bytes and rows, clipped to the view: NB*; carry set if empty
box:    ldx obj
        lda bx1+1               ; x max < 0, x min > 639, y max < 0, y min > 127
        bmi @e
        lda bx0+1
        bmi :+
        cmp #2
        bcc :+
        bne @e
        lda bx0
        bmi @e
:       lda by1+1
        bmi @e
        lda by0+1
        bmi :+
        bne @e
        lda by0
        bmi @e
:       lda bx0+1               ; column min
        bpl :+
        lda #0
        beq @c0
:       COL3 bx0, bx0+1
@c0:    sta NBC0,x
        lda bx1+1               ; column max
        cmp #2
        bcc :+
        bne @c79
        lda bx1
        bpl :+
@c79:   lda #79
        bne @c1
:       COL3 bx1, bx1+1
@c1:    sta NBC1,x
        lda by0+1               ; row min
        bpl :+
        lda #0
        beq @r0
:       lda by0
@r0:    sta NBR0,x
        lda by1+1               ; row max
        bne @r127
        lda by1
        bpl @r1
@r127:  lda #127
@r1:    sta NBR1,x
        lda #1
        sta NBV,x
        clc
        rts
@e:     sec
        rts

edges:  ldx ebase
        lda ne
        sta cur
@e:     ldy EF1,x
        lda FVIS,y
        ldy EF2,x
        ora FVIS,y
        beq @n
        stx eidx
        ldy E1,x
        lda VCODE,y
        sta c1
        lda SXL,y
        sta P1
        lda SXH,y
        sta P1+1
        lda SYL,y
        sta P1+2
        lda SYH,y
        sta P1+3
        ldy E2,x
        lda VCODE,y
        sta c2
        lda SXL,y
        sta P2
        lda SXH,y
        sta P2+1
        lda SYL,y
        sta P2+2
        lda SYH,y
        sta P2+3
        lda c1
        and c2
        bne @p                  ; both beyond the same side
        lda c1
        ora c2
        bne :+
        jsr raster
        jmp @p
:       jsr clipline
@p:     jsr pump
        ldx eidx
@n:     inx
        dec cur
        bne @e
        rts

; outcode of (sx, sy): left 1, right 2, above 4, below 8
scode:  lda #0
        ldx sx+1
        bmi @l
        cpx #2
        bcc @x
        bne @r
        ldx sx
        bpl @x
@r:     lda #2
        bne @x
@l:     lda #1
@x:     ldx sy+1
        bmi @t
        bne @b
        ldx sy
        bpl @d
@b:     ora #8
        rts
@t:     ora #4
@d:     rts

; ---------------------------------------------------------------------------
; Projection: (cx, cy, cz) in quarter units -> (sx, sy); carry set when the
; point is nearer than ZNEAR or more than 4 times as far to a side as ahead.
project:
        lda cz+1
        bmi @rej
        bne @ok
        lda cz
        cmp #ZNEAR
        bcs @ok
@rej:   sec
        rts
@ok:    ldx cz+1
        lda NSH,x
        sta sft
        lda cz
        sta zl
        lda cz+1
        sta zh
        ABS16 cx, axl
        ABS16 cy, ayl
        ldx sft
        beq @ns
@sh:    lsr zh
        ror zl
        lsr axh
        ror axl
        lsr ayh
        ror ayl
        dex
        bne @sh
@ns:    lda axh
        cmp #4
        bcs @rej
        lda ayh
        cmp #4
        bcs @rej
        ldx zl
        lda RZ-128,x
        sta rr
        lda axl
        ldy axh
        jsr offset
        lda cx+1
        bmi :+
        clc
        lda #<CX
        adc b1
        sta sx
        lda #>CX
        adc b2
        sta sx+1
        jmp @y
:       sec
        lda #<CX
        sbc b1
        sta sx
        lda #>CX
        sbc b2
        sta sx+1
@y:     ldx zl
        lda RY-128,x
        sta rr
        lda ayl
        ldy ayh
        jsr offset
        lda cy+1
        bmi :+
        sec
        lda #<CY
        sbc b1
        sta sy
        lda #>CY
        sbc b2
        sta sy+1
        clc
        rts
:       clc
        lda #<CY
        adc b1
        sta sy
        lda #>CY
        adc b2
        sta sy+1
        clc
        rts

; (b2:b1) = ((Y*256 + A) * rr) >> 7, Y = 0..3
offset: sty tmp
        ldy rr
        jsr umul
        lda prodh
        sta b1
        lda #0
        sta b2
        lsr tmp
        bcc :+
        lda b1
        clc
        adc rr
        sta b1
        bcc :+
        inc b2
:       lsr tmp
        bcc :+
        lda rr
        asl
        sta t16
        lda #0
        rol
        sta t16+1
        clc
        lda b1
        adc t16
        sta b1
        lda b2
        adc t16+1
        sta b2
:       asl prodl
        rol b1
        rol b2
        rts

; ---------------------------------------------------------------------------
; Lines. The points are 4 bytes in pt (x, y, 16-bit signed), X = offset.
pcode:  lda #0                  ; A = outcode of the point at pt+X
        sta tmp
        lda pt+1,x
        bmi @l
        cmp #2
        bcc @xok
        bne @r
        lda pt,x
        bpl @xok
@r:     lda #2
        sta tmp
        bne @xok
@l:     lda #1
        sta tmp
@xok:   lda pt+3,x
        bmi @t
        bne @b
        lda pt+2,x
        bpl @yok
@b:     lda #8
        ora tmp
        rts
@t:     lda #4
        ora tmp
        rts
@yok:   lda tmp
        rts

; pt+Y = pt+X
pcopy:  lda pt,x
        sta pt,y
        lda pt+1,x
        sta pt+1,y
        lda pt+2,x
        sta pt+2,y
        lda pt+3,x
        sta pt+3,y
        rts

; M = the midpoint of pt+X and pt+Y
pmid:   clc
        lda pt,x
        adc pt,y
        sta PM
        lda pt+1,x
        adc pt+1,y
        cmp #$80
        ror
        sta PM+1
        ror PM
        clc
        lda pt+2,x
        adc pt+2,y
        sta PM+2
        lda pt+3,x
        adc pt+3,y
        cmp #$80
        ror
        sta PM+3
        ror PM+2
        rts

; Z set if M = pt+X
peq:    lda PM
        cmp pt,x
        bne :+
        lda PM+1
        cmp pt+1,x
        bne :+
        lda PM+2
        cmp pt+2,x
        bne :+
        lda PM+3
        cmp pt+3,x
:       rts

; P1 to P2 with outcodes c1, c2, at least one of them outside
clipline:
        lda c1                  ; a point inside: an end, or one between
        bne :+
        ldx #0
        ldy #20
        jsr pcopy
        jmp @ends
:       lda c2
        bne :+
        ldx #4
        ldy #20
        jsr pcopy
        jmp @ends
:       ldx #0
        ldy #8
        jsr pcopy
        ldx #4
        ldy #12
        jsr pcopy
@find:  ldx #8
        ldy #12
        jsr pmid
        ldx #16
        jsr pcode
        sta cm
        beq @found
        ldx #8
        jsr peq
        beq @none
        ldx #12
        jsr peq
        beq @none
        ldx #8
        jsr pcode
        and cm
        beq :+
        ldx #16                 ; A..M is outside: A = M
        ldy #8
        jsr pcopy
        jmp @find
:       ldx #16                 ; else B = M
        ldy #12
        jsr pcopy
        jmp @find
@none:  rts
@found: ldx #16
        ldy #20
        jsr pcopy
@ends:  lda c1
        beq :+
        lda #0
        jsr search
:       lda c2
        beq :+
        lda #4
        jsr search
:       jmp raster

; From I (inside) towards the point at pt+A (outside): the last point
; inside goes to pt+A.
search: sta tmp2
        ldx #20                 ; L = I (in A's slot), H = the point (in B's)
        ldy #8
        jsr pcopy
        ldx tmp2
        ldy #12
        jsr pcopy
@l:     ldx #8
        ldy #12
        jsr pmid
        ldx #8
        jsr peq
        beq @done
        ldx #12
        jsr peq
        beq @done
        ldx #16
        jsr pcode
        bne :+
        ldx #16
        ldy #8
        jsr pcopy
        jmp @l
:       ldx #16
        ldy #12
        jsr pcopy
        jmp @l
@done:  ldx #8
        ldy tmp2
        jmp pcopy

; P1 to P2, both on the screen. Bresenham, as ref.py's line().
raster: lda P2                  ; from left to right
        cmp P1
        lda P2+1
        sbc P1+1
        bcs :+
        ldx #0
        ldy #12
        jsr pcopy
        ldx #4
        ldy #0
        jsr pcopy
        ldx #12
        ldy #4
        jsr pcopy
:       sec
        lda P2
        sbc P1
        sta dx
        lda P2+1
        sbc P1+1
        beq @short
        ldx #0                  ; longer than 255: in two halves
        ldy #4
        jsr pmid
        lda P2+3
        pha
        lda P2+2
        pha
        lda P2+1
        pha
        lda P2
        pha
        ldx #16
        ldy #4
        jsr pcopy
        jsr raster
        ldx #4                  ; P2 is the midpoint still: P1 = it
        ldy #0
        jsr pcopy
        pla
        sta P2
        pla
        sta P2+1
        pla
        sta P2+2
        pla
        sta P2+3
        jmp raster
@short: COL3 P1, P1+1            ; the column's page
        clc
        adc #BUFP
        sta ptr+1
        lda half
        sta ptr
        lda P1
        and #7
        tax
        sec
        lda P2+2
        sbc P1+2
        bcs @down
        eor #$FF
        adc #1
        sta ady
        cmp dx
        beq :+
        bcs @yup
:       jmp @xup
@down:  sta ady
        cmp dx
        beq :+
        bcs @ydown
:       jsr steep               ; x-major, rows down
        bcs @sdn
        lda XDL,x
        sta lvjmp+1
        lda XDH,x
        sta lvjmp+2
        jmp @xm
@sdn:   lda SDL,x
        sta lvjmp+1
        lda SDH,x
        sta lvjmp+2
        jmp @xs
@xup:   jsr steep
        bcs @sup
        lda XUL,x
        sta lvjmp+1
        lda XUH,x
        sta lvjmp+2
        jmp @xm
@sup:   lda SUL,x
        sta lvjmp+1
        lda SUH,x
        sta lvjmp+2
@xs:    lda dx                  ; a pixel at a time, as y-major does
        lsr
        sta err
        ldx dx
        inx
        ldy P1+2
        sec
        jmp lvjmp
@xm:    lda LMT,x
        sta lm
        ldx dx
        inx                     ; dx + 1 pixels (0 = 256)
        lda dx
        lsr
        ldy P1+2
        sec
        jmp lvjmp
@ydown: lda YDL,x
        sta lvjmp+1
        lda YDH,x
        sta lvjmp+2
        jmp @ym
@yup:   lda YUL,x
        sta lvjmp+1
        lda YUH,x
        sta lvjmp+2
@ym:    lda ady
        lsr
        sta err
        ldx ady
        inx
        ldy P1+2
        sec
lvjmp:  jmp $FFFF               ; (patched: the loop for the octant and the first bit)

steep:  lda ady                 ; carry set when 2 ady > dx: a row step every other
        asl                     ; pixel or more, where runs no longer pay
        bcs :+
        cmp dx
        beq @no
        rts
@no:    clc
:       rts

; x-major: A = err, X = pixels left, Y = row, carry set; the pixels of the
; current byte since the last flush are implicit: lm & RM[k] at a flush.
.macro XMAJ dir, name
  .repeat 8, k
.ident(.sprintf("%s%d", name, k)):
        sbc ady
        bcs :+
        jmp .ident(.sprintf("%sy%d", name, k))
:       dex
        bne :+
        jmp .ident(.sprintf("%se%d", name, k))
:
  .endrepeat
        sta err                 ; the byte is done: flush it, next column
        lda lm
        ora (ptr),y
        sta (ptr),y
        inc ptr+1
        lda #$FF
        sta lm
        lda err
        jmp .ident(.sprintf("%s%d", name, 0))
  .repeat 8, k
.ident(.sprintf("%sy%d", name, k)):     ; a row step after pixel k
        adc dx
        sta err
        lda lm
        and #($FF << (7 - k)) & $FF
        ora (ptr),y
        sta (ptr),y
        dir
    .if k = 7
        inc ptr+1
        lda #$FF
    .else
        lda #$FF >> (k + 1)
    .endif
        sta lm
        lda err
        sec
        dex
        beq :+
        jmp .ident(.sprintf("%s%d", name, (k + 1) & 7))
:       rts
.ident(.sprintf("%se%d", name, k)):     ; the last pixel is pixel k
        lda lm
        and #($FF << (7 - k)) & $FF
        ora (ptr),y
        sta (ptr),y
        rts
  .endrepeat
.endmacro

; x-major, steep: a pixel at a time; X = pixels left, Y = row, carry set
.macro XSTP dir, name
  .repeat 8, k
.ident(.sprintf("%s%d", name, k)):
        lda (ptr),y
        ora #$80 >> k
        sta (ptr),y
        lda err
        sbc ady
        bcs :+
        adc dx
        dir
        sec
:       sta err
        dex
    .if k = 7
        beq :+
        inc ptr+1
        jmp .ident(.sprintf("%s%d", name, 0))
:       rts
    .else
        bne .ident(.sprintf("%s%d", name, k + 1))
        rts
    .endif
  .endrepeat
.endmacro

; y-major: a pixel a row; X = pixels left, Y = row, carry set
.macro YMAJ dir, name
  .repeat 8, k
.ident(.sprintf("%s%d", name, k)):
        lda (ptr),y
        ora #$80 >> k
        sta (ptr),y
        dir
        lda err
        sbc dx
        bcc :+
        sta err
        dex
        bne .ident(.sprintf("%s%d", name, k))
        rts
:       adc ady
        sta err
        sec
        dex
    .if k = 7
        beq :+
        inc ptr+1
        jmp .ident(.sprintf("%s%d", name, 0))
:       rts
    .else
        bne .ident(.sprintf("%s%d", name, k + 1))
        rts
    .endif
  .endrepeat
.endmacro

        XMAJ iny, "xd"
        XMAJ dey, "xu"
        YMAJ iny, "yd"
        YMAJ dey, "yu"
        XSTP iny, "sd"
        XSTP dey, "su"

.macro VECS name
  .repeat 8, k
        .byte .lobyte(.ident(.sprintf("%s%d", name, k)))
  .endrepeat
  .repeat 8, k
        .byte .hibyte(.ident(.sprintf("%s%d", name, k)))
  .endrepeat
.endmacro
XDL:    VECS "xd"
XDH     = XDL + 8
XUL:    VECS "xu"
XUH     = XUL + 8
YDL:    VECS "yd"
YDH     = YDL + 8
YUL:    VECS "yu"
YUH     = YUL + 8
SDL:    VECS "sd"
SDH     = SDL + 8
SUL:    VECS "su"
SUH     = SUL + 8
LMT:    .byte $FF, $7F, $3F, $1F, $0F, $07, $03, $01
BITS:   .byte $80, $40, $20, $10, $08, $04, $02, $01

; ---------------------------------------------------------------------------
; Stars fly out of the centre, 1/16 farther each frame, as they would ahead
; of a moving ship; a new one near the centre when one leaves the view.
newstar:                        ; star X
        jsr rnd
        lda rs
        and #$7F
        clc
        adc #16
        sta STXL,x
        lda #0
        sta STXH,x
        lda rs
        bpl :+
        sec
        lda #0
        sbc STXL,x
        sta STXL,x
        lda #$FF
        sta STXH,x
:       jsr rnd
        lda rs
        and #$3F
        clc
        adc #8
        sta STYL,x
        lda #0
        sta STYH,x
        lda rs
        and #$40
        beq :+
        sec
        lda #0
        sbc STYL,x
        sta STYL,x
        lda #$FF
        sta STYH,x
:       rts

rnd:    lda rs+1                ; 16-bit xorshift (7, 9, 8)
        lsr
        lda rs
        ror
        eor rs+1
        sta rs+1
        ror
        eor rs
        sta rs
        eor rs+1
        sta rs+1
        rts

.macro GROW lo, hi              ; v += v >> 4 (star X)
        lda hi,x
        sta t16+1
        lda lo,x
        sta t16
        .repeat 4
        lda t16+1
        cmp #$80
        ror t16+1
        ror t16
        .endrepeat
        clc
        lda lo,x
        adc t16
        sta lo,x
        lda hi,x
        adc t16+1
        sta hi,x
.endmacro

stars:  ldx #0
@s:     stx ri
        lda paused
        bne :+
        GROW STXL, STXH
        GROW STYL, STYH
:       jsr spos
        bcc @plot
        ldx ri
        jsr newstar
        jsr spos
@plot:  ldx ri
        COL3 sx, sx+1
        sta SNC,x
        clc
        adc #BUFP
        sta ptr+1
        lda half
        sta ptr
        lda sy
        sta SNR,x
        tay
        lda sx
        and #7
        tax
        lda (ptr),y
        ora BITS,x
        sta (ptr),y
        ldx ri
        lda #1
        sta SNV,x
        inx
        cpx #NSTARS
        beq :+
        jmp @s
:       jmp pump

spos:   ldx ri                  ; star ri's pixel; carry set if not in the view
        lda STXL,x
        sta sx
        lda STXH,x
        .repeat 3
        cmp #$80
        ror
        ror sx
        .endrepeat
        sta sx+1
        clc
        lda sx
        adc #<CX
        sta sx
        lda sx+1
        adc #>CX
        sta sx+1
        lda STYL,x
        sta sy
        lda STYH,x
        .repeat 3
        cmp #$80
        ror
        ror sy
        .endrepeat
        sta sy+1
        clc
        lda sy
        adc #<CY
        sta sy
        lda sy+1
        adc #>CY
        sta sy+1
        jsr scode
        cmp #1
        rts

; one byte of the diff, for the stars: A = column, tmp2 = row
diff1:  sta ecol2
        clc
        adc #BUFP
        sta fp+1
        sta qp+1
        lda half
        sta fp                  ; fp: the half drawn, qp: the other
        eor #$80
        sta qp
        ldy tmp2
        lda (qp),y
        bne @o
        ora (fp),y
        beq @r
        ldx tmp2
        ldy ecol2
        jmp emit
@o:     cmp (fp),y
        beq @c
        lda (fp),y
        ldx tmp2
        ldy ecol2
        jsr emit
        ldy tmp2
@c:     lda #0
        sta (qp),y
@r:     rts

stardiff:
        ldx #0
@s:     stx ri
        lda SOV,x
        beq :+
        lda SOR,x
        sta tmp2
        lda SOC,x
        jsr diff1
        ldx ri
:       lda SNV,x
        beq :+
        lda SNR,x
        sta tmp2
        lda SNC,x
        jsr diff1
        ldx ri
:       lda SNV,x
        sta SOV,x
        lda SNC,x
        sta SOC,x
        lda SNR,x
        sta SOR,x
        inx
        cpx #NSTARS
        bne @s
        rts

; ---------------------------------------------------------------------------
; The diff's rectangles: per object the old and the new box (one box when
; their union is no bigger than both), per star the old and the new byte.
addrect:                        ; A, X = columns, tmp, tmp2 = rows
        ldy rcnt
        cpy #64
        bcs :+
        sta RCC0,y
        txa
        sta RCC1,y
        lda tmp
        sta RCR0,y
        lda tmp2
        sta RCR1,y
        inc rcnt
:       rts

rects:  lda #0
        sta rcnt
        sta ri
@o:     ldx ri
        lda OBV,x
        and NBV,x
        bne @both
        lda OBV,x
        beq @newonly
        jsr oldrect
        jmp @done
@newonly:
        lda NBV,x
        bne :+
        jmp @done
:       jsr newrect
        jmp @done
@both:  ; union U; areas
        lda OBC0,x
        cmp NBC0,x
        bcc :+
        lda NBC0,x
:       sta etmp                ; U c0
        lda OBC1,x
        cmp NBC1,x
        bcs :+
        lda NBC1,x
:       sta etmp2               ; U c1
        lda OBR0,x
        cmp NBR0,x
        bcc :+
        lda NBR0,x
:       sta tmp                 ; U r0
        lda OBR1,x
        cmp NBR1,x
        bcs :+
        lda NBR1,x
:       sta tmp2                ; U r1
        ; area(U) <= area(old) + area(new)?
        sec
        lda etmp2
        sbc etmp
        clc
        adc #1
        pha
        sec
        lda tmp2
        sbc tmp
        clc
        adc #1
        tay
        pla
        jsr umul
        lda prodl
        sta qp
        lda prodh
        sta qp+1                ; area(U)
        ldx ri
        jsr areaold
        lda prodl
        sta sp1
        lda prodh
        sta sp1+1
        ldx ri
        jsr areanew
        clc
        lda prodl
        adc sp1
        sta sp1
        lda prodh
        adc sp1+1
        sta sp1+1
        lda sp1                 ; sum - U >= 0: one box
        cmp qp
        lda sp1+1
        sbc qp+1
        bcc @two
        lda etmp
        ldx etmp2
        jsr addrect
        jmp @done
@two:   ldx ri
        jsr oldrect
        ldx ri
        jsr newrect
@done:  ldx ri                  ; the new box is the old one now
        lda NBV,x
        sta OBV,x
        lda NBC0,x
        sta OBC0,x
        lda NBC1,x
        sta OBC1,x
        lda NBR0,x
        sta OBR0,x
        lda NBR1,x
        sta OBR1,x
        inc ri
        lda ri
        cmp #NOBJ
        beq :+
        jmp @o
:       rts

oldrect:
        lda OBR0,x
        sta tmp
        lda OBR1,x
        sta tmp2
        lda OBC1,x
        pha
        lda OBC0,x
        tay
        pla
        tax
        tya
        jmp addrect
newrect:
        lda NBR0,x
        sta tmp
        lda NBR1,x
        sta tmp2
        lda NBC1,x
        pha
        lda NBC0,x
        tay
        pla
        tax
        tya
        jmp addrect

areaold:                        ; prod = (c1-c0+1) * (r1-r0+1)
        sec
        lda OBC1,x
        sbc OBC0,x
        clc
        adc #1
        pha
        sec
        lda OBR1,x
        sbc OBR0,x
        clc
        adc #1
        tay
        pla
        jmp umul
areanew:
        sec
        lda NBC1,x
        sbc NBC0,x
        clc
        adc #1
        pha
        sec
        lda NBR1,x
        sbc NBR0,x
        clc
        adc #1
        tay
        pla
        jmp umul

; ---------------------------------------------------------------------------
; The diff: every rectangle's rows through the chain of the half drawn
diff:   jsr qinit
        lda #0
        sta ri
@r:     lda ri
        cmp rcnt
        bne :+
        jmp stardiff
:       tax
        ldy RCC1,x              ; stop after column c1: an RTS over element c1+1
        iny
        lda parity
        bne @p1
        lda CH0L,y
        sta fp
        lda CH0H,y
        sta fp+1
        ldy RCC0,x
        lda CH0L,y
        sta callch+1
        lda CH0H,y
        sta callch+2
        jmp @go
@p1:    lda CH1L,y
        sta fp
        lda CH1H,y
        sta fp+1
        ldy RCC0,x
        lda CH1L,y
        sta callch+1
        lda CH1H,y
        sta callch+2
@go:    ldy #0
        lda (fp),y
        sta psave
        lda #$60
        sta (fp),y
        lda RCR1,x
        sta tmp2
        lda RCR0,x
        sta cur
@y:     ldx cur
        jsr callch
        lda cur
        and #7
        bne :+
        jsr pump
:       lda cur
        cmp tmp2
        beq @end
        inc cur
        jmp @y
@end:   ldy #0
        lda psave
        sta (fp),y
        inc ri
        jmp @r

callch: jmp $FFFF               ; (patched: the rectangle's first column)

; ---------------------------------------------------------------------------
; The queue: entries of a column and a byte, in blocks of two pages (the
; columns, then the bytes). Column $FF marks a new row (the byte is the
; row), $FE ends the queue. Queue A is at $6C00-$7FFF, queue B at
; $E000-$F3FF; the last block of each is kept for the end mark: when a
; frame fills the rest, the pump sends the queue before at once and the
; frame's other bytes go straight to the VDC.
QAP     = >QA
QBP     = >QB
QALAST  = $7E
QBLAST  = $F2

qinit:  lda #$E4                ; emit as it was (see godirect)
        sta emit
        lda #erow
        sta emit+1
        lda #$D0
        sta emit+2
        ldx #QAP
        lda #QALAST
        ldy qsel
        beq :+
        ldx #QBP
        lda #QBLAST
:       stx qsc+2
        stx qfirst
        inx
        stx qsv+2
        sta qlast
        lda #0
        sta qi
        lda #$FF
        sta erow
        rts

qfirst: .byte 0
qlast:  .byte 0

; A = the byte for VDC row X, column Y (X kept)
emit:   cpx erow
        bne emark
eput:   sty ecol
        ldy qi
qsv:    sta QA+256,y
        lda ecol
qsc:    sta QA,y
        inc qi
        beq ewrap
        rts
emark:  stx erow                ; a row marker first
        pha
        sty ecol2
        txa
        ldy #$FF
        jsr eput
        ldy ecol2
        pla
        jmp eput
ewrap:  lda qsc+2               ; the next block
        clc
        adc #2
        sta qsc+2
        adc #1
        sta qsv+2
        cmp qlast
        bcs godirect
        rts

; The queue is full: the one before goes out now, and so does the rest of
; this frame, a byte at a time (emit becomes edirect)
godirect:
        txa
        pha
        jsr flush
        lda #$4C
        sta emit
        lda #<edirect
        sta emit+1
        lda #>edirect
        sta emit+2
        lda #1
        sta qover
        pla
        tax
        rts

edirect:
        sta etmp
        stx erow
        tya
        clc
        adc VROWL,x
        pha
        lda VROWH,x
        adc #0
        ldx #18
        jsr vdcw
        pla
        ldx #19
        jsr vdcw
        lda etmp
        ldx #31
        jsr vdcw
        ldx erow
        lda #$FF                ; the pump must set the address again
        sta pnext
        sta pch
        rts

endq:   ldy #$FE                ; the end mark (always fits: the last block)
        lda #0
        jsr eput
        lda qsc+2               ; entries in it, for the HUD
        sec
        sbc qfirst
        lsr
        sta qbytes+1
        lda qi
        sta qbytes
        clc
        adc SUMS+12
        sta SUMS+12
        lda qbytes+1
        adc SUMS+13
        sta SUMS+13
        bcc :+
        inc SUMS+14
:       rts

; The queue just filled goes to the pump, when it has sent the one before
handover:
        lda #3
        jsr setphase
:       lda pact
        beq :+
        jsr pump
        jmp :-
:       ldx qfirst
        stx prc+2
        inx
        stx prv+2
        stx prv2+2
        lda #0
        sta pi
        lda #$FF
        sta pnext
        sta pch
        lda #1
        sta pact
        lda qsel
        eor #1
        sta qsel
        lda #0
        jmp setphase

flush:  lda mode                ; all of it now, whatever the VDC is drawing
        pha
        lda #0
        sta mode
:       lda pact
        beq :+
        jsr pump
        jmp :-
:       pla
        sta mode
        rts

; Sends entries while the VDC is in its vertical blank (or always, in WAIT
; mode), looking at the blank every 8 entries.
pump:   lda pact
        bne :+
        rts
:       lda mode
        beq :+
        lda VDC_A
        and #$20
        bne :+
        rts
:       lda phase
        pha
        lda #2
        jsr setphase
        ldx #31
        stx VDC_A
        ldy pi
pue:
prc:    lda QA,y                ; the column
        cmp #$FE
        bcs pumark
        cmp pnext
        bne puaddr
pudata:
prv:    lda QA+256,y
:       bit VDC_A
        bpl :-
        sta VDC_D
        inc pnext
        inc pcl
        bne punext
        inc pch
punext:  iny
        beq puwrap
        tya
        and #7
        bne pue
        lda mode
        beq pue
        lda VDC_A
        and #$20
        bne pue
        sty pi
        jmp puout
puwrap:  inc prc+2
        inc prc+2
        inc prv+2
        inc prv+2
        inc prv2+2
        inc prv2+2
        jmp pue
puaddr:  sta pnext               ; VDC address = row + column
        clc
        adc pbl
        sta tmp3
        lda pbh
        adc #0
        cmp pch
        beq pulo
        sta pch
        ldx #18
        stx VDC_A
:       bit VDC_A
        bpl :-
        sta VDC_D
pulo:    lda tmp3
        sta pcl
        ldx #19
        stx VDC_A
:       bit VDC_A
        bpl :-
        sta VDC_D
        ldx #31
        stx VDC_A
        jmp pudata
pumark:  bne purow                ; $FE: the end
        lda #0
        sta pact
        jmp puout
purow:
prv2:   lda QA+256,y            ; $FF: a new row
        tax
        lda VROWL,x
        sta pbl
        lda VROWH,x
        sta pbh
        lda #$FF
        sta pnext
        jmp punext
puout:   pla
        jmp setphase

; ---------------------------------------------------------------------------
; Time: CIA 2 timer A counts down a tick a microsecond. setphase adds the
; ticks since the last call to the phase in progress, then starts phase A
; (0 draw, 1 diff, 2 send, 3 wait).
gettime:
        lda $DD05
        sta t16+1
        lda $DD04
        ldx $DD05
        cpx t16+1
        beq :+
        stx t16+1
        lda $DD04
:       sta t16
        rts

setphase:
        pha
        lda t16
        pha
        lda t16+1
        pha
        jsr gettime
        sec
        lda tlast
        sbc t16
        sta etmp2
        lda tlast+1
        sbc t16+1
        tay
        lda t16
        sta tlast
        lda t16+1
        sta tlast+1
        lda phase
        asl
        clc
        adc phase
        tax                     ; 3 bytes a phase
        clc
        lda etmp2
        adc SUMS,x
        sta SUMS,x
        tya
        adc SUMS+1,x
        sta SUMS+1,x
        bcc :+
        inc SUMS+2,x
:       pla
        sta t16+1
        pla
        sta t16
        pla
        sta phase
        rts

; once a second: the frames counted, the averages; then the HUD's two
; lines of numbers, one a frame
clock:  inc fcount
        lda $DC09
        cmp lastsec
        beq @hud
        sta lastsec
        lda fcount
        sta FPS
        ldx #0                  ; SUMS / frames
@a:     stx ri
        txa
        asl
        clc
        adc ri
        tay
        lda SUMS,y
        sta t16
        lda SUMS+1,y
        sta t16+1
        lda SUMS+2,y
        sta tmp
        lda #0
        sta SUMS,y
        sta SUMS+1,y
        sta SUMS+2,y
        jsr div24
        lda ri
        asl
        tax
        lda t16
        sta AVG,x
        lda t16+1
        sta AVG+1,x
        ldx ri
        inx
        cpx #5
        bne @a
        lda #0
        sta fcount
        lda hudon
        ora #3
        sta hudon
@hud:   lda hudon
        lsr
        bcc :+
        lda hudon
        and #$FE
        sta hudon
        jmp hud2
:       lsr
        bcc :+
        lda hudon
        and #$FD
        sta hudon
        jmp hud3
:       rts

; (tmp:t16) / fcount -> t16 (clamped at 65535)
div24:  lda #0
        sta etmp
        ldx #24
@l:     asl t16
        rol t16+1
        rol tmp
        rol etmp
        bcs @sub
        lda etmp
        cmp fcount
        bcc @nx
@sub:   lda etmp
        sbc fcount
        sta etmp
        inc t16
@nx:    dex
        bne @l
        lda tmp
        beq :+
        lda #$FF
        sta t16
        sta t16+1
:       rts

; ---------------------------------------------------------------------------
; The HUD: text drawn into the bitmap below the view, through the queue.
; A/X = the text (screen codes, 0 ends it), Y = its pixel row: all of it
hudtext:
        sta fp
        stx fp+1
        sty hrow
        ldy #0
:       lda (fp),y
        beq :+
        sta HTXT,y
        iny
        bne :-
:       sty hf1
        lda #0
        sta hf0
        jmp hudfield

; HTXT's columns hf0 .. hf1-1, at pixel rows hrow .. hrow+7
hudfield:
        lda #0
        sta ri
@r:     lda ri                  ; fp = the font's row ri
        lsr
        lsr
        clc
        adc #>FONTP
        sta fp+1
        lda ri
        and #3
        lsr
        ror
        ror
        sta fp
        ldy hf0
@c:     sty hcol
        lda HTXT,y
        tay
        lda (fp),y
        pha
        clc
        lda hrow
        adc ri
        tax
        pla
        ldy hcol
        jsr emit
        ldy hcol
        iny
        cpy hf1
        bne @c
        inc ri
        lda ri
        cmp #8
        bne @r
        rts

; copy the text at (fp) to HTXT
htcopy: ldy #0
:       lda (fp),y
        beq :+
        sta HTXT,y
        iny
        bne :-
:       rts

; the fields of a line: pairs of columns from (fp), $FF ends them
hfields:
        sta fp
        stx fp+1
        sty hrow
        ldy #0
@f:     lda (fp),y
        cmp #$FF
        beq @d
        sta hf0
        iny
        lda (fp),y
        sta hf1
        iny
        tya
        pha
        lda fp
        pha
        lda fp+1
        pha
        jsr hudfield
        pla
        sta fp+1
        pla
        sta fp
        pla
        tay
        jmp @f
@d:     rts

; line 2: frames a second, ships, the settings, the queue's entries
hud2:   lda #<TXT2
        sta fp
        lda #>TXT2
        sta fp+1
        jsr htcopy
        lda FPS
        sta num
        lda #0
        sta num+1
        ldx #4
        jsr put3
        lda nships
        clc
        adc #$30
        sta HTXT+16
        ldx #0
        lda mode
        beq :+
        ldx #5
:       ldy #0
:       lda MODES,x
        sta HTXT+28,y
        inx
        iny
        cpy #5
        bne :-
        ldx #0
        lda cull
        beq :+
        ldx #3
:       ldy #0
:       lda ONOFF,x
        sta HTXT+52,y
        inx
        iny
        cpy #3
        bne :-
        lda AVG+8
        sta num
        lda AVG+9
        sta num+1
        ldx #64
        jsr put5
        lda paused
        beq :++
        ldy #0
:       lda PAUSEDT,y
        sta HTXT+71,y
        iny
        cpy #6
        bne :-
:       lda #<F2
        ldx #>F2
        ldy #HUDR2
        jmp hfields

; line 3: the time a frame takes, by phase
hud3:   lda #<TXT3
        sta fp
        lda #>TXT3
        sta fp+1
        jsr htcopy
        ldy #0
:       lda AVG,y
        sta num
        lda AVG+1,y
        sta num+1
        sty ri
        lda TIMECOL,y
        tax
        jsr put5
        ldy ri
        iny
        iny
        cpy #8
        bne :-
        lda qover
        beq :++
        ldy #0
:       lda OVERT,y
        sta HTXT+62,y
        iny
        cpy #4
        bne :-
        lda #0
        sta qover
:       lda #<F3
        ldx #>F3
        ldy #HUDR3
        jmp hfields

F2:     .byte 4, 7, 16, 17, 28, 33, 52, 55, 64, 69, 71, 77, $FF
F3:     .byte 5, 10, 17, 22, 29, 34, 41, 46, 62, 66, $FF
TIMECOL: .byte 5, 0, 17, 0, 29, 0, 41

; num as 5 digits at HTXT+X (spaces before the first); put3: the last 3
put5:   ldy #0
putn:   lda #0
        sta etmp                ; a digit other than 0 seen
@d:     lda #0
        sta etmp2
@s:     sec
        lda num
        sbc P10L,y
        sta tmp
        lda num+1
        sbc P10H,y
        bcc @x
        sta num+1
        lda tmp
        sta num
        inc etmp2
        bne @s
@x:     lda etmp2
        ora etmp
        bne @nz
        cpy #4
        beq @nz
        lda #$20
        bne @put
@nz:    lda #1
        sta etmp
        lda etmp2
        ora #$30
@put:   sta HTXT,x
        inx
        iny
        cpy #5
        bne @d
        rts
put3:   ldy #2
        jmp putn

P10L:   .byte <10000, <1000, <100, <10, <1
P10H:   .byte >10000, >1000, >100, >10, >1

TXT1:   .byte "VDCWIRE  A WIREFRAME TEST FOR THE C128 VDC  640X200  CPU AT 2 MHZ", 0
TXT2:   .byte "FPS ", "   ", "   ", "SHIPS ", " ", "   ", "F1 SEND ", "     ", "   "
        .byte "F3 HIDDEN LINES ", "   ", "   ", "BYTES ", "     ", "  ", "      ", 0
TXT3:   .byte "DRAW ", "     ", "  DIFF ", "     ", "  SEND ", "     ", "  WAIT ", "     "
        .byte "  US A FRAME", "    ", "    ", 0
TXT4:   .byte "KEYS  1-5 SHIPS   F1 SEND MODE   F3 HIDDEN LINES   SPACE PAUSE", 0
MODES:  .byte "WAIT BLANK"
ONOFF:  .byte "OFFON "
PAUSEDT: .byte "PAUSED"
OVERT:  .byte "FULL"

; ---------------------------------------------------------------------------
; Keys, by the CIA's matrix, or a frame's worth from KINJ when it is not 0.
; Bits: 0 F1, 1 F3, 2-6 the keys 1-5, 7 SPACE.
KEYCOL: .byte $FE, $FE, $7F, $7F, $FD, $FD, $FB, $7F
KEYROW: .byte $10, $20, $01, $08, $01, $08, $01, $10

keys:   lda KINJ
        beq @scan
        ldx #0
        stx KINJ
        jmp @have
@scan:  lda #0
        sta etmp
        ldx #7
@k:     lda KEYCOL,x
        sta $DC00
        lda $DC01
        and KEYROW,x
        cmp #1                  ; carry set: not pressed
        rol etmp
        dex
        bpl @k
        lda #$FF
        sta $DC00
        lda etmp
        eor #$FF                ; 1 = pressed
@have:  tax
        eor keyold
        stx keyold
        stx etmp
        and etmp                ; pressed now, not a frame ago
        bne :+
        rts
:       sta etmp
        lda #1
        sta hudon
        lda etmp
        and #$01
        beq :+
        lda mode
        eor #1
        sta mode
:       lda etmp
        and #$02
        beq :+
        lda cull
        eor #1
        sta cull
:       lda etmp
        and #$80
        beq :+
        lda paused
        eor #1
        sta paused
:       lda etmp
        lsr
        lsr
        ldx #1
        ldy #5
@n:     lsr
        bcs @set
        inx
        dey
        bne @n
        rts
@set:   stx nships
        rts

; ---------------------------------------------------------------------------
; The diff's chains, one for each half drawn. Element c compares column c
; of the two halves at row X:
;   old 0, new 0 (most bytes): 13 cycles, on to c+1;
;   old 0, new x: the VDC gets x;
;   old x: the VDC gets new if it differs; old is cleared either way.
; A rectangle's columns run from its first element to an RTS written over
; the element after its last.
        .segment "CHAIN"
.macro CHAIN p
  .repeat 80, c
.ident(.sprintf("ch%d_%d", p, c)):
        lda BUFP * 256 + c * 256 + (1 - p) * 128, x
        bne :+
        ora BUFP * 256 + c * 256 + p * 128, x
        beq .ident(.sprintf("ch%d_%d", p, c + 1))
        ldy #c
        jsr emit
        jmp .ident(.sprintf("ch%d_%d", p, c + 1))
:       cmp BUFP * 256 + c * 256 + p * 128, x
        beq :+
        lda BUFP * 256 + c * 256 + p * 128, x
        ldy #c
        jsr emit
:       lda #0
        sta BUFP * 256 + c * 256 + (1 - p) * 128, x
  .endrepeat
.ident(.sprintf("ch%d_%d", p, 80)):
        rts
.endmacro

        CHAIN 0
        CHAIN 1

CH0L:
  .repeat 81, c
        .byte .lobyte(.ident(.sprintf("ch0_%d", c)))
  .endrepeat
CH0H:
  .repeat 81, c
        .byte .hibyte(.ident(.sprintf("ch0_%d", c)))
  .endrepeat
CH1L:
  .repeat 81, c
        .byte .lobyte(.ident(.sprintf("ch1_%d", c)))
  .endrepeat
CH1H:
  .repeat 81, c
        .byte .hibyte(.ident(.sprintf("ch1_%d", c)))
  .endrepeat

        .include "tables.s"
