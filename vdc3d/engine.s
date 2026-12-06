; VDC3D - a raycaster on the Commodore 128's 80-column screen, at 2 MHz.
;
; The 3D view is 80x20 characters of the VDC's alternate character set. For
; every other column a ray finds a wall (the columns between get the mean of
; their neighbours, or a ray where those differ: see pair), and the column is
; drawn with characters
; that are empty, full, or a wall edge (1-7 lines filled), in four dither
; densities, each with a "seam" variant that marks where two blocks meet.
; Every character cell has its own colour (the VDC's attributes), so the
; walls are coloured and fade with distance.
;
; At 2 MHz the VIC-II can't read memory and the 40-column screen is blank;
; the VDC has its own memory and doesn't care.
;
; VDC memory, 16 KB (the stock C128), two screens:
;   $0000 screen 0       $0800 attributes 0
;   $1000 screen 1       $1800 attributes 1
;   $2000 main character set: the 256 mosaic characters (sprites, the gun)
;   $3000 alternate set: the 3D characters 0-127, the HUD font 128-192,
;         the floor's lines 193-208, the trim 224-255
; A frame is drawn into the screen that isn't shown, then shown from the
; next VDC frame on.
;
; C128 memory: the MMU shares the bottom 16 KB between the two RAM banks
; (zero page, stack, variables, all the code); from $4000 up each bank has
; its own copy of the tables (the same in both) and, at $E000, of the
; frame's buffers. In BLANK mode (F1) a frame is drawn in one bank while
; the one before goes to the VDC from the other, in the vertical blank
; only: see pump.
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
AGENTFL = $033D         ; 1-4 from outside: the floor 0-3 (as F3), then 0 again
PAL     = $1B00         ; the sprites' palette page: attribute -> colour
                        ; (gen.py: colour animation)
FLNS     = SQ2H + $200   ; the floor's lines along two rays, 64 bytes each:
                        ; heights below the horizon (a page of its own: the
                        ; DDA counts in the low byte of a store's address)
; Made at the start (tabinit), in the RAM both banks see; gen.py has the
; addresses:
;   FLDIST              the floor: a half-height for every distance from
;                       1 cell to FLTAB
;   SQ1L, SQ1H, SQ2L, SQ2H   quarter squares for the multiplications:
;                       SQ1[i] = i * i / 4, SQ2[i] = (i - 255)^2 / 4, 512 each

        .export posx, posy, ang, BUF, ATTRROW, ATTRO, ZBUF, frames, rayus, vdcus, fps, xmode, tA, tm, sprites, PAL
        .export newgame, drawweapon, health, ammo, left, state, OBJT, OBJXL, OBJXH, OBJYL, OBJYH, OBJHP
        .export tabinit, floormode, flmode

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
dist:   .res 2
ray:                    ; the ray just cast (RAYN bytes, kept together):
cell:   .res 1          ; the map's code of the wall,
idl:    .res 1          ; the wall cell hit (its map address),
idh:    .res 1
side:   .res 1          ; 0 = the ray crossed an x gridline, 1 = a y gridline
hh:     .res 1          ; wall half-height, scan lines (0..80)
fxs:    .res 1          ; the floor's lines it crossed, in FLNS: fxs..fbm-1
fye:    .res 1          ; those of the x family, fbm..fye-1 those of y,
lastx:  .res 1          ; and the last line of each family (0: none)
lasty:  .res 1
RAYN    = * - ray
lray:   .res 5          ; the ray on the left of a pair (from hh on)
lhh     = lray
lfxs    = lray + 1
lfye    = lray + 2
llastx  = lray + 3
llasty  = lray + 4
rray:   .res RAYN       ; ... and the one on the right, put aside
fbm:    .res 1          ; this ray's half of FLNS: 32 or 96
midf:   .res 1          ; bit 7: the column between two rays (drawcol)
fp:     .res 2          ; FLDIST's page for a distance
ysave:  .res 1
base:   .res 1          ; character base: pattern * 32 (+ 16 for a seam)
lidl:   .res 1          ; the wall cell of the column drawn last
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
lastf3: .res 1
flmode: .res 1          ; the floor (F3): 0 none, 1 wide tiles, 2 fine, 3 wide + ceiling
flmx:   .res 1          ; ... which of the grid's lines: 1 = the even ones (x),
flmy:   .res 1          ; $20 = the even ones (y), 0 = all
flceil: .res 1          ; ... bit 7: the ceiling's too
xmode:  .res 1          ; how the frame goes to the VDC: 0 runs, 1 wait, 2 no wait,
                        ; 3 in the vertical blank (pump), 4 the same, not waiting
pstate: .res 1          ; pump: the step of the frame on its way (0 = none)
pbank:  .res 1          ; ... the MMU configuration with its buffers
pcx:    .res 1          ; ... screen codes: index in the page,
pcn:    .res 1          ; chunks of 8 still to send
prow:   .res 1          ; ... the copy's piece / the overlay row
pbg:    .res 1          ; ... the background colour to show with it
tseg:   .res 2          ; the timer when the stretch being timed began
tnw:    .res 2
cacc:   .res 2          ; this frame's computing time, and (next to it)
pacc:   .res 2          ; the time spent in the pump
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
fired:  .res 1          ; a shot this frame
ammo:   .res 1
health: .res 1
left:   .res 1          ; drones still flying
state:  .res 1          ; 0 playing, 1 dead, 2 station clear
hurt:   .res 1          ; frames of red background left
rnd:    .res 1
sndoff: .res 1          ; voices to release next frame (bits 0-2)
lastspc: .res 1
swph:   .res 1          ; the gun's sway, 0-15 (gen.py: SWAY)
aio:    .res 1          ; the object the AI is looking at
adx:    .res 2          ; player - object
ady:    .res 2
sorti:  .res 1
sortn:  .res 1
rb:     .res 2          ; the row being sent
rows:   .res 1
cur:    .res 1
tA:     .res 2          ; timer after the screen codes (debug)
secs:   .res 2          ; seconds of play

        .segment "BANKED"       ; the frame: one copy in each RAM bank
BUF:    .res $800       ; screen codes of the view, row by row (1600 used)
ATTRO:  .res VW * VH    ; sprite attributes over the walls' (0 = none): BUF + $800
ATTRROW: .res VW        ; one attribute per column (every row the same)
OMIN:   .res VH         ; each row's first and last column with sprite attributes
OMAX:   .res VH
        .bss
ZBUF:   .res VW         ; each column's wall half-height
VDL:    .res MAXOBJ     ; the visible objects: depth, centre column, half-height,
VDH:    .res MAXOBJ     ; size
VCXL:   .res MAXOBJ
VCXH:   .res MAXOBJ
VHS:    .res MAXOBJ
VK:     .res MAXOBJ
VORD:   .res MAXOBJ     ; their order, far to near
HUDNUM: .res 34         ; FPS 2, RAYS 5, VDC 5, F1 mode 6, health 3, ammo 3, left 2,
                        ; time 4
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
QV:     .res 8          ; the DDA for each quadrant: with the floor or without
        .assert * <= FLDIST, error, "variables run into FLDIST"
        .assert FLDIST + (FLTAB-1)*256 <= SQ1L, error, "FLDIST runs into SQ1L"
        .assert FLNS + $100 <= PAL, error, "FLNS runs into PAL"
anim:   .res 1          ; the animation's phase, 0-31
animoff: .res 1         ; not 0: anim stays 0 (tests)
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
        lda #$07                ; the bottom 16 KB are the same in both banks
        sta $D506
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
        sta AGENTFL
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
        ldx #0                  ; the palette: every attribute itself...
:       txa
        sta PAL,x
        inx
        bne :-
        stx animoff             ; ... the animated ones set every frame
        lda #3                  ; frames go out in the vertical blank
        sta xmode
        jsr modetxt
        jsr tabinit
        lda #FLOORDEF
        jsr floormode
        jsr bankinit            ; bank 0's vectors and buffers...
        lda #0                  ; ... and bank 1's, after the tables' copy
        sta op
        lda #$40
        sta op+1
        ldy #0
@copy:  lda (op),y              ; $4000-$CFFF, bank 0 to bank 1
        ldx #$7E
        stx MMUCR
        sta (op),y
        ldx #$3E
        stx MMUCR
        iny
        bne @copy
        inc op+1
        lda op+1
        cmp #$D0
        bne @copy
        lda #$7E
        sta MMUCR
        jsr bankinit
        lda #$3E
        sta MMUCR
        jsr vdcinit
        lda #1                  ; screen 0 is shown, draw into 1
        sta draw
        lda #$0F                ; SID volume
        sta $D418
        lda #$A7
        sta rnd
        jsr newgame
        lda #3                  ; the title first
        sta state
        jsr message

mainloop:
        jsr input
        lda state
        beq @play
        jsr restart             ; dead, clear or the title: SPACE starts a game
        lda state
        beq @view
        jsr objupd              ; (explosions burn out; drones move in play only)
        lda state
        cmp #3
        bne @view
        clc                     ; the title: the view turns slowly
        lda ang
        adc #3
        sta ang
        lda ang+1
        adc #0
        and #7
        sta ang+1
        jmp @view
@play:  jsr move
        jsr objupd
@view:  jsr readt
        sta t0+1
        stx t0
        sta tseg+1
        stx tseg
        lda #0
        sta cacc
        sta cacc+1
        lda state               ; the trigger first: a shot lights the walls
        bne :+
        jsr trigger
:       jsr animate
        jsr render
        jsr sprites
        lda state
        bne :+
        jsr shoot               ; ... and what it hit, once the drones are drawn
:       jsr drawweapon
        jsr gamenums
        lda xmode
        cmp #3
        bcs @blank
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
        jsr hurtcol
        ldx #26
        jsr vdcw
        jmp @shown
@blank: jsr ptime0              ; the computing time, without the pump's
        lda cacc
        sta rayus
        lda cacc+1
        sta rayus+1
        lda #0
        sta cacc
        sta cacc+1
        jsr hurtcol
        pha
        jsr handover
        pla
        sta pbg
        jsr ptime0              ; waiting for the frame before: VDC time
        lda cacc                ; (tA: that wait alone, for tests)
        sta tA
        lda cacc+1
        sta tA+1
        clc
        lda pacc
        adc cacc
        sta vdcus
        lda pacc+1
        adc cacc+1
        sta vdcus+1
        lda #0
        sta pacc
        sta pacc+1
@shown: jsr sndtick
        inc fcount
        lda $DC09               ; a new second on the TOD clock?
        cmp lastsec
        beq @same
        sta lastsec
        lda state               ; the clock runs while the game does
        bne :+
        inc secs
        bne :+
        inc secs+1
:       lda fcount
        sta fps
        lda #0
        sta fcount
        jsr hudnums             ; the HUD numbers change once a second
@same:  inc frames
        bne @nf
        inc frames+1
@nf:    jmp mainloop

nmi:    rti

; in the RAM bank that is on: the vectors, and no sprite attributes yet
bankinit:
        lda #<nmi
        sta $FFFA
        sta $FFFE
        lda #>nmi
        sta $FFFB
        sta $FFFF
        lda #<ATTRO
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
        rts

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
        ldx #128
        jsr chars
        SETW va, $3000 + FLOORCH0*16 ; the floor's lines
        SETW src, FLOORCH
        ldx #16
        jsr chars
        SETW va, $3000 + TRIM0*16 ; the trim's: alternate TRIM0-255
        SETW src, TRIMCH
        ldx #256 - TRIM0
        jsr chars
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

; X characters to VDC va from (src): 8 lines each, then 8 blank ones
chars:  txa
        pha
        jsr vaddr               ; (uses X)
        pla
        tax
@c:     ldy #0
:       lda (src),y
        jsr vput
        iny
        cpy #8
        bne :-
        lda #0
:       jsr vput
        dey
        bne :-
        clc
        lda src
        adc #8
        sta src
        bcc :+
        inc src+1
:       dex
        bne @c
        rts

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
; The view: rays (cast) and columns (drawcol), into BUF and ATTRROW.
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
        sta midf
        sta fp
        lda #32
        sta fbm
        jsr cast                ; column 0
        jsr drawcol

; A ray for every other column. The column between two rays that hit the
; same face of the same block, and crossed the same lines of the floor,
; needs none: the wall's edges and the floor's lines are straight on the
; screen, so its heights are the means of its neighbours'. Otherwise it
; gets a ray of its own. (Not when one of the two walls is taller than
; the view and the other isn't: that height is cut, the mean would be off.)
pair:   .repeat 5, i            ; the column drawn last: the pair's left
        lda hh + i
        sta lray + i
        .endrepeat
        lda fbm                 ; its lines stay; the next ray's go to the
        eor #64                 ; other half
        sta fbm
        inc col
        inc col
        jsr cast                ; the right one
        lda idl
        cmp lidl
        bne @own
        lda idh
        cmp lidh
        bne @own
        lda side
        cmp lside
        bne @own
        lda fxs                 ; as many lines of each family (the other
        eor #64                 ; half's indices), ending with the same
        cmp lfxs
        bne @own
        lda fye
        eor #64
        cmp lfye
        bne @own
        lda lastx
        cmp llastx
        bne @own
        lda lasty
        cmp llasty
        bne @own
        lda lhh
        cmp #HHMAX
        beq @lcut
        lda hh
        cmp #HHMAX
        bne @mean
@own:   .repeat RAYN, i         ; a ray for the middle one: over the left's
        lda ray + i             ; lines, the right's put aside
        sta rray + i
        .endrepeat
        jsr pump
        lda fbm
        eor #64
        sta fbm
        dec col
        jsr cast
        jsr drawcol
        .repeat RAYN, i
        lda rray + i
        sta ray + i
        .endrepeat
        lda fbm
        eor #64
        sta fbm
        bne @right              ; (always)
@lcut:  lda hh
        cmp #HHMAX
        bne @own
@mean:  dec col                 ; the middle one from its neighbours
        lda hh
        sta rray
        clc
        adc lhh
        lsr a
        sta hh
        dec midf
        jsr drawcol
        inc midf
        lda rray
        sta hh
@right: inc col
        jsr drawcol
        lda col
        cmp #VW - 2
        beq :+
        jmp pair
:       inc col                 ; the last column: no pair
        jsr cast
        jmp drawcol

; The ray of column col: the wall it hits (cell, idl/idh, side), the wall's
; half-height hh and the floor's lines on the way (fxs, fye, lastx, lasty).
cast:   ldx col
        lda CPL,x               ; this column's row of CORR (no fisheye)
        sta cp
        lda CPH,x
        sta cp+1
        lda fbm                 ; no lines yet
        sta fxs
        sta fye
        lda #0
        sta lastx
        sta lasty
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
        jmp (QV)
@q1:    jmp (QV+2)
@q23:   cmp #6
        bcs @q3
        jmp (QV+4)
@q3:    jmp (QV+6)

; DDA through the map, one copy for each quadrant - and a second one that
; also notes the floor's lines. On its way to the wall the ray crosses the
; lines between the map's cells; each crossing is a point of the floor's
; grid, and its distance is at hand (sx or sy). The copies with 'floor' put
; the point's height below the horizon - what a wall there would have, seen
; from this column - in FLNS: the x family's from fbm down (X), the y
; family's from fbm up (the address of the store counts them). drawcol
; draws them (bl0).
; Not noted: lines with an odd number when the tiles are two cells wide
; (flmx, flmy), crossings nearer than a cell (below the view) and those
; FLFAR cells away or more.
.macro QUAD name, xplus, yplus, floor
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
    .if floor
        ldx fbm
        stx ysto+1
    .endif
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
    .if floor
        tya                     ; the line's number: Y going up, Y + 1 down
        and flmx
      .if !xplus
        eor flmx
      .endif
        bne nfx
        lda sx+1
        beq nfx
        cmp #FLFAR
        bcs farx
        adc #>(FLDIST - $100)   ; (C = 0, and stays)
        sta fp+1
        sty lastx
        ldy sx
        lda (fp),y              ; the half-height there along the ray...
        tay
        lda (cp),y              ; ... and seen from the screen
        dex
        sta FLNS,x
        ldy lastx
nfx:                            ; (C = 0 still)
    .endif
        lda sx
        adc dxl
        sta sx
        lda sx+1
        adc dxh
        sta sx+1
        jmp loop
    .if floor
farx:   clc
        bcc nfx
    .endif
hitx:
    .if floor
        stx fxs
        lda ysto+1
        sta fye
    .endif
        lda sx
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
    .if floor
        lda rowp                ; the line's number: the row going down the
        and flmy                ; map, the row + 1 going up (bit 5 = bit 0
      .if !yplus                ; of the row)
        eor flmy
      .endif
        bne nfy
        lda sy+1
        beq nfy
        cmp #FLFAR
        bcs nfy
        adc #>(FLDIST - $100)
        sta fp+1
        sty ysave
        ldy sy
        lda (fp),y
        tay
        lda (cp),y
ysto:   sta FLNS                ; (the low byte: where)
        inc ysto+1
        lda rowp
        sta lasty
        ldy ysave
nfy:
    .endif
        clc
        lda sy
        adc dyl
        sta sy
        lda sy+1
        adc dyh
        sta sy+1
        jmp loop
hity:
    .if floor
        stx fxs
        lda ysto+1
        sta fye
    .endif
        lda sy
        sta dist
        lda sy+1
        sta dist+1
        ldx #1
        jmp hit
.endproc
.endmacro

        QUAD quad0, 1, 1, 0
        QUAD quad1, 0, 1, 0
        QUAD quad2, 0, 0, 0
        QUAD quad3, 1, 0, 0
        QUAD quad0f, 1, 1, 1
        QUAD quad1f, 0, 1, 1
        QUAD quad2f, 0, 0, 1
        QUAD quad3f, 1, 0, 1
QTAB:   .word quad0, quad1, quad2, quad3, quad0f, quad1f, quad2f, quad3f

; The floor (F3): A = 0 none, 1 tiles two cells wide, 2 one cell wide,
; 3 two cells wide and the ceiling's too (gen.py: FLMODES)
floormode:
        sta flmode
        asl a
        asl a
        tax                     ; its name, for the HUD
        ldy #0
:       lda FLTXT,x
        sta HUDNUM+30,y
        inx
        iny
        cpy #4
        bne :-
        ldx #0
        stx flmx
        stx flmy
        stx flceil
        lda flmode
        cmp #2
        beq :+
        inc flmx                ; the even lines only
        ldy #$20
        sty flmy
:       cmp #3
        bne :+
        dec flceil
:       tay                     ; the DDA: plain, or noting the lines
        beq :+
        ldx #8
:       ldy #0
:       lda QTAB,x
        sta QV,y
        inx
        iny
        cpy #8
        bne :-
        rts

; The tables made at the start, in the RAM both banks see.
; SQ1[i] = i * i / 4 for i = 0..511, each from the one before:
; SQ1[i + 1] = SQ1[i] + (i + 1) / 2. Then SQ2[i] = SQ1[|i - 255|].
tabinit:
        ldy #0
        sty num                 ; the square
        sty num+1
        sty tp                  ; the step, (i + 1) / 2
        sty tp+1
        ldx #>SQ1L
@pg:    stx @a+2
        inx
        inx
        stx @b+2                ; (the high bytes: two pages further)
@l:     lda num
@a:     sta SQ1L,y
        lda num+1
@b:     sta SQ1H,y
        iny
        tya
        lsr a
        bcs :+                  ; i + 1 even: the step grows
        inc tp
        bne :+
        inc tp+1
:       clc
        lda num
        adc tp
        sta num
        lda num+1
        adc tp+1
        sta num+1
        tya
        bne @l
        dex
        cpx #>SQ1L + 2
        bne @pg
        ldx #0
        ldy #255
@m:     lda SQ1L,y              ; SQ2[x] = SQ1[255 - x]
        sta SQ2L,x
        lda SQ1H,y
        sta SQ2H,x
        lda SQ1L+1,x            ; SQ2[256 + x] = SQ1[x + 1]
        sta SQ2L+256,x
        lda SQ1H+1,x
        sta SQ2H+256,x
        dey
        inx
        bne @m
; FLDIST: the half-height along the ray for a distance of 1 cell to FLTAB,
; a byte for each 1/256 of a cell: RECIP's entries (one for every 4/256),
; four times each, so that the floor's lines need no shifts.
        SETW src, RECIP + 64
        SETW op, FLDIST
@f:     ldy #0
        lda (src),y
        ldy #3
:       sta (op),y
        dey
        bpl :-
        inc src
        bne :+
        inc src+1
:       clc
        lda op
        adc #4
        sta op
        bcc @f
        inc op+1
        lda op+1
        cmp #>(FLDIST + (FLTAB-1)*256)
        bne @f
        rts

; X = side, Y = map column, rowp = map row, dist = distance along the ray
hit:    stx side
        lda (rowp),y
        sta cell
        tya
        ora rowp
        sta idl
        lda rowp+1
        sta idh
        lda dist+1              ; the half-height along the ray, RECIP[dist >> 2]:
        beq @near               ; nearer than a cell, the whole view;
        cmp #FLTAB
        bcs @far
        adc #>(FLDIST - $100)   ; up to FLTAB cells FLDIST has it, without
        sta @fd+2               ; the shifts
        ldy dist
@fd:    lda FLDIST,y
        bcc @he
@far:   lsr a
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
        lda (rp),y
@he:    tay
        lda (cp),y              ; ... seen from the screen
        .byte $2C               ; (BIT: skips the LDA)
@near:  lda #HHMAX
        sta hh
        rts

; Column col of the view, from the ray's record (midf: the floor's lines
; are the means of the two rays').
drawcol:
        ldx col
        lda hh
        sta ZBUF,x
        lda cell                ; colour and dither for type, side, height
        asl a
        ora side
        adc #>SHADE
        sta sp+1
        ldy hh
        lda flash               ; the gun's flash lights the walls: the shade
        beq :+                  ; a step brighter (gen.py: LIT)
        lda LIT,y
        tay
:       lda (sp),y
        sta ATTRROW,x
        tya
        ora #$80
        tay
        lda (sp),y
        sta base
        lda idl                 ; a seam where a new block starts
        cmp lidl
        bne @new
        lda idh
        cmp lidh
        bne @new
        lda side
        cmp lside
        beq @noseam
@new:   lda idl
        sta lidl
        lda idh
        sta lidh
        lda side
        sta lside
        lda hh                  ; (not on walls far away)
        cmp #SEAMMIN
        bcc @noseam
        lda base
        ora #$10
        sta base
@noseam:

; The column. Rows r and 19-r mirror each other across the horizon: blank
; pairs outside, then the edge characters, then full pairs in the middle.
; Each part jumps into a run of unrolled stores; where, for a height, is in
; BJL/BJH, EJL/EJH and FJL/FJH.
        ldy hh
        lda BJL,y
        sta bjump+1
        lda BJH,y
        sta bjump+2
        lda base
bjump:  jmp bl0

        .repeat 10, i
        .ident(.sprintf("bl%d", 10-i)):
        sta BUF + (9-i)*VW,x
        sta BUF + (10+i)*VW,x
        .endrepeat
bl0:    bit midf                ; the floor's lines, noted on the ray's way,
        bpl :+                  ; over the blank rows; the wall's edge is
        jmp flmid               ; drawn after, over the line in its cell
:       ldx fye
        cpx fxs
        beq flx
        bit flceil
        bpl @fl
        jmp flc
@fl:    dex
        ldy FLNS,x              ; the height below the horizon:
        lda FLRL,y              ; its row (below the view: nowhere),
        sta @s+1
        lda FLRH,y
        sta @s+2
        lda FLCH,y              ; the character with a line at that height
        ldy col
@s:     sta BUF,y
        cpx fxs
        bne @fl
flx:    ldx col
        ldy hh                  ; the edge's pair (none when the height is
        lda EJL,y               ; a whole number of rows: on to edone)
        sta ejump+1
        lda EJH,y
        sta ejump+2
        tya
        and #7
        ora base
ejump:  jmp ed0

        .repeat 10, n
        .ident(.sprintf("ed%d", n)):
        sta BUF + (9-n)*VW,x
        ora #8
        sta BUF + (10+n)*VW,x
        jmp edone
        .endrepeat

edone:  ldy hh
        lda FJL,y
        sta fjump+1
        lda FJH,y
        sta fjump+2
        lda base
        ora #8
fjump:  jmp fl0

        .repeat 10, i
        .ident(.sprintf("fl%d", 10-i)):
        sta BUF + i*VW,x
        sta BUF + (19-i)*VW,x
        .endrepeat
fl0:
.ifdef TRIMOFF
        jmp trimx
.endif
        lda hh                  ; the trim: a raised line at half the
        cmp #TRIMMIN            ; half-height, above and below the horizon
        bcc trimx               ; (gen.py: TRIMCH)
        lsr a
        lsr a
        lsr a
        lsr a
        tay                     ; its row pair: 9-i and 10+i, i = hh/16 (1..5)
        lda TRJL-1,y
        sta trj+1
        lda TRJH-1,y
        sta trj+2
        lda base                ; TRIM0 + pattern * 8 + the line
        lsr a
        lsr a
        and #$18
        ora #TRIM0
        sta t1
        lda hh
        lsr a
        and #7
        tay                     ; line k below the horizon, 7-k above
        ora t1
trj:    jmp tr1
        .repeat 5, i
        .ident(.sprintf("tr%d", i+1)):
        sta BUF + (10+i+1)*VW,x
        tya
        eor #7
        ora t1
        sta BUF + (9-i-1)*VW,x
        jmp trimx
        .endrepeat
trimx:  jmp pump                ; (BLANK mode: the frame before, to the VDC)

flc:    dex                     ; the floor's lines and the ceiling's
        ldy FLNS,x
        lda FLRL,y
        sta @s2+1
        lda FLRH,y
        sta @s2+2
        lda FLTL,y
        sta @s3+1
        lda FLTH,y
        sta @s3+2
        lda FLCH,y
        ldy col
@s2:    sta BUF,y
        ldy FLNS,x
        lda FLCT,y
        ldy col
@s3:    sta BUF,y
        cpx fxs
        bne flc
        jmp flx
flmid:  lda fxs                 ; between two rays: the means of their
        and #63                 ; lines (the same places in both halves)
        sta t1
        lda fye
        and #63
        tax
        cpx t1
        beq @x
        bit flceil
        bmi @mc
@ml:    dex
        lda FLNS,x
        clc
        adc FLNS+64,x
        lsr a
        tay
        lda FLRL,y
        sta @s4+1
        lda FLRH,y
        sta @s4+2
        lda FLCH,y
        ldy col
@s4:    sta BUF,y
        cpx t1
        bne @ml
@x:     jmp flx
@mc:    dex
        lda FLNS,x
        clc
        adc FLNS+64,x
        lsr a
        sta ysave
        tay
        lda FLRL,y
        sta @s5+1
        lda FLRH,y
        sta @s5+2
        lda FLTL,y
        sta @s6+1
        lda FLTH,y
        sta @s6+2
        lda FLCH,y
        ldy col
@s5:    sta BUF,y
        ldy ysave
        lda FLCT,y
        ldy col
@s6:    sta BUF,y
        cpx t1
        bne @mc
        jmp flx

TRJL:   .repeat 5, i
        .byte <.ident(.sprintf("tr%d", i+1))
        .endrepeat
TRJH:   .repeat 5, i
        .byte >.ident(.sprintf("tr%d", i+1))
        .endrepeat

; For a half-height: where the column's blank pairs, edge pair and full
; pairs start (with the other tables: a copy in each bank)
        .segment "TABLES"
.macro JUMPS part
        .repeat HHMAX + 1, h
        .byte part .ident(.sprintf("bl%d", 10 - (h + 7) / 8))
        .endrepeat
        .repeat HHMAX + 1, h
        .if h & 7
        .byte part .ident(.sprintf("ed%d", h / 8))
        .else
        .byte part edone
        .endif
        .endrepeat
        .repeat HHMAX + 1, h
        .byte part .ident(.sprintf("fl%d", h / 8))
        .endrepeat
.endmacro
BJL:    JUMPS <
BJH:    JUMPS >
EJL     = BJL + HHMAX + 1
FJL     = EJL + HHMAX + 1
EJH     = BJH + HHMAX + 1
FJH     = EJH + HHMAX + 1
        .code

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
        bmi @skp1
        bne @ok
        lda depth
        cmp #64
        bcs @ok
@skp1:  jmp objnext
@ok:    lda depth+1             ; half-height = RECIP[depth / 4]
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
        ldx oi                  ; the type's pictures: drone, explosion,
        ldy OBJT,x              ; heavy drone, NSIZES each
        cpy #2
        beq @boom
        cpy #3
        bne :+
        clc
        adc #2*NSIZES
        jmp :+
@boom:  sta kk                  ; an explosion grows as it burns
        lda #BOOM_TIME
        sec
        sbc OBJTM,x
        lsr a
        clc
        adc kk
        cmp #NSIZES
        bcc @grow
        lda #NSIZES-1
@grow:  clc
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
        jsr pump                ; (BLANK: no blank lost to the projection)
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
        ldy VOB,x               ; the object's own colours
        lda OBJT,y
        cmp #2
        beq @boom
        lda OBJAW,y             ; a drone: its eye, asleep or awake
        beq :+
        lda #2
:       tay
        lda EYEPAL,y
        sta PAL + P_EYE
        lda EYEPAL+1,y
        sta PAL + P_CORE
        jmp @pic
@boom:  lda OBJTM,y             ; an explosion: fading as it burns
        asl a
        asl a
        tay
        .repeat 4, i
        lda BOOMPAL+i,y
        sta PAL + P_BOOM + i
        .endrepeat
@pic:   ldy VK,x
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
@skipc: jsr pump
        clc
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
        lda (sqp),y             ; the attribute through the palette
        sta .ident(.sprintf("sq%d", r))+1
        .ident(.sprintf("sq%d", r)):
        lda PAL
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
@row:   jsr ovrow
        inx
        cpx #VH
        bne @row
        rts
ovrow:  lda OMAX,x              ; row X (kept)
        cmp OMIN,x
        bcs :+
        rts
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
        rts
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

hudall: lda #HUD_FPS            ; the HUD numbers and the F1 mode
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
        jsr hudfield
        lda #HUD_TIME
        ldy #26
        ldx #4
        jsr hudfield
        lda #HUD_FLOOR
        ldy #30
        ldx #4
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

; ---------------------------------------------------------------------------
; BLANK mode. While the VDC draws the visible rows it takes few bytes from
; the CPU; in the vertical blank it takes them as fast as they come. So a
; finished frame is not sent at once. It stays in its RAM bank, the next
; one is drawn in the other bank, and pump - called all through the
; drawing - sends the finished one a blank at a time, then shows it.
; BLANK waits for "ready" before every byte. BLANK+ sends the screen codes
; without waiting, a byte every 8 cycles, in the blank only: fine in an
; emulator, to be proved on a real VDC (vdcbench measures exactly this).
.ifndef PNOPS
PNOPS   = 2             ; BLANK: idle cycles before looking at "ready"
.endif
.ifndef PFNOPS
PFNOPS  = 0             ; BLANK+: idle cycles after each byte (8 cycles a byte + these)
.endif
P_START = 1             ; blank: the VDC address = the hidden screen
P_CODES = 2             ; blank: the 1600 screen codes
P_ATTR  = 3             ; blank: an attribute row; the VDC copies it down...
P_COPY  = 4             ; any time: ... in 6 pieces, each when it is ready
P_CEND  = 5             ; blank: block fill is the normal state again
P_OVER  = 6             ; blank: the sprites' attribute spans
P_HUD   = 7             ; blank: the HUD numbers
P_FLIP  = 8             ; visible rows: show it

; A finished frame (in the bank that is on) becomes the pump's; the next
; one is drawn in the other bank.
handover:
        jsr drain               ; the frame before must be on show
        lda MMUCR
        sta pbank
        lda #>BUF
        .repeat 8, i
        sta .ident(.sprintf("pcl%d", i)) + 2
        sta .ident(.sprintf("pfl%d", i)) + 2
        .endrepeat
        lda #0
        sta pcx
        lda #VW*VH/8
        sta pcn
        lda #P_START
        sta pstate
        lda MMUCR
        eor #$40
        sta MMUCR
        rts

drain:  lda pstate              ; until the frame on its way is on show
        beq :+
        jsr pump
        jmp drain
:       rts

pump:   ldx pstate
        bne :+
        rts
:       lda VDC_A
        and #$20
        bne @blank
        cpx #P_COPY             ; visible rows: only the copy and the flip
        beq @work
        cpx #P_FLIP
        beq @work
        rts
@blank: cpx #P_FLIP
        bne @work
        rts
@work:  jsr ptime0
        lda MMUCR
        pha
        lda pbank
        sta MMUCR
        ldx pstate
        lda PJH,x
        pha
        lda PJL,x
        pha
        rts                     ; to the step
pexit:  pla
        sta MMUCR
        jmp ptime1

pblank: lda VDC_A               ; back to the caller in the blank only
        and #$20
        bne :+
        pla
        pla
        jmp pexit
:       rts

pstart: ldx draw
        lda SCRL,x
        sta va
        lda SCRH,x
        sta va+1
        jsr vaddr
        inc pstate
pcodes: lda xmode
        cmp #4
        bne :+
        jmp pcfast
:       ldx pcx                 ; 8 codes, then: is it still the blank?
pc8:    .repeat 8, i
        .ident(.sprintf("pcl%d", i)):
        lda BUF + i,x
        .repeat PNOPS           ; (so that the VDC is ready at the first look)
        nop
        .endrepeat
:       bit VDC_A
        bpl :-
        sta VDC_D
        .endrepeat
        txa
        clc
        adc #8
        tax
        bne :+
        .repeat 8, i            ; the next 256
        inc .ident(.sprintf("pcl%d", i)) + 2
        .endrepeat
:       dec pcn
        bne :+
        jmp pcend0
:       lda VDC_A
        and #$20
        beq :+
        jmp pc8
:       jmp pcout
pcfast: ldx pcx                 ; the same, without waiting for "ready"
pf8:    .repeat 8, i
        .ident(.sprintf("pfl%d", i)):
        lda BUF + i,x
        sta VDC_D
        .repeat PFNOPS
        nop
        .endrepeat
        .endrepeat
        txa
        clc
        adc #8
        tax
        bne :+
        .repeat 8, i
        inc .ident(.sprintf("pfl%d", i)) + 2
        .endrepeat
:       dec pcn
        beq pcend0
        lda VDC_A
        and #$20
        bne pf8
pcout:  stx pcx
        jmp pexit
pcend0: inc pstate
pattr:  jsr pblank
        ldx draw
        lda ATRL,x
        sta va
        lda ATRH,x
        sta va+1
        jsr vaddr
        ldx #0
@arow:  lda ATTRROW,x
:       bit VDC_A
        bpl :-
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
        lda #30
        sta VDC_A
        lda #0
        sta prow
        inc pstate
pcopy:  ldy prow
@l:     bit VDC_A               ; busy: wait in the blank, come back
        bmi @go                 ; later in the visible rows
        lda VDC_A
        and #$20
        bne @l
        jmp pexit
@go:    lda COPYN,y
        sta VDC_D
        iny
        sty prow
        cpy #6
        bne @l
        inc pstate
pcend:  jsr pblank
        ldx #24
        jsr vdcr
        and #$7F
        jsr vdcw
        lda #0
        sta prow
        inc pstate
pover:  ldx prow
@r:     jsr pblank
        jsr ovrow
        inx
        stx prow
        cpx #VH
        bne @r
        inc pstate
phud:   jsr pblank
        lda t1
        pha
        jsr hudall
        pla
        sta t1
        inc pstate
        jmp pexit
pflip:  lda draw
        jsr show
        ldx #26
        lda pbg
        jsr vdcw
        lda draw
        eor #1
        sta draw
        lda #0
        sta pstate
        jmp pexit

COPYN:  .byte 255, 255, 255, 255, 255, <(VW*(VH-1) - 5*255)
PJL:    .byte 0, <(pstart-1), <(pcodes-1), <(pattr-1), <(pcopy-1)
        .byte <(pcend-1), <(pover-1), <(phud-1), <(pflip-1)
PJH:    .byte 0, >(pstart-1), >(pcodes-1), >(pattr-1), >(pcopy-1)
        .byte >(pcend-1), >(pover-1), >(phud-1), >(pflip-1)

; The stretch since tseg ends here: its time goes to cacc (ptime0:
; computing) or to pacc (ptime1: the pump).
ptime0: ldy #0
        .byte $2C               ; (skips the next instruction)
ptime1: ldy #2
        jsr readt
        sta tnw+1
        stx tnw
        sec
        lda tseg
        sbc tnw
        tax
        lda tseg+1
        sbc tnw+1
        pha
        clc
        txa
        adc cacc,y
        sta cacc,y
        pla
        adc cacc+1,y
        sta cacc+1,y
        lda tnw
        sta tseg
        lda tnw+1
        sta tseg+1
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
        .byte 2, 12, 1, 14, 11, 32      ; "BLANK "
        .byte 2, 12, 1, 14, 11, 43      ; "BLANK+"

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
        sta secs
        sta secs+1
        sta swph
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
        pha
        jsr drain               ; (BLANK mode: the VDC is the pump's)
        pla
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
        lda secs
        sta num
        lda secs+1
        sta num+1
        jsr todec
        ldx #3
:       lda DIGITS+1,x
        ora #$80
        sta HUDNUM+26,x
        dex
        bpl :-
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
; The gun, before the view is drawn: its timers and the trigger.
trigger:
        lda #0
        sta fired
        lda cool
        beq :+
        dec cool
:       lda flash
        beq :+
        dec flash
:       lda act
        and #$40
        bne :+
        sta lastspc             ; let go: the gun can fire again
        rts
:       lda lastspc             ; still held since the game started
        ora cool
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
        inc fired
        jmp snd_shot

; ... and after it: a shot hits the nearest drone in the middle of the view.
shoot:  lda fired
        bne :+
        rts
:       ldx nvis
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
        ldx VOB,y               ; a hit, on a drone (not an explosion)
        lda OBJT,x
        cmp #2
        beq @no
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
        lda #$40                ; the station is clear
        sta lastspc
        lda #2
        sta state
        jmp message
@nx:    ldx sortn
        jmp @h
@no:    rts

drawweapon:
        lda state               ; the title instead, on the title
        cmp #3
        bne :+
        jmp drawtitle
:       lda swph                ; the sway: the picture, half a cell over
        lsr a
        tay
        ldx SWPIC,y
        lda flash               ; ... or the flash
        beq :+
        ldx #1
:       lda WPWT,x
        sta sw
        lda WPCL,x
        sta spp
        lda WPCH,x
        sta spp+1
        lda WPAL,x
        sta sqp
        lda WPAH,x
        sta sqp+1
        lda #WPH
        sta sh
        clc
        lda SWCOL,y
        adc #VW/2 - WPW/2
        sta scol
        lda #0
        sta scol+1
        lda #VH - WPH
        sta srow
        lda #255
        sta shs
        jmp drawimg
; the colours that change with time (gen.py: pal_frame)
animate:
        lda frames
        ldx animoff
        beq :+
        lda #0
:       and #31
        sta anim
        tay
        .repeat NPF, e
        lda ANIMT + e*32,y
        sta PAL + .ident(.sprintf("PF%d", e))
        .endrepeat
        rts

; the title's pictures (gen.py: TITLE), in front of everything
drawtitle:
        ldx #0
@p:     stx aio
        lda TTLCL,x
        sta spp
        lda TTLCH,x
        sta spp+1
        lda TTLAL,x
        sta sqp
        lda TTLAH,x
        sta sqp+1
        lda TTLW,x
        sta sw
        lda TTLH,x
        sta sh
        lda TTLC,x
        sta scol
        lda TTLR,x
        sta srow
        lda #0
        sta scol+1
        lda #255
        sta shs
        jsr drawimg
        ldx aio
        inx
        cpx #NTITLE
        bne @p
        rts

WPCL:   .byte <WPC0, <WPC1, <WPC2
WPCH:   .byte >WPC0, >WPC1, >WPC2
WPAL:   .byte <WPA0, <WPA1, <WPA2
WPAH:   .byte >WPA0, >WPA1, >WPA2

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
@drone: cmp #1                  ; a drone, or a heavy one
        beq @ai
        cmp #3
        bne @next
@ai:    lda state
        bne @next
        jsr droneai
@next:  jsr pump                ; (BLANK: nor to the drones' moves)
        ldx aio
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
hurtcol:                        ; A = the background colour of this frame
        lda hurt
        beq :+
        dec hurt
        lda #8                  ; dark red
        rts
:       lda flash               ; a dark grey flash when the gun fires
        beq :+
        lda #1
:       rts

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
        ldx AGENTFL
        beq :+
        dex
        txa
        and #3
        jsr floormode
        lda #0
        sta AGENTFL
:       lda AGENT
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
:       lda k0                  ; F1, on the press: the next VDC mode
        and #$10
        cmp lastf1
        sta lastf1
        beq @f3
        tax
        beq @f3
        jsr drain               ; (BLANK: the frame on its way goes out first)
        ldy xmode
        iny
        cpy #5
        bcc :+
        ldy #0
:       sty xmode
        jsr modetxt
@f3:    lda k0                  ; F3, on the press: the next floor
        and #$20
        cmp lastf3
        sta lastf3
        beq @spc
        tax
        beq @spc
        ldx flmode
        inx
        txa
        and #3
        jsr floormode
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
        lda act                 ; the gun sways while walking, and comes
        and #$33                ; back to the middle the short way
        beq @still
        inc swph
        bne @swm
@still: lda swph
        beq @swd
        cmp #8
        bcs @back
        dec swph
        jmp @swd
@back:  inc swph
@swm:   lda swph
        and #15
        sta swph
@swd:   lda act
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

        .code                   ; the RAM both banks share ends at $4000
        .assert * <= $4000, error, "the code must end below $4000"
