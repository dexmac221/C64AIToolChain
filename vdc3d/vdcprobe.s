; VDCPROBE 1 - what the C128's VDC does after a CPU access, on the machine
; it runs on. CPU at 2 MHz, times from CIA 2 timer A (CIA ticks), results
; on the 80-column screen.
;
; Why: on a real C128, VDC3D's WAIT and BLANK modes put wrong characters on
; the screen although they wait for "ready" (status bit 7) before every
; byte; RUNS, which also waits but leaves more time between bytes, is
; right. VICE never loses a byte, so only the real chip can say what the
; ready bit means.
;
;   traces: status bit 7 read every 8 cycles (4 us) for 280 us after one
;     access: a write to R31 (in the display rows, three phases, and in
;     the vertical blank, two), a register select, a write to R18, a read
;     of R31
;   how long 70 reads of $D600 take, against 70 reads of RAM (is the CPU
;     slowed down for the VDC?)
;   1024 writes to VDC RAM, waiting for ready before each byte, with more
;     and more time between a write and the next look at ready; then
;     read back the slow way: how many are wrong, and the first one
;   the same with R31 selected again before every byte (as the KERNAL
;     does), and at 1 MHz
;   a control: the address set again for every byte, slowly (must be 0)
;
; Everything shown is written the slow way (75 us between bytes or more),
; from a text buffer in RAM, after the measurements.

VDC_A   = $D600
VDC_D   = $D601
AREA    = $1000         ; VDC RAM for the tests (not on the screen shown)
TXT     = $0400         ; the 80x25 text, in CPU RAM
PBUF    = $0C00         ; the 1024 test bytes, four pages
TR3     = $1A00         ; 70 samples of RAM (the timing comparison)
TR      = $1B00         ; 70 samples of the status
TRX     = $1B80         ; a RAM byte to sample
NS      = 70            ; samples a trace

        .zeropage
va:     .res 2          ; VDC address
ptr:    .res 2
pp2:    .res 2
cur:    .res 2          ; text cursor
rowp:   .res 2          ; start of its row
sp:     .res 2          ; inline string
tmp:    .res 1
want:   .res 1
tix:    .res 1
wix:    .res 1
t0:     .res 2
res:    .res 2
tsum:   .res 3
num:    .res 3
tq:     .res 2
bad:    .res 2
fflag:  .res 1
fidx:   .res 2
fgot:   .res 1
fwant:  .res 1
fprev:  .res 1
fnext:  .res 1
w:      .res 1
seen:   .res 1
tvdc:   .res 2
tram:   .res 2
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
        lda #$FF                ; CIA 2 timer A: free running, 1 tick a us
        sta $DD04
        sta $DD05
        lda #$11
        sta $DD0E
        lda VDC_A
        and #7
        sta ver
        jsr vdcset
        lda #41                 ; the test bytes: (i*73+41) and three
        ldx #0                  ; variants, no two neighbours alike
:       sta PBUF,x
        eor #$55
        sta PBUF+256,x
        eor #$FF
        sta PBUF+512,x
        eor #$55
        sta PBUF+768,x
        eor #$FF
        clc
        adc #73
        inx
        bne :-

again:  jsr clrtxt
        jsr title
        lda #12
        jsr at
        PRINT "TESTING, ABOUT 10 SECONDS..."
        jsr show
        jsr clrtxt
        jsr title
        jsr traces
        jsr stime
        jsr wtests
        jsr labels
        jsr show
        lda #$7F                ; SPACE: released, then pressed
        sta $DC00
:       lda $DC01
        and #$10
        beq :-
:       lda $DC01
        and #$10
        bne :-
        jmp again

