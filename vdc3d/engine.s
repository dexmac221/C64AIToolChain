; VDC3D - a raycaster on the Commodore 128's 80-column screen, at 2 MHz.
;
; The 3D view is 80x20 characters of the VDC's alternate character set. For
; every column a ray finds a wall, and the column is drawn with characters
; that are empty, full, or a wall edge (1-7 lines filled), in four dither
; densities, each with a "seam" variant that marks where two blocks meet.
; Every character cell has its own colour (the VDC's attributes), so the
; walls are coloured and fade with distance.
;
; At 2 MHz the VIC-II can't read memory and the 40-column screen is blank;
; the VDC has its own memory and doesn't care.
;
; VDC memory, 16 KB (the stock C128), three screens:
;   $0000 screen 0       $0800 attributes 0
;   $1000 screen 1       $1800 attributes 1
;   $2000 main character set: the ROM font, of which the HUD uses 0-64
;   $2410 screen 2       (over main-set characters nobody uses)
;   $3000 alternate set: the 3D characters, 0-127
;   $3800 attributes 2   (over alternate characters 128-255)
; A frame is drawn into a screen that isn't shown, then shown from the next
; VDC frame on; with three screens the program never waits for the blank.
;
; The pose (posx, posy, ang) can be written through the monitor; ref.py
; renders the same pose in Python, byte for byte, and sim.py runs this
; code's render in a 6502 emulator.

        .include "tables.inc"

VDC_A   = $D600
VDC_D   = $D601
MMUCR   = $FF00
AGENT   = $033C         ; joystick bits from outside (monitor), ORed in;
                        ; bit 7 set = ignore keyboard and joystick (tests)

        .export posx, posy, ang, BUF, ATTRROW, ATTRO, ZBUF, frames, rayus, vdcus, fps, xmode, tA, tm, sprites
        .export newgame, drawweapon, health, ammo, left, state, OBJT, OBJXL, OBJXH, OBJYL, OBJYH, OBJHP

; ---------------------------------------------------------------------------
        .zeropage
posx:   .res 2          ; 8.8 cells
posy:   .res 2
ang:    .res 2          ; 0..2047
col:    .res 1
ah:     .res 1          ; ray angle, high (0..7) and low byte
al:     .res 1
sx:     .res 2          ; distance along the ray to the next x / y gridline
sy:     .res 2
dxl:    .res 1          ; distance between x gridlines along the ray
dxh:    .res 1
dyl:    .res 1
dyh:    .res 1
mx0:    .res 1          ; the player's cell
rowp0:  .res 2          ; the player's map row
rowp:   .res 2          ; the ray's map row (Y = its column)
side:   .res 1          ; 0 = the ray crossed an x gridline, 1 = a y gridline
dist:   .res 2
cell:   .res 1
hh:     .res 1          ; wall half-height, scan lines (0..80)
base:   .res 1          ; character base: pattern * 32 (+ 16 for a seam)
nfull:  .res 1          ; hh / 8: full rows each side of the horizon
kpart:  .res 1          ; hh & 7: lines in the edge character
idl:    .res 1          ; the wall cell hit (its map address)
idh:    .res 1
lidl:   .res 1          ; ... and the previous column's
lidh:   .res 1
lside:  .res 1
t1:     .res 1
rp:     .res 2
cp:     .res 2
sp:     .res 2
src:    .res 2
va:     .res 2
vl:     .res 2
draw:   .res 1          ; the screen being drawn: 0, 1, 2
act:    .res 1          ; bit 0 fwd, 1 back, 2 turn left, 3 turn right, 4/5 strafe l/r
k0:     .res 1
k1:     .res 1
k2:     .res 1
k7:     .res 1
lastf1: .res 1
xmode:  .res 1          ; how the screen codes go to the VDC: 0 runs, 1 wait, 2 no wait
mvx:    .res 1
mvy:    .res 1
ddx:    .res 1
ddy:    .res 1
nx:     .res 2
tp:     .res 2
num:    .res 2
digit:  .res 1
t0:     .res 2
tm:     .res 2
fcount: .res 1
lastsec: .res 1
fps:    .res 1
frames: .res 2
rayus:  .res 2          ; microseconds (CIA ticks, 1 MHz) for the rays...
vdcus:  .res 2          ; ... and for sending the frame to the VDC
cosa:   .res 1          ; cos and sin of the view angle (x127), and -sin
sina:   .res 1
nsina:  .res 1
mdx:    .res 2          ; object - player
mdy:    .res 2
m16:    .res 2          ; multiplications
m8:     .res 1
p24:    .res 3
acc:    .res 3
sgn:    .res 1
depth:  .res 2
lat:    .res 2
oi:     .res 1
nvis:   .res 1
kk:     .res 1
shs:    .res 1
sw:     .res 1
sh:     .res 1
srow:   .res 1
scol:   .res 2
scnt:   .res 1
cmin:   .res 1
cmax:   .res 1
spp:    .res 2          ; sprite codes and attributes, this column
sqp:    .res 2
stopp:  .res 2          ; where the drawing stops (an RTS goes there)
stopop: .res 1
orow:   .res 1
op:     .res 2
hoff:   .res 2          ; HUD offset for hudat
cool:   .res 1          ; frames until the gun fires again
flash:  .res 1          ; frames of muzzle flash left
ammo:   .res 1
health: .res 1
left:   .res 1          ; drones still flying
state:  .res 1          ; 0 playing, 1 dead, 2 station clear
hurt:   .res 1          ; frames of red background left
rnd:    .res 1
sndoff: .res 1          ; voices to release next frame (bits 0-2)
lastspc: .res 1
aio:    .res 1          ; the object the AI is looking at
adx:    .res 2          ; player - object
ady:    .res 2
sorti:  .res 1
sortn:  .res 1
rb:     .res 2          ; the row being sent
rows:   .res 1
cur:    .res 1
tA:     .res 2          ; timer after the screen codes (debug)

        .bss
BUF:    .res $800       ; screen codes of the view, row by row (1600 used)
ATTRO:  .res VW * VH    ; sprite attributes over the walls' (0 = none): BUF + $800
ATTRROW: .res VW        ; one attribute per column (every row the same)
ZBUF:   .res VW         ; each column's wall half-height
OMIN:   .res VH         ; each row's first and last column with sprite attributes
OMAX:   .res VH
VDL:    .res MAXOBJ     ; the visible objects: depth, centre column, half-height,
VDH:    .res MAXOBJ     ; size
VCXL:   .res MAXOBJ
VCXH:   .res MAXOBJ
VHS:    .res MAXOBJ
VK:     .res MAXOBJ
VORD:   .res MAXOBJ     ; their order, far to near
HUDNUM: .res 26         ; FPS 2, RAYS 5, VDC 5, F1 mode 6, health 3, ammo 3, left 2
OBJXL:  .res MAXOBJ     ; the objects: position, type (0 none, 1 drone,
OBJXH:  .res MAXOBJ     ; 2 explosion), hit points, timer, awake
OBJYL:  .res MAXOBJ
OBJYH:  .res MAXOBJ
OBJT:   .res MAXOBJ
OBJHP:  .res MAXOBJ
OBJTM:  .res MAXOBJ
OBJAW:  .res MAXOBJ
VOB:    .res MAXOBJ     ; visible object -> object
DIGITS: .res 5
SNDCTL: .res 21         ; per voice (0, 7, 14): +0 release pending, +1 control without gate

; ---------------------------------------------------------------------------
        .segment "LOADADDR"
        .word $1C01

        .segment "EXEHDR"
        .word @next
        .word 10
        .byte $9E, "7181", 0            ; 10 SYS 7181 ($1C0D)
@next:  .word 0

; ---------------------------------------------------------------------------
        .code
start:
        sei
        lda #$3E                ; RAM bank 0 everywhere, I/O at $D000
        sta MMUCR
        ldx #$FF
        txs
        cld
        lda #<nmi
        sta $FFFA
        sta $FFFE
        lda #>nmi
        sta $FFFB
        sta $FFFF
        lda #$7F                ; no interrupts from the CIAs or the VIC-II
        sta $DC0D
        sta $DD0D
        lda $DC0D
        lda $DD0D
        lda #0
        sta $D01A
        lda #$FF
        sta $D019
        lda $D011               ; 40-column screen off, CPU at 2 MHz
        and #$EF
        sta $D011
        lda #1
        sta $D030
        lda #$FF                ; keyboard: CIA 1 port A out, port B in
        sta $DC02
        lda #0
        sta $DC03
        lda #$FF
        sta $DC00
        sta $D02F               ; the C128's extra key lines: none selected
        lda #0
        sta AGENT
        lda $DC0E               ; TOD clock at 50 Hz, started
        ora #$80
        sta $DC0E
        lda $DC0F
        and #$7F
        sta $DC0F
        lda #0
        sta $DC0B
        sta $DC0A
        sta $DC09
        sta $DC08
        lda #$FF                ; CIA 2 timer A: free-running microseconds
        sta $DD04
        sta $DD05
        lda #$11
        sta $DD0E

        ldx #0                  ; zero page variables from posx on
        lda #0
:       sta posx,x
        inx
        cpx #<(vdcus + 2 - posx)
        bne :-
        lda #$B0
        ldx #11
:       sta HUDNUM,x
        dex
        bpl :-
        jsr modetxt
        lda #<ATTRO             ; no sprite attributes yet
        sta op
        lda #>ATTRO
        sta op+1
        ldx #>(VW*VH) + 1
        ldy #0
        tya
:       sta (op),y
        iny
        bne :-
        inc op+1
        dex
        bne :-
        ldx #VH-1
:       lda #255
        sta OMIN,x
        lda #0
        sta OMAX,x
        dex
        bpl :-
        jsr vdcinit
        lda #1                  ; screen 0 is shown, draw into 1
        sta draw
        lda #$0F                ; SID volume
        sta $D418
        lda #$A7
        sta rnd
        jsr newgame

mainloop:
        jsr input
        lda state
        beq @play
        jsr restart             ; dead or clear: SPACE starts again
        jmp @view
@play:  jsr move
        jsr objupd
@view:  jsr readt
        sta t0+1
        stx t0
        jsr render
        jsr sprites
        lda state
        bne :+
        jsr shoot
:       jsr drawweapon
        jsr gamenums
        jsr readt
        sta tm+1
        stx tm
        sec
        lda t0
        sbc tm
        sta rayus
        lda t0+1
        sbc tm+1
        sta rayus+1
        jsr xfer
        jsr flip
        jsr sndtick
        jsr hurtfx
        inc fcount
        lda $DC09               ; a new second on the TOD clock?
        cmp lastsec
        beq @same
        sta lastsec
        lda fcount
        sta fps
        lda #0
        sta fcount
        jsr hudnums             ; the HUD numbers change once a second
@same:  inc frames
        bne @nf
        inc frames+1
@nf:    jmp mainloop

nmi:    rti

; A:X = CIA 2 timer A (high:low), read consistently
readt:  lda $DD05
        ldx $DD04
        cmp $DD05
        bne readt
        rts

; ---------------------------------------------------------------------------
; VDC access
vdcw:   stx VDC_A               ; register X = A
@w:     bit VDC_A
        bpl @w
        sta VDC_D
        rts

vdcr:   stx VDC_A               ; A = register X
@w:     bit VDC_A
        bpl @w
        lda VDC_D
        rts

vaddr:  ldx #18                 ; update address = va, data register selected
        lda va+1
        jsr vdcw
        ldx #19
        lda va
        jsr vdcw
        lda #31
        sta VDC_A
        rts

vput:   bit VDC_A               ; A -> VDC memory, next address
        bpl vput
        sta VDC_D
        rts

vcopyin:                        ; vl bytes from (src) to VDC va
        jsr vaddr
        ldy #0
@loop:  lda vl
        ora vl+1
        beq @done
        lda (src),y
        jsr vput
        inc src
        bne @s
        inc src+1
@s:     lda vl
        bne @d
        dec vl+1
@d:     dec vl
        jmp @loop
@done:  rts

vfill:                          ; vl bytes of A at VDC va
        pha
        jsr vaddr
        pla
        tay
@loop:  lda vl
        ora vl+1
        beq @done
        tya
        jsr vput
        lda vl
        bne @d
        dec vl+1
@d:     dec vl
        jmp @loop
@done:  rts

.macro SETW addr, value
        lda #<(value)
        sta addr
        lda #>(value)
        sta addr+1
.endmacro

SCR0 = $0000
SCR1 = $1000
ATR0 = $0800
ATR1 = $1800
SCRL:   .byte <SCR0, <SCR1
SCRH:   .byte >SCR0, >SCR1
ATRL:   .byte <ATR0, <ATR1
ATRH:   .byte >ATR0, >ATR1
MOS4:   .byte $00, $F0, $0F, $FF        ; two mosaic blocks side by side

vdcinit:
        ldx #25                 ; text mode, attributes on (keep the h-scroll)
        jsr vdcr
        and #$0F
        ora #$40
        jsr vdcw
        ldx #26                 ; background black
        lda #$00
        jsr vdcw
        ldx #10                 ; no cursor
        lda #$20
        jsr vdcw
        ldx #28                 ; character sets at $2000 (keep the RAM type)
        jsr vdcr
        and #$10
        ora #$20
        jsr vdcw
        ldx #27
        lda #0
        jsr vdcw
        lda #0                  ; show screen 0
        jsr show
        ; the ROM font's characters 0-64 to alternate 128-192, for the HUD
        SETW va, $3800
        jsr vaddr
        ldx #24
        jsr vdcr
        ora #$80
        jsr vdcw
        ldx #32
        lda #$20
        jsr vdcw
        ldx #33
        lda #$00
        jsr vdcw
        ldx #30
        .repeat 4
        lda #255
        jsr vdcw
        .endrepeat
        lda #65*16 - 4*255
        jsr vdcw
        ldx #24                 ; block writes fill again
        jsr vdcr
        and #$7F
        jsr vdcw
        SETW va, $3000          ; the 3D characters: alternate 0-127
        SETW src, VCHARS
        SETW vl, 2048
        jsr vcopyin
        SETW va, $2000          ; the main set: 256 mosaic characters, 2x4
        jsr vaddr               ; blocks (bit 0 top left, bit 1 top right...)
        lda #0
        sta cur
@mc:    lda cur
        sta t1
        ldy #4
@mp:    lda t1
        and #3
        tax
        lda MOS4,x
        jsr vput
        jsr vput
        lsr t1
        lsr t1
        dey
        bne @mp
        lda #0
        ldy #8
@mz:    jsr vput
        dey
        bne @mz
        inc cur
        bne @mc
        lda #0
        sta draw
@scr:   ldx draw                ; each screen: blank view, black attributes,
        lda SCRL,x              ; the HUD
        sta va
        lda SCRH,x
        sta va+1
        SETW vl, VW*VH
        lda #$00
        jsr vfill
        ldx draw
        lda ATRL,x
        sta va
        lda ATRH,x
        sta va+1
        SETW vl, VW*VH
        lda #$00
        jsr vfill
        jsr hudbase
        SETW src, HUDS
        SETW vl, 400
        jsr vcopyin
        jsr hudbase
        clc
        lda va+1
        adc #>(ATR0 - SCR0)
        sta va+1
        SETW src, HUDA
        SETW vl, 400
        jsr vcopyin
        inc draw
        lda draw
        cmp #2
        beq :+
        jmp @scr
:       rts

; va = the HUD (row VH) of screen 'draw'
hudbase:
        ldx draw
        clc
        lda SCRL,x
        adc #<(VW*VH)
        sta va
        lda SCRH,x
        adc #>(VW*VH)
        sta va+1
        rts

; show screen A (0..2) from the next VDC frame on
show:   tay
        lda SCRH,y
        ldx #12
        jsr vdcw
        lda SCRL,y
        ldx #13
        jsr vdcw
        lda ATRH,y
        ldx #20
        jsr vdcw
        lda ATRL,y
        ldx #21
        jmp vdcw

; ---------------------------------------------------------------------------
; Multiplications f * D >> 8 (f 8 bits, set once a frame; D 16 bits), with
; quarter squares: a*b = SQ1[a+b] - SQ2[255-a+b]. The table addresses in
; the code carry f, so each multiplier has its own copy.
.macro MULR name, dlo, dhi, out
.proc name
        ldx dlo
        sec
f1:     lda SQ1L,x
g1:     sbc SQ2L,x
f2:     lda SQ1H,x
g2:     sbc SQ2H,x
        sta t1                  ; high byte of f * D.low
        ldx dhi
        sec
f3:     lda SQ1L,x
g3:     sbc SQ2L,x
        tay
f4:     lda SQ1H,x
g4:     sbc SQ2H,x
        sta out+1
        tya
        clc
        adc t1
        sta out
        bcc :+
        inc out+1
:       rts
.endproc
.endmacro

        MULR mul_xp, dxl, dxh, sx       ; (256 - fx) * dx
        MULR mul_xm, dxl, dxh, sx       ; fx * dx
        MULR mul_yp, dyl, dyh, sy       ; (256 - fy) * dy
        MULR mul_ym, dyl, dyh, sy       ; fy * dy

.macro SETF name                ; A = f
        sta name::f1+1
        sta name::f2+1
        sta name::f3+1
        sta name::f4+1
        eor #$FF
        sta name::g1+1
        sta name::g2+1
        sta name::g3+1
        sta name::g4+1
.endmacro

; ---------------------------------------------------------------------------
; The rays: one a column, into BUF and ATTRROW.
render:
        lda posx                ; fractions of 0 would need f = 256
        bne :+
        inc posx
:       lda posy
        bne :+
        inc posy
:       lda posx+1
        sta mx0
        lda posy+1              ; MAP + y * 32
        lsr a
        lsr a
        lsr a
        clc
        adc #>MAP
        sta rowp0+1
        lda posy+1
        and #7
        asl a
        asl a
        asl a
        asl a
        asl a
        sta rowp0
        lda posx
        SETF mul_xm
        lda posx
        eor #$FF
        clc
        adc #1
        SETF mul_xp
        lda posy
        SETF mul_ym
        lda posy
        eor #$FF
        clc
        adc #1
        SETF mul_yp
        lda #$FF
        sta lidl
        sta lidh
        sta lside
        lda #0
        sta col

colloop:
        ldx col
        clc
        lda ang
        adc COLL,x
        sta al
        lda ang+1
        adc COLH,x
        and #7
        sta ah
        clc                     ; the four delta tables follow each other
        adc #>DXL
        sta op1+2
        adc #8
        sta op2+2
        adc #8
        sta op3+2
        adc #8
        sta op4+2
        ldy al
op1:    lda DXL,y
        sta dxl
op2:    lda DXH,y
        sta dxh
op3:    lda DYL,y
        sta dyl
op4:    lda DYH,y
        sta dyh
        lda ah
        cmp #4
        bcs @q23
        cmp #2
        bcs @q1
        jmp quad0
@q1:    jmp quad1
@q23:   cmp #6
        bcs @q3
        jmp quad2
@q3:    jmp quad3

; DDA through the map, one copy for each quadrant
.macro QUAD name, xplus, yplus
.proc name
    .if xplus
        jsr mul_xp
    .else
        jsr mul_xm
    .endif
    .if yplus
        jsr mul_yp
    .else
        jsr mul_ym
    .endif
        lda rowp0
        sta rowp
        lda rowp0+1
        sta rowp+1
        ldy mx0
loop:   lda sx+1
        cmp sy+1
        bcc stepx
        bne stepy
        lda sx
        cmp sy
        bcs stepy
stepx:                          ; C = 0
    .if xplus
        iny
    .else
        dey
    .endif
        lda (rowp),y
        bne hitx
        lda sx
        adc dxl
        sta sx
        lda sx+1
        adc dxh
        sta sx+1
        jmp loop
hitx:   lda sx
        sta dist
        lda sx+1
        sta dist+1
        ldx #0
        jmp hit
stepy:                          ; C = 1
        lda rowp
    .if yplus
        adc #31
        sta rowp
        bcc :+
        inc rowp+1
:
    .else
        sbc #32
        sta rowp
        bcs :+
        dec rowp+1
:
    .endif
        lda (rowp),y
        bne hity
        clc
        lda sy
        adc dyl
        sta sy
        lda sy+1
        adc dyh
        sta sy+1
        jmp loop
hity:   lda sy
        sta dist
        lda sy+1
        sta dist+1
        ldx #1
        jmp hit
.endproc
.endmacro

        QUAD quad0, 1, 1
        QUAD quad1, 0, 1
        QUAD quad2, 0, 0
        QUAD quad3, 1, 0

; X = side, Y = map column, rowp = map row, dist = distance along the ray
hit:    stx side
        lda (rowp),y
        sta cell
        tya
        ora rowp
        sta idl
        lda rowp+1
        sta idh
        lda dist+1              ; RECIP[dist >> 2]
        lsr a
        ror dist
        lsr a
        ror dist
        cmp #16
        bcc :+
        lda #$FF
        sta dist
        lda #15
        clc
:       adc #>RECIP
        sta rp+1
        ldy dist
        lda (rp),y              ; half-height along the ray
        tay
        ldx col
        lda CPL,x               ; ... seen from the screen (no fisheye)
        sta cp
        lda CPH,x
        sta cp+1
        lda (cp),y
        sta hh
        sta ZBUF,x
        lda cell                ; colour and dither for type, side, height
        asl a
        ora side
        adc #>SHADE
        sta sp+1
        ldy hh
        lda (sp),y
        sta ATTRROW,x
        tya
        ora #$80
        tay
        lda (sp),y
        sta base
        lda hh                  ; a seam where a new block starts
        cmp #SEAMMIN
        bcc @noseam
        lda idl
        cmp lidl
        bne @seam
        lda idh
        cmp lidh
        bne @seam
        lda side
        cmp lside
        beq @noseam
@seam:  lda base
        ora #$10
        sta base
@noseam:
        lda idl
        sta lidl
        lda idh
        sta lidh
        lda side
        sta lside

; The column. Rows r and 19-r mirror each other across the horizon: blank
; pairs outside, then the edge characters, then full pairs in the middle.
; Each part jumps into a run of unrolled stores.
        lda hh
        and #7
        sta kpart
        lda hh
        lsr a
        lsr a
        lsr a
        sta nfull
        ldy kpart
        beq :+
        clc
        adc #1                  ; rows the wall takes on each side
:       eor #$FF
        sec
        adc #10                 ; blank pairs = 10 - that
        tay
        lda BLL,y
        sta bjump+1
        lda BLH,y
        sta bjump+2
        lda base
bjump:  jmp bl0

        .repeat 10, i
        .ident(.sprintf("bl%d", 10-i)):
        sta BUF + (9-i)*VW,x
        sta BUF + (10+i)*VW,x
        .endrepeat
bl0:    lda kpart
        bne :+
        jmp edone
:       ldy nfull
        lda EDL,y
        sta ejump+1
        lda EDH,y
        sta ejump+2
        lda base
        ora kpart
ejump:  jmp ed0

        .repeat 10, n
        .ident(.sprintf("ed%d", n)):
        sta BUF + (9-n)*VW,x
        ora #8
        sta BUF + (10+n)*VW,x
        jmp edone
        .endrepeat

edone:  ldy nfull
        lda FLL,y
        sta fjump+1
        lda FLH,y
        sta fjump+2
        lda base
        ora #8
fjump:  jmp fl0

        .repeat 10, i
        .ident(.sprintf("fl%d", 10-i)):
        sta BUF + i*VW,x
        sta BUF + (19-i)*VW,x
        .endrepeat
fl0:    inc col
        lda col
        cmp #VW
        beq @done
        jmp colloop
@done:  rts

BLL:    .repeat 11, b
        .byte <.ident(.sprintf("bl%d", b))
        .endrepeat
BLH:    .repeat 11, b
        .byte >.ident(.sprintf("bl%d", b))
        .endrepeat
FLL:    .repeat 11, b
        .byte <.ident(.sprintf("fl%d", b))
        .endrepeat
FLH:    .repeat 11, b
        .byte >.ident(.sprintf("fl%d", b))
        .endrepeat
EDL:    .repeat 10, n
        .byte <.ident(.sprintf("ed%d", n))
        .endrepeat
EDH:    .repeat 10, n
        .byte >.ident(.sprintf("ed%d", n))
        .endrepeat

; ---------------------------------------------------------------------------
; Sprites. Every object is turned into the view's frame:
;   depth = (dx cos + dy sin) / 128, lat = (dy cos - dx sin) / 128
; (dx, dy from the player, 8.8 cells; cos and sin x127). Its size comes from
; the walls' table (a wall at that depth is RECIP[depth/4] lines high), its
; column from lat. The visible ones are drawn far to near into BUF, column
; by column where they are nearer than the wall; their colours go to ATTRO.
sprites:
        lda ang+1               ; cos and sin of the view angle
        clc
        adc #>COS8
        sta cp+1
        lda #0
        sta cp
        ldy ang
        lda (cp),y
        sta cosa
        lda ang+1
        sec
        sbc #2
        and #7
        clc
        adc #>COS8
        sta cp+1
        lda (cp),y
        sta sina
        eor #$FF
        clc
        adc #1
        sta nsina
        lda #0
        sta nvis
        ldx #0
objloop:
        stx oi
        lda OBJT,x
        bne :+
        jmp objnext
:       sec                     ; dx, dy; nothing beyond 16 cells
        lda OBJXL,x
        sbc posx
        sta mdx
        lda OBJXH,x
        sbc posx+1
        sta mdx+1
        clc
        adc #$10
        cmp #$20
        bcc :+
        jmp objnext
:       sec
        lda OBJYL,x
        sbc posy
        sta mdy
        lda OBJYH,x
        sbc posy+1
        sta mdy+1
        clc
        adc #$10
        cmp #$20
        bcc :+
        jmp objnext
:       lda cosa                ; depth
        ldx #mdx
        jsr smulzp
        jsr p2acc
        lda sina
        ldx #mdy
        jsr smulzp
        jsr addacc
        lda acc+1
        sta depth
        lda acc+2
        sta depth+1
        lda cosa                ; lat
        ldx #mdy
        jsr smulzp
        jsr p2acc
        lda nsina
        ldx #mdx
        jsr smulzp
        jsr addacc
        lda acc+1
        sta lat
        lda acc+2
        sta lat+1
        lda depth+1             ; too near, or behind
        bmi @skip
        bne :+
        lda depth
        cmp #64
        bcc @skip
:       lda depth+1             ; half-height = RECIP[depth / 4]
        sta t1
        lda depth
        lsr t1
        ror a
        lsr t1
        ror a
        tay
        lda t1
        clc
        adc #>RECIP
        sta rp+1
        lda (rp),y
        sta shs
        tax
        lda SIZEIDX,x
        cmp #255
        beq @skip
        ldx oi                  ; the type's pictures
        ldy OBJT,x
        dey
        beq :+
        clc
        adc #NSIZES
:       sta kk
        lda lat                 ; column offset = (|lat| hs / 256) * 138 / 256
        sta m16
        lda lat+1
        sta m16+1
        bpl :+
        sec
        lda #0
        sbc m16
        sta m16
        lda #0
        sbc m16+1
        sta m16+1
:       lda shs
        sta m8
        jsr umul16x8
        lda p24+2
        bne @skip
        lda #138
        ldx p24+1
        jsr mul8                ; A = offset
        sta t1
        ldx nvis
        lda lat+1
        bmi @left
        clc
        lda #40
        adc t1
        sta VCXL,x
        lda #0
        adc #0
        sta VCXH,x
        jmp @keep
@skip:  jmp objnext
@left:  sec
        lda #40
        sbc t1
        sta VCXL,x
        lda #0
        sbc #0
        sta VCXH,x
@keep:  lda depth
        sta VDL,x
        lda depth+1
        sta VDH,x
        lda shs
        sta VHS,x
        lda kk
        sta VK,x
        lda oi
        sta VOB,x
        txa
        sta VORD,x
        inc nvis
objnext:
        ldx oi
        inx
        cpx #MAXOBJ
        beq :+
        jmp objloop
:
        ; far to near: insertion sort of VORD by depth, largest first
        lda #1
        sta sorti
@outer: lda sorti
        cmp nvis
        bcs @sorted
        sta t1                  ; j = i
@sift:  ldx t1
        beq @inext
        ldy VORD,x              ; this one
        lda VORD-1,x            ; the one before
        tax
        lda VDL,x               ; before nearer than this? then swap
        cmp VDL,y
        lda VDH,x
        sbc VDH,y
        bcs @inext
        ldx t1
        lda VORD-1,x
        pha
        tya
        sta VORD-1,x
        pla
        sta VORD,x
        dec t1
        jmp @sift
@inext: inc sorti
        jmp @outer
@sorted:
        ldx #0
@draw:  cpx nvis
        bcs @done
        stx sortn
        lda VORD,x
        tax
        jsr drawspr
        ldx sortn
        inx
        jmp @draw
@done:  rts

; acc = p24, acc += p24
p2acc:  lda p24
        sta acc
        lda p24+1
        sta acc+1
        lda p24+2
        sta acc+2
        rts
addacc: clc                     ; and then acc >> 7: acc+1, acc+2 hold it
        lda acc
        adc p24
        sta acc
        lda acc+1
        adc p24+1
        sta acc+1
        lda acc+2
        adc p24+2
        sta acc+2
        asl acc
        rol acc+1
        rol acc+2
        rts

; p24 = (signed 16 at zero page X) * (signed 8 in A)
smulzp: sta m8
        lda 0,x
        sta m16
        lda 1,x
        sta m16+1
        eor m8
        sta sgn
        lda m16+1
        bpl :+
        sec
        lda #0
        sbc m16
        sta m16
        lda #0
        sbc m16+1
        sta m16+1
:       lda m8
        bpl :+
        eor #$FF
        clc
        adc #1
        sta m8
:       jsr umul16x8
        bit sgn
        bpl :+
        sec
        lda #0
        sbc p24
        sta p24
        lda #0
        sbc p24+1
        sta p24+1
        lda #0
        sbc p24+2
        sta p24+2
:       rts

; p24 = m16 * m8 (unsigned)
umul16x8:
        lda m8
        ldx m16
        jsr mul8
        sty p24
        sta p24+1
        lda m8
        ldx m16+1
        jsr mul8
        sta p24+2
        tya
        clc
        adc p24+1
        sta p24+1
        bcc :+
        inc p24+2
:       rts

; A * X (unsigned) -> A = high byte, Y = low byte
mul8:   sta @m1+1
        sta @m3+1
        eor #$FF
        sta @m2+1
        sta @m4+1
        sec
@m1:    lda SQ1L,x
@m2:    sbc SQ2L,x
        tay
@m3:    lda SQ1H,x
@m4:    sbc SQ2H,x
        rts

; Draw visible object X: column by column, where nearer than the wall
drawspr:
        ldy VK,x
        lda SPW,y
        sta sw
        lda SPH,y
        sta sh
        lda SPCL,y
        sta spp
        lda SPCH,y
        sta spp+1
        lda SPAL,y
        sta sqp
        lda SPAH,y
        sta sqp+1
        lda VHS,x
        sta shs
        lda sw                  ; first column = centre - w/2
        lsr a
        sta t1
        sec
        lda VCXL,x
        sbc t1
        sta scol
        lda VCXH,x
        sbc #0
        sta scol+1
        lda sh                  ; first row = 10 - h/2
        lsr a
        sta t1
        lda #VH/2
        sec
        sbc t1
        sta srow
; draw the picture at spp/sqp, sw x sh cells, from column scol (16 bits)
; and row srow, where nearer than the wall (shs = 255: everywhere)
drawimg:
        lda sw
        sta scnt
        ldy srow                ; enter the unrolled rows at that row...
        lda SBL,y
        sta @sbj+1
        lda SBH,y
        sta @sbj+2
        tya                     ; ... and stop h rows later (an RTS there)
        clc
        adc sh
        tay
        lda SBL,y
        sta stopp
        lda SBH,y
        sta stopp+1
        ldy #0
        lda (stopp),y
        sta stopop
        lda #$60
        sta (stopp),y
        lda #255
        sta cmin
        lda #0
        sta cmax
@col:   lda scol+1
        bne @skipc
        ldx scol
        cpx #VW
        bcs @skipc
        lda ZBUF,x
        cmp shs
        bcs @skipc
        ldy #0
@sbj:   jsr sb0
        cpx cmin
        bcs :+
        stx cmin
:       cpx cmax
        bcc @skipc
        stx cmax
@skipc: clc
        lda spp
        adc sh
        sta spp
        bcc :+
        inc spp+1
:       clc
        lda sqp
        adc sh
        sta sqp
        bcc :+
        inc sqp+1
:       inc scol
        bne :+
        inc scol+1
:       dec scnt
        bne @col
        ldy #0                  ; the stop goes back
        lda stopop
        sta (stopp),y
        lda cmax                ; the rows' attribute spans
        cmp cmin
        bcc @none
        ldx srow
        ldy sh
@r:     lda cmin
        cmp OMIN,x
        bcs :+
        sta OMIN,x
:       lda cmax
        cmp OMAX,x
        bcc :+
        sta OMAX,x
:       inx
        dey
        bne @r
@none:  rts

; one block per row: Y = the sprite's row, X = the screen column
        .repeat VH, r
        .ident(.sprintf("sb%d", r)):
        lda (spp),y
        beq :+
        sta BUF + r*VW,x
        lda (sqp),y
        sta ATTRO + r*VW,x
:       iny
        .endrepeat
sb20:   rts
SBL:    .repeat VH+1, r
        .byte <.ident(.sprintf("sb%d", r))
        .endrepeat
SBH:    .repeat VH+1, r
        .byte >.ident(.sprintf("sb%d", r))
        .endrepeat

; The sprite attributes go over the copied rows: each row's span, the
; walls' attribute where no sprite is; ATTRO is cleared on the way.
overlays:
        ldx #0
@row:   lda OMAX,x
        cmp OMIN,x
        bcs :+
        jmp @nextr
:       stx orow
        ldy draw                ; VDC address
        clc
        lda ATRL,y
        adc ROW80L,x
        sta va
        lda ATRH,y
        adc ROW80H,x
        sta va+1
        clc
        lda va
        adc OMIN,x
        sta va
        bcc :+
        inc va+1
:       clc                     ; ATTRO row
        lda #<ATTRO
        adc ROW80L,x
        sta op
        lda #>ATTRO
        adc ROW80H,x
        sta op+1
        jsr vaddr
        ldx orow
        ldy OMIN,x
@c:     lda (op),y
        bne :+
        lda ATTRROW,y
:       jsr vput
        lda #0
        sta (op),y
        tya
        ldx orow
        cmp OMAX,x
        iny
        bcc @c
        lda #255
        sta OMIN,x
        lda #0
        sta OMAX,x
@nextr: inx
        cpx #VH
        beq :+
        jmp @row
:       rts
ROW80L: .repeat VH, r
        .byte <(r*VW)
        .endrepeat
ROW80H: .repeat VH, r
        .byte >(r*VW)
        .endrepeat

; ---------------------------------------------------------------------------
; The frame to screen 'draw': 1600 screen codes, one attribute row that the
; VDC copies down the other 19 rows itself, the HUD numbers.
xfer:
        ldx draw
        lda SCRL,x
        sta va
        lda SCRH,x
        sta va+1
        jsr vaddr
:       lda $DD0F               ; still on show? (see flip)
        lsr a
        bcs :-
        lda xmode
        bne :+
        jmp xruns
:       cmp #1
        bne :+
        jmp xpoll
:
        .repeat 6, p            ; no polling: as fast as the CPU goes
        .scope
        ldx #0
loop:   lda BUF + p*256,x
        sta VDC_D
        inx
        bne loop
        .endscope
        .endrepeat
        ldx #0
@tail0: lda BUF + 6*256,x
        sta VDC_D
        inx
        cpx #<(VW*VH - 6*256)
        bne @tail0
        jmp xattr
; Polling the VDC, and in runs: three or more equal codes in a row are one
; VDC block fill (the code, then how many more), the rest single writes.
; The view is contiguous in VDC memory, so the address just runs on.
xruns:  lda #<BUF
        sta rb
        lda #>BUF
        sta rb+1
        lda #VH
        sta rows
xrow:   lda rb                  ; this row's address into the code
        sta r1+1
        sta r4+1
        lda rb+1
        sta r1+2
        sta r4+2
        clc
        lda rb
        adc #1
        sta r2+1
        lda rb+1
        adc #0
        sta r2+2
        clc
        lda rb
        adc #2
        sta r3+1
        lda rb+1
        adc #0
        sta r3+2
        ldx #0
xnext:
r1:     lda BUF,x
        cpx #VW-2
        bcs xsingle             ; fewer than three left in the row
r2:     cmp BUF+1,x
        bne xsingle
r3:     cmp BUF+2,x
        bne xsingle
        sta cur                 ; a run: the first code...
:       bit VDC_A
        bpl :-
        sta VDC_D
        ldy #0
xcount: inx                     ; ... how many more...
        cpx #VW
        beq xfill
r4:     lda BUF,x
        cmp cur
        bne xfill
        iny
        bne xcount
xfill:  lda #30                 ; ... and the VDC writes them
        sta VDC_A
:       bit VDC_A
        bpl :-
        sty VDC_D
        lda #31
        sta VDC_A
        cpx #VW
        bne xnext
        beq xrowend
xsingle:
:       bit VDC_A
        bpl :-
        sta VDC_D
        inx
        cpx #VW
        bne xnext
xrowend:
        clc
        lda rb
        adc #VW
        sta rb
        bcc :+
        inc rb+1
:       dec rows
        beq xattr
        jmp xrow

xpoll:  .repeat 6, p            ; polling the VDC before every byte
        .scope
        ldx #0
loop:   lda BUF + p*256,x
wait:   bit VDC_A
        bpl wait
        sta VDC_D
        inx
        bne loop
        .endscope
        .endrepeat
        ldx #0
:       lda BUF + 6*256,x
:       bit VDC_A
        bpl :-
        sta VDC_D
        inx
        cpx #<(VW*VH - 6*256)
        bne :--

xattr:  jsr readt
        sta tA+1
        stx tA
        ldx draw
        lda ATRL,x
        sta va
        lda ATRH,x
        sta va+1
        jsr vaddr
        ldx #0
@arow:  lda ATTRROW,x
@w2:    bit VDC_A
        bpl @w2
        sta VDC_D
        inx
        cpx #VW
        bne @arow
        ldx #24                 ; block copy, the source one row behind
        jsr vdcr
        ora #$80
        jsr vdcw
        ldx #32
        lda va+1
        jsr vdcw
        ldx #33
        lda va
        jsr vdcw
        ldx #30
        .repeat 5
        lda #255
        jsr vdcw
        .endrepeat
        lda #<(VW*(VH-1) - 5*255)
        jsr vdcw
        ldx #24
        jsr vdcr
        and #$7F
        jsr vdcw
        jsr overlays
        jsr readt               ; the VDC time ends here (the HUD aside)
        sta t0+1
        stx t0
        sec
        lda tm
        sbc t0
        sta vdcus
        lda tm+1
        sbc t0+1
        sta vdcus+1

        lda #HUD_FPS            ; the HUD numbers and the F1 mode
        ldy #0
        ldx #2
        jsr hudfield
        lda #HUD_RAY
        ldy #2
        ldx #5
        jsr hudfield
        lda #HUD_VDC
        ldy #7
        ldx #5
        jsr hudfield
        lda #HUD_MODE
        ldy #12
        ldx #6
        jsr hudfield
        lda #HUD_HP
        ldy #18
        ldx #3
        jsr hudfield
        lda #HUD_AMMO
        ldy #21
        ldx #3
        jsr hudfield
        lda #HUD_LEFT
        ldy #24
        ldx #2
        jmp hudfield

; X bytes from HUDNUM+Y to the HUD (offset A, first 256 cells) of 'draw'
hudfield:
        stx t1
        pha
        jsr hudbase
        pla
        clc
        adc va
        sta va
        bcc :+
        inc va+1
:       jsr vaddr               ; keeps Y
@l:     lda HUDNUM,y
        jsr vput
        iny
        dec t1
        bne @l
        rts

; Show screen 'draw' and draw into the other. The VDC takes the new start
; addresses at the top of its next frame; they are written outside the
; vertical blank, so that can't happen between the registers. The old
; screen may still be on show for up to one VDC frame: CIA 2 timer B counts
; that frame (20.5 ms, one-shot), and xfer waits for it.
flip:
:       lda VDC_A
        and #$20
        bne :-
        lda draw
        jsr show
        lda #<20500
        sta $DD06
        lda #>20500
        sta $DD07
        lda #$19                ; one-shot, load, start
        sta $DD0F
        lda draw
        eor #1
        sta draw
        rts

; once a second: the numbers for the HUD
hudnums:
        lda fps
        sta num
        lda #0
        sta num+1
        jsr todec
        lda DIGITS+3
        ora #$80
        sta HUDNUM+0
        lda DIGITS+4
        ora #$80
        sta HUDNUM+1
        lda rayus
        sta num
        lda rayus+1
        sta num+1
        jsr todec
        ldx #4
:       lda DIGITS,x
        ora #$80
        sta HUDNUM+2,x
        dex
        bpl :-
        lda vdcus
        sta num
        lda vdcus+1
        sta num+1
        jsr todec
        ldx #4
:       lda DIGITS,x
        ora #$80
        sta HUDNUM+7,x
        dex
        bpl :-
        rts

; the F1 mode as text, into the HUD
modetxt:
        lda xmode
        asl a
        sta t1
        asl a
        adc t1                  ; mode * 6
        tax
        ldy #0
:       lda MODETXT,x
        ora #$80
        sta HUDNUM+12,y
        inx
        iny
        cpy #6
        bne :-
        rts
MODETXT: .byte 18, 21, 14, 19, 32, 32   ; "RUNS  "
        .byte 23, 1, 9, 20, 32, 32      ; "WAIT  "
        .byte 14, 15, 23, 1, 9, 20      ; "NOWAIT"

; num -> DIGITS (five screen codes)
todec:  ldx #0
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
        sta DIGITS,x
        inx
        cpx #4
        bne @next
        lda num
        ora #$30
        sta DIGITS+4
        rts
powl:   .byte <10000, <1000, <100, <10
powh:   .byte >10000, >1000, >100, >10


; ---------------------------------------------------------------------------
; The game

newgame:
        lda #<START_X
        sta posx
        lda #>START_X
        sta posx+1
        lda #<START_Y
        sta posy
        lda #>START_Y
        sta posy+1
        lda #<START_A
        sta ang
        lda #>START_A
        sta ang+1
        lda #100
        sta health
        lda #50
        sta ammo
        lda #NDRONES
        sta left
        lda #0
        sta state
        sta cool
        sta flash
        sta hurt
        ldx #MAXOBJ-1
:       lda OBJXL0,x
        sta OBJXL,x
        lda OBJXH0,x
        sta OBJXH,x
        lda OBJYL0,x
        sta OBJYL,x
        lda OBJYH0,x
        sta OBJYH,x
        lda OBJT0,x
        sta OBJT,x
        lda OBJHP0,x
        sta OBJHP,x
        lda #0
        sta OBJAW,x
        txa                     ; drones fire at different times
        asl a
        asl a
        asl a
        adc #20
        sta OBJTM,x
        dex
        bpl :-
        lda #0
        jmp message

; dead or clear: wait for SPACE (or fire) to be let go, then pressed
restart:
        lda act
        and #$40
        tax
        beq :+
        cmp lastspc
        beq :+
        stx lastspc
        jmp newgame
:       stx lastspc
        rts

; message A (0 none) on the bottom HUD row of both screens
message:
        tax
        lda draw
        pha
        lda #<MSGS
        sta src
        lda #>MSGS
        sta src+1
:       cpx #0                  ; MSGS + A * 76
        beq :+
        clc
        lda src
        adc #76
        sta src
        bcc *+4
        inc src+1
        dex
        jmp :-
:       lda src
        pha
        lda src+1
        pha
        lda #0
        sta draw
        jsr msgone
        pla
        sta src+1
        pla
        sta src
        lda #1
        sta draw
        jsr msgone
        pla
        sta draw
        rts
msgone: jsr hudbase
        clc
        lda va
        adc #<HUD_MSG
        sta va
        lda va+1
        adc #>HUD_MSG
        sta va+1
        SETW vl, 76
        jmp vcopyin

; the numbers of the game into HUDNUM
gamenums:
        lda health
        ldy #18
        jsr num3
        lda ammo
        ldy #21
        jsr num3
        lda left
        sta num
        lda #0
        sta num+1
        jsr todec
        lda DIGITS+3
        ora #$80
        sta HUDNUM+24
        lda DIGITS+4
        ora #$80
        sta HUDNUM+25
        rts
num3:   sta num
        lda #0
        sta num+1
        sty t1
        jsr todec
        ldy t1
        lda DIGITS+2
        ora #$80
        sta HUDNUM,y
        lda DIGITS+3
        ora #$80
        sta HUDNUM+1,y
        lda DIGITS+4
        ora #$80
        sta HUDNUM+2,y
        rts

; random byte (8-bit Galois LFSR)
random: lda rnd
        lsr a
        bcc :+
        eor #$B8
:       sta rnd
        rts

; Fire: the nearest visible object across the middle column, nearer than
; the wall there, takes the hit
shoot:  lda cool
        beq :+
        dec cool
:       lda flash
        beq :+
        dec flash
:       lda act
        and #$40
        bne :+
        rts
:       lda cool
        ora ammo                ; ammo 0 ... see below
        lda cool
        beq :+
        rts
:       lda ammo
        bne :+
        rts
:       dec ammo
        lda #5
        sta cool
        lda #2
        sta flash
        jsr snd_shot
        ldx nvis
@h:     dex
        bmi @no
        stx sortn
        ldy VORD,x
        lda VHS,y               ; behind the wall in the middle?
        cmp ZBUF+VW/2
        bcc @nx
        beq @nx
        ldx VK,y                ; 40 - first column, between 0 and w-1?
        lda SPW,x
        sta sw
        lsr a
        sta t1
        sec
        lda VCXL,y
        sbc t1
        sta scol
        lda VCXH,y
        sbc #0
        sta scol+1
        sec
        lda #VW/2
        sbc scol
        tax
        lda #0
        sbc scol+1
        bne @nx
        cpx sw
        bcs @nx
        ldx VOB,y               ; a hit
        lda OBJT,x
        cmp #1
        bne @no
        dec OBJHP,x
        bne @no
        lda #2                  ; boom
        sta OBJT,x
        lda #BOOM_TIME
        sta OBJTM,x
        dec left
        jsr snd_boom
        lda left
        bne @no
        lda #2
        sta state
        lda #$40
        sta lastspc
        jmp message
@nx:    ldx sortn
        jmp @h
@no:    rts

drawweapon:
        ldx #0
        lda flash
        beq :+
        ldx #1
:       lda WPCL,x
        sta spp
        lda WPCH,x
        sta spp+1
        lda WPAL,x
        sta sqp
        lda WPAH,x
        sta sqp+1
        lda #WPW
        sta sw
        lda #WPH
        sta sh
        lda #VW/2 - WPW/2
        sta scol
        lda #0
        sta scol+1
        lda #VH - WPH
        sta srow
        lda #255
        sta shs
        jmp drawimg
WPCL:   .byte <WPC0, <WPC1
WPCH:   .byte >WPC0, >WPC1
WPAL:   .byte <WPA0, <WPA1
WPAH:   .byte >WPA0, >WPA1

; Objects: explosions burn out; drones wake up near the player, come at
; him and fire now and then
objupd:
        ldx #MAXOBJ-1
@o:     stx aio
        lda OBJT,x
        cmp #2
        bne @drone
        dec OBJTM,x
        bne @next
        lda #0
        sta OBJT,x
        jmp @next
@drone: cmp #1
        bne @next
        jsr droneai
@next:  ldx aio
        dex
        bpl @o
        rts

DSPEED = 10                     ; 1/256 cells a frame
DRAD   = 72                     ; the drone's radius, 1/256 cells

droneai:
        sec                     ; player - drone
        lda posx
        sbc OBJXL,x
        sta adx
        lda posx+1
        sbc OBJXH,x
        sta adx+1
        sec
        lda posy
        sbc OBJYL,x
        sta ady
        lda posy+1
        sbc OBJYH,x
        sta ady+1
        lda adx+1               ; |dx| and |dy| in whole cells
        bpl :+
        eor #$FF
:       sta t1
        lda ady+1
        bpl :+
        eor #$FF
:       cmp t1                  ; t1 = the larger (Chebyshev distance)
        bcc :+
        sta t1
:       lda OBJAW,x
        bne @awake
        lda t1                  ; wakes up within 6 cells
        cmp #6
        bcc :+
        rts
:       lda #1
        sta OBJAW,x
@awake: lda t1
        bne :+
        jmp @near               ; within a cell: stay, fire
:
        lda adx                 ; x: one step towards the player,
        ldy adx+1               ; unless already in line
        jsr deadzone
        bcc @y
        lda adx+1
        bmi @xm
        clc
        lda OBJXL,x
        adc #DSPEED
        sta nx
        lda OBJXH,x
        adc #0
        sta nx+1
        clc                     ; the edge of the drone ahead
        lda nx
        adc #DRAD
        lda nx+1
        adc #0
        jmp @xt
@xm:    sec
        lda OBJXL,x
        sbc #DSPEED
        sta nx
        lda OBJXH,x
        sbc #0
        sta nx+1
        sec
        lda nx
        sbc #DRAD
        lda nx+1
        sbc #0
@xt:    ldy OBJYH,x
        tax
        jsr solid
        ldx aio
        cmp #0
        bne @y
        lda nx
        sta OBJXL,x
        lda nx+1
        sta OBJXH,x
@y:     lda ady
        ldy ady+1
        jsr deadzone
        bcs :+
        jmp @near
:       lda ady+1
        bmi @ym
        clc
        lda OBJYL,x
        adc #DSPEED
        sta nx
        lda OBJYH,x
        adc #0
        sta nx+1
        clc
        lda nx
        adc #DRAD
        lda nx+1
        adc #0
        jmp @yt
@ym:    sec
        lda OBJYL,x
        sbc #DSPEED
        sta nx
        lda OBJYH,x
        sbc #0
        sta nx+1
        sec
        lda nx
        sbc #DRAD
        lda nx+1
        sbc #0
@yt:    tay
        lda OBJXH,x
        tax
        jsr solid
        ldx aio
        cmp #0
        bne @near
        lda nx
        sta OBJYL,x
        lda nx+1
        sta OBJYH,x
@near:  dec OBJTM,x             ; time to fire?
        bne @done
        jsr random
        and #31
        adc #25
        sta OBJTM,x
        lda t1                  ; out of range beyond 6 cells
        cmp #6
        bcs @done
        jsr snd_zap
        jsr random              ; it hits more often up close
        and #7
        cmp t1
        bcc @done
        jsr random
        and #7
        clc
        adc #4                  ; 4-11 damage
        jmp damage
@done:  rts

; C = 1 if the 16-bit value Y:A is 32 or more away from 0
deadzone:
        cpy #0
        beq @pos
        cpy #$FF
        bne @far
        cmp #$E1                ; -31..-1: near
        bcs @near
@far:   sec
        rts
@pos:   cmp #32
        rts
@near:  clc
        rts

damage: sta t1
        lda #3
        sta hurt
        jsr snd_hurt
        lda health
        sec
        sbc t1
        bcs :+
        lda #0
:       sta health
        bne :+
        lda #1
        sta state
        lda #$40
        sta lastspc
        lda #1
        jmp message
:       rts

; the VDC background goes red while the player is hurt
hurtfx: ldx #26
        lda hurt
        beq :+
        dec hurt
        lda #8                  ; dark red
        jmp vdcw
:       lda flash               ; a dark grey flash when the gun fires
        beq :+
        lda #1
:       jmp vdcw

; Sound: one voice each. A sound starts with the gate on; the next frame
; lets it go (the envelope decays by itself).
snd_shot:
        ldx #0
        lda #$28
        ldy #$81                ; noise
        jmp sndgo
snd_boom:
        ldx #7
        lda #$06
        ldy #$81
        jmp sndgo
snd_zap:
        ldx #14
        lda #$40
        ldy #$21                ; sawtooth
        jmp sndgo
snd_hurt:
        ldx #14
        lda #$08
        ldy #$41                ; pulse
        jmp sndgo
; voice at X (0, 7, 14): frequency high byte A, control Y
sndgo:  sta $D401,x
        lda #0
        sta $D400,x
        sta $D402,x
        lda #$08
        sta $D403,x             ; pulse width 50%
        lda #$0A                ; attack 0, decay 10
        sta $D405,x
        lda #$00
        sta $D406,x
        tya
        and #$FE                ; gate off first, so the envelope restarts
        sta $D404,x
        sta SNDCTL+1,x
        tya
        sta $D404,x
        lda #$80                ; release it next frame
        sta SNDCTL,x
        rts
sndtick:
        ldx #0
:       lda SNDCTL,x
        bpl :+
        and #$7F
        sta SNDCTL,x
        lda SNDCTL+1,x          ; SID registers are write-only: our copy
        sta $D404,x
:       txa
        clc
        adc #7
        tax
        cpx #21
        bcc :--
        rts

; ---------------------------------------------------------------------------
; Joystick in port 2, W/S/A/D/Q/E, F1, and the agent byte
input:
        lda AGENT
        bpl @keys
        jsr joyact              ; tests: only the agent byte counts
        jmp @spc
@keys:  lda #$FF
        sta $DC00
        lda $DC00
        eor #$FF
        ora AGENT
        jsr joyact
        lda #%11111110          ; row 0: F1 (bit 4)
        jsr krow
        sta k0
        lda #%11111101          ; row 1: W A S E
        jsr krow
        sta k1
        lda #%11111011          ; row 2: D
        jsr krow
        sta k2
        lda #%01111111          ; row 7: Q, SPACE
        jsr krow
        sta k7
        and #$10
        beq :+
        lda #$40
        jsr setact
:
        lda #$FF
        sta $DC00
        lda k1
        and #$02                ; W
        beq :+
        lda #1
        jsr setact
:       lda k1
        and #$20                ; S
        beq :+
        lda #2
        jsr setact
:       lda k1
        and #$04                ; A
        beq :+
        lda #4
        jsr setact
:       lda k2
        and #$04                ; D
        beq :+
        lda #8
        jsr setact
:       lda k7
        and #$40                ; Q
        beq :+
        lda #$10
        jsr setact
:       lda k1
        and #$40                ; E
        beq :+
        lda #$20
        jsr setact
:       lda k0                  ; F1, on the press: wait for the VDC or not
        and #$10
        tax
        beq @nof1
        cmp lastf1
        beq @nof1
        ldy xmode
        iny
        cpy #3
        bcc :+
        ldy #0
:       sty xmode
        jsr modetxt
@nof1:  stx lastf1
@spc:   rts

setact: ora act
        sta act
        rts

; joystick bits (up 1, down 2, left 4, right 8, fire 16) -> act
joyact: tax
        and #$0F                ; up, down, left, right = fwd, back, turn l, turn r
        sta act
        txa
        and #$10
        beq :+
        lda #$40
        ora act
        sta act
:       rts

krow:   sta $DC00               ; A = keys down in that row (bits set)
        lda $DC01
        eor #$FF
        rts

move:
        lda act
        and #4
        beq :+
        sec
        lda ang
        sbc #TURN
        sta ang
        lda ang+1
        sbc #0
        and #7
        sta ang+1
:       lda act
        and #8
        beq :+
        clc
        lda ang
        adc #TURN
        sta ang
        lda ang+1
        adc #0
        and #7
        sta ang+1
:       lda ang+1               ; direction = angle >> 3
        sta t1
        lda ang
        lsr t1
        ror a
        lsr t1
        ror a
        lsr t1
        ror a
        tax
        lda MOVX,x
        sta mvx
        lda MOVY,x
        sta mvy
        lda act
        and #1
        beq :+
        lda mvx
        sta ddx
        lda mvy
        sta ddy
        jsr trymove
:       lda act
        and #2
        beq :+
        lda mvx
        jsr neg
        sta ddx
        lda mvy
        jsr neg
        sta ddy
        jsr trymove
:       lda act
        and #$10
        beq :+
        lda mvy                 ; strafe left: (sin, -cos)
        sta ddx
        lda mvx
        jsr neg
        sta ddy
        jsr trymove
:       lda act
        and #$20
        beq :+
        lda mvy                 ; strafe right: (-sin, cos)
        jsr neg
        sta ddx
        lda mvx
        sta ddy
        jsr trymove
:       rts

neg:    eor #$FF
        clc
        adc #1
        rts

; move by (ddx, ddy), each axis on its own, so the player slides along walls
trymove:
        lda ddx
        beq @y
        ldx #0                  ; nx = posx + ddx (sign-extended)
        ora #0
        bpl :+
        dex
:       clc
        adc posx
        sta nx
        txa
        adc posx+1
        sta nx+1
        lda ddx                 ; the edge of the player in that direction
        bmi @xneg
        clc
        lda nx
        adc #RADIUS
        lda nx+1
        adc #0
        jmp @xc
@xneg:  sec
        lda nx
        sbc #RADIUS
        lda nx+1
        sbc #0
@xc:    tax
        jsr rows2               ; Y = top row, t1 = bottom row
        jsr solid
        bne @y
        ldy t1
        jsr solid
        bne @y
        lda nx
        sta posx
        lda nx+1
        sta posx+1
@y:     lda ddy
        beq @done
        ldx #0
        ora #0
        bpl :+
        dex
:       clc
        adc posy
        sta nx
        txa
        adc posy+1
        sta nx+1
        lda ddy
        bmi @yneg
        clc
        lda nx
        adc #RADIUS
        lda nx+1
        adc #0
        jmp @yc
@yneg:  sec
        lda nx
        sbc #RADIUS
        lda nx+1
        sbc #0
@yc:    tay
        jsr cols2               ; X = left column, t1 = right column
        jsr solid
        bne @done
        ldx t1
        jsr solid
        bne @done
        lda nx
        sta posy
        lda nx+1
        sta posy+1
@done:  rts

rows2:  sec                     ; Y = (posy - R) >> 8, t1 = (posy + R) >> 8
        lda posy
        sbc #RADIUS
        lda posy+1
        sbc #0
        tay
        clc
        lda posy
        adc #RADIUS
        lda posy+1
        adc #0
        sta t1
        rts

cols2:  sec                     ; X = (posx - R) >> 8, t1 = (posx + R) >> 8
        lda posx
        sbc #RADIUS
        lda posx+1
        sbc #0
        tax
        clc
        lda posx
        adc #RADIUS
        lda posx+1
        adc #0
        sta t1
        rts

solid:  stx tp                  ; A = MAP[Y * 32 + X], Z set if open; X, Y kept
        sty digit
        tya
        lsr a
        lsr a
        lsr a
        clc
        adc #>MAP
        sta tp+1
        tya
        and #7
        asl a
        asl a
        asl a
        asl a
        asl a
        ora tp
        sta tp
        ldy #0
        lda (tp),y
        ldy digit
        cmp #0
        rts