; ---------------------------------------------------------------------------
; Traces: one access, then status bit 7 every 8 cycles.
NT      = 8
TPRE:   .byte 31, 31, 31, 31, 31, 18, 18, 31    ; register selected before
TOPC:   .byte $8D, $8D, $8D, $8D, $8D, $8E, $8D, $AD ; sta / stx / lda abs
TADL:   .byte <VDC_D, <VDC_D, <VDC_D, <VDC_D, <VDC_D, <VDC_A, <VDC_D, <VDC_D
TADH:   .byte >VDC_D, >VDC_D, >VDC_D, >VDC_D, >VDC_D, >VDC_A, >VDC_D, >VDC_D
TAV:    .byte $55, $55, $55, $55, $55, 0, >AREA, 0
TXV:    .byte 0, 0, 0, 0, 0, 31, 0, 0
TWANT:  .byte 0, 0, 0, $20, $20, 0, 0, 0        ; display rows / blank
TPH:    .byte 0, 4, 13, 0, 13, 0, 0, 0          ; + 5 cycles each
TLAB:   .word TL0, TL1, TL2, TL3, TL4, TL5, TL6, TL7
TL0:    SCR "W31 DISP A"
TL1:    SCR "W31 DISP B"
TL2:    SCR "W31 DISP C"
TL3:    SCR "W31 BLNK A"
TL4:    SCR "W31 BLNK B"
TL5:    SCR "SELECT R31"
TL6:    SCR "W18 DISP  "
TL7:    SCR "READ R31  "

traces: lda #0
        sta tix
tl:     lda #<AREA
        sta va
        lda #>AREA
        sta va+1
        jsr sad
        ldx tix
        lda TPRE,x
        sta VDC_A
        ldy #30
        jsr dly
:       bit VDC_A
        bpl :-
        ldx #4                  ; quiet for a while
        jsr dlong
        ldx tix
        lda TOPC,x
        sta sact
        lda TADL,x
        sta sact+1
        lda TADH,x
        sta sact+2
        lda TWANT,x
        sta want
        jsr waitst
        ldx tix
        lda TWANT,x
        bne @bl
        ldx #3                  ; about 2 ms into the display rows
        jsr dlong
        jmp @ph
@bl:    ldy #40                 ; 100 us into the blank
        jsr dly
@ph:    ldx tix
        ldy TPH,x
        beq @go
:       dey
        bne :-
@go:    ldx tix
        lda TAV,x
        pha
        lda TXV,x
        tax
        pla
        jsr sact
        lda tix
        clc
        adc #3
        jsr at
        lda tix
        asl a
        tax
        lda TLAB,x
        sta ptr
        lda TLAB+1,x
        sta ptr+1
        jsr pstr
        ldx #0
@s:     lda TR,x
        bmi @r
        lda #'#'
        bne @o
@r:     lda #'.'
@o:     jsr out
        inx
        cpx #NS
        bne @s
        inc tix
        lda tix
        cmp #NT
        beq :+
        jmp tl
:       rts

sact:   sta VDC_D               ; the access (opcode and address patched)
samp0:  .repeat NS, i
        lda VDC_A
        sta TR+i
        .endrepeat
        rts
sampr:  .repeat NS, i
        lda TRX
        sta TR3+i
        .endrepeat
        rts

; 70 status reads against 70 RAM reads
stime:  jsr tstart
        jsr samp0
        jsr tstop
        lda res
        sta tvdc
        lda res+1
        sta tvdc+1
        jsr tstart
        jsr sampr
        jsr tstop
        lda #11
        jsr at
        PRINT "70 STATUS READS: "
        lda tvdc
        sta num
        lda tvdc+1
        sta num+1
        lda #0
        sta num+2
        lda #5
        jsr pnum
        PRINT " US   70 RAM READS: "
        lda res
        sta num
        lda res+1
        sta num+1
        lda #0
        sta num+2
        lda #5
        jsr pnum
        PRINT " US   (NOT SLOWED: THE SAME)"
        rts

; ---------------------------------------------------------------------------
; Writes: 1024 bytes to AREA, then read back the slow way.
NW      = 11
WJL:    .byte <wctl, <w0, <w1, <w2, <w3, <w4, <w8, <w12, <w16, <wrs, <w1m
WJH:    .byte >wctl, >w0, >w1, >w2, >w3, >w4, >w8, >w12, >w16, >wrs, >w1m
GAPT:   .byte 0, 65, 75, 85, 95, 105, 145, 185, 225, 65, 130 ; us x 10
WLAB:   .word WL0, WL1, WL1, WL1, WL1, WL1, WL1, WL1, WL1, WL2, WL3
WL0:    SCR "ADDRESS SET, EACH BYTE  "
WL1:    SCR "R31 KEPT, 2 MHZ         "
WL2:    SCR "R31 SELECTED, EACH BYTE "
WL3:    SCR "R31 KEPT, 1 MHZ         "

wtests: lda #0
        sta wix
wl:     lda #<AREA
        sta va
        lda #>AREA
        sta va+1
        jsr sad
:       bit VDC_A
        bpl :-
        ldx #4
        jsr dlong
        lda #0
        sta tsum
        sta tsum+1
        sta tsum+2
        ldx wix
        lda WJL,x
        sta wj+1
        lda WJH,x
        sta wj+2
wj:     jsr $FFFF
        jsr verify
        jsr wrow
        inc wix
        lda wix
        cmp #NW
        beq :+
        jmp wl
:       rts

; n NOPs: 13 + 2n cycles from a write to the next look at ready
.macro PW n
        .local pass, ld, wt
        lda #>PBUF
        sta ld+2
pass:   jsr tstart
        ldx #0
ld:     lda PBUF,x              ; 4
        .repeat n
        nop                     ; 2
        .endrepeat
wt:     bit VDC_A               ; (reads in its 4th cycle)
        bpl wt
        sta VDC_D               ; (writes in its 4th cycle)
        inx                     ; 2
        bne ld                  ; 3
        jsr tstop
        jsr tadd
        inc ld+2
        lda ld+2
        cmp #(>PBUF)+4
        bne pass
        rts
.endmacro
w0:     PW 0
w1:     PW 1
w2:     PW 2
w3:     PW 3
w4:     PW 4
w8:     PW 8
w12:    PW 12
w16:    PW 16
w1m:    lda #0
        sta $D030
        jsr w0
        lda #1
        sta $D030
        rts

; R31 selected again before every byte, as the KERNAL does
wrs:    lda #>PBUF
        sta @ld+2
@pass:  jsr tstart
        ldx #0
        ldy #31
@ld:    lda PBUF,x
        sty VDC_A
@wt:    bit VDC_A
        bpl @wt
        sta VDC_D
        inx
        bne @ld
        jsr tstop
        jsr tadd
        inc @ld+2
        lda @ld+2
        cmp #(>PBUF)+4
        bne @pass
        rts

; the control: every byte on its own, address and all, slowly
wctl:   lda #<PBUF
        sta ptr
        lda #>PBUF
        sta ptr+1
        lda #<AREA
        sta va
        lda #>AREA
        sta va+1
@l:     jsr sad
        ldy #0
        lda (ptr),y
        jsr sw31
        inc va
        bne :+
        inc va+1
:       inc ptr
        bne @l
        inc ptr+1
        lda ptr+1
        cmp #>(PBUF+1024)
        bne @l
        rts

; read AREA back byte by byte (address set for each), count the wrong
verify: lda #0
        sta bad
        sta bad+1
        sta fflag
        lda #<PBUF
        sta ptr
        lda #>PBUF
        sta ptr+1
        lda #<AREA
        sta va
        lda #>AREA
        sta va+1
@l:     jsr sad
        ldy #60
        jsr dly
:       bit VDC_A
        bpl :-
        ldy #20
        jsr dly
        lda VDC_D
        ldy #0
        cmp (ptr),y
        beq @ok
        sta tmp
        inc bad
        bne :+
        inc bad+1
:       lda fflag
        bne @ok
        inc fflag
        lda tmp
        sta fgot
        lda (ptr),y
        sta fwant
        sta fprev
        sta fnext
        sec
        lda va
        sbc #<AREA
        sta fidx
        lda va+1
        sbc #>AREA
        sta fidx+1
        sec
        lda ptr
        sbc #1
        sta pp2
        lda ptr+1
        sbc #0
        sta pp2+1
        lda fidx                ; the bytes either side, if inside
        ora fidx+1
        beq :+
        lda (pp2),y
        sta fprev
:       lda fidx
        cmp #<1023
        bne :+
        lda fidx+1
        cmp #>1023
        beq @ok
:       ldy #2
        lda (pp2),y
        sta fnext
@ok:    inc va
        bne :+
        inc va+1
:       inc ptr
        bne @l
        inc ptr+1
        lda ptr+1
        cmp #>(PBUF+1024)
        beq :+
        jmp @l
:       rts

; the row of write test wix
wrow:   lda wix
        clc
        adc #13
        jsr at
        lda wix
        asl a
        tax
        lda WLAB,x
        sta ptr
        lda WLAB+1,x
        sta ptr+1
        jsr pstr
        ldx wix
        lda GAPT,x
        bne :+
        PRINT "     -       -"
        jmp @bad
:       sta num
        lda #0
        sta num+1
        sta num+2
        lda #6
        jsr pten
        lda tsum                ; us a byte x 10 = ticks * 10 / 1024
        sta num
        lda tsum+1
        sta num+1
        lda tsum+2
        sta num+2
        asl num
        rol num+1
        rol num+2
        asl num
        rol num+1
        rol num+2
        clc
        lda num
        adc tsum
        sta num
        lda num+1
        adc tsum+1
        sta num+1
        lda num+2
        adc tsum+2
        sta num+2
        lda num+1
        sta num
        lda num+2
        sta num+1
        lda #0
        sta num+2
        lsr num+1
        ror num
        lda #8
        jsr pten
@bad:   lda bad
        sta num
        lda bad+1
        sta num+1
        lda #0
        sta num+2
        lda #6
        jsr pnum
        lda fflag
        bne :+
        rts
:       lda #' '
        jsr out
        jsr out
        lda #'+'
        jsr out
        lda fidx
        sta num
        lda fidx+1
        sta num+1
        lda #0
        sta num+2
        lda #4
        jsr pnum
        PRINT " GOT "
        lda fgot
        jsr phex
        PRINT " WANT "
        lda fwant
        jsr phex
        lda fgot
        cmp fwant
        beq @t
        cmp fprev
        bne :+
        PRINT " =PREV"
        rts
:       cmp fnext
        bne @t
        PRINT " =NEXT"
@t:     rts

; ---------------------------------------------------------------------------
title:  lda #0
        jsr at
        PRINT "VDCPROBE 1 - WHAT THE VDC DOES AFTER A CPU ACCESS.  VDC VERSION "
        lda ver
        ora #'0'
        jsr out
        PRINT ", CPU 2 MHZ"
        rts

labels: lda #1
        jsr at
        PRINT "STATUS BIT 7 AFTER ONE ACCESS, READ EVERY 8 CYCLES:   . READY   # BUSY"
        lda #2
        jsr at
        PRINT "US AFTER: 2         42        82        122       162       202       242"
        lda #12
        jsr at
        PRINT "1024 WRITES, POLLING    GAP US US/BYTE WRONG  FIRST WRONG BYTE"
        lda #24
        jsr at
        PRINT "GAP: FROM A WRITE TO THE NEXT LOOK AT READY.   SPACE: AGAIN, RESET: LEAVE"
        rts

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

; Wait for status bit 5 to become want ($00 display rows, $20 blank).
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
        lda #7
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
        lda #0                  ; white rows: the titles
        jsr wrow80
        lda #1
        jsr wrow80
        lda #2
        jsr wrow80
        lda #12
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
:       lda #$0F
        jsr sw31
        dex
        bne :-
        rts

; the text to the screen, the slow way
show:   lda #<TXT
        sta ptr
        lda #>TXT
        sta ptr+1
        lda #0
        sta va
        sta va+1
        lda #25
        sta tmp
@r:     jsr sad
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
        clc
        lda va
        adc #80
        sta va
        bcc :+
        inc va+1
:       dec tmp
        bne @r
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

pten:   sec                     ; num / 10 with one decimal, in A places
        sbc #1
        sta w
        jsr udec
        lda #8
        sec
        sbc w
        tax
        lda #0
        sta seen
@l:     cpx #7
        bne :+
        lda #'.'
        jsr out
:       lda DIG,x
        cpx #6
        bcs @p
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

phex:   pha
        lsr a
        lsr a
        lsr a
        lsr a
        jsr @d
        pla
        and #$0F
@d:     cmp #10
        bcc :+
        sbc #9                  ; A-F: screen codes 1-6
        jmp out
:       ora #'0'
        jmp out

; ---------------------------------------------------------------------------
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
tadd:   clc
        lda tsum
        adc res
        sta tsum
        lda tsum+1
        adc res+1
        sta tsum+1
        bcc :+
        inc tsum+2
:       rts
