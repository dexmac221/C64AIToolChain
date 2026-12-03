; xmas.s - the 2026 Christmas demo, written for a real Commodore 64 / SX-64
;
; A multicolour bitmap (tree, sky, village), snow from the eight hardware
; sprites used again and again down the screen, a scroll text in the two
; bottom rows, lights that twinkle by colour RAM alone, and a SID medley.
;
; Nothing here needs cycle-exact timing, so nothing depends on how a
; particular machine's raster interrupts jitter:
;
;  * snow: every sprite is a "lane" that falls at its own speed and shows
;    four flakes-sprites 64 lines apart. A sprite is moved to its next
;    position 23 lines after the previous one started, 41 lines before
;    the next one is due, so an interrupt may be late by 40 lines and
;    nothing shows. Never more than eight sprites on a line.
;  * scroll text: the only register written mid-screen is $D016, during
;    line 234, the last line of row 22, which the picture keeps black:
;    whatever cycle the write lands on, nothing visible moves.
;  * everything else happens in the bottom border (line 252) or in the
;    main loop.
;
; Memory, with $01 = $35 (no BASIC, no KERNAL):
;   $0801-        this program
;   $BE00/$BF00   the two event buffers (one shown, one being written)
;   $C000-$C3E7   screen RAM: the bitmap's colours; $C3F8 sprite pointers
;   $C400-$C6FF   the snowflake sprites (pointers 16-27)
;   $E000-$FF3F   the bitmap; rows 23-24 ($FCC0-) are the scroll text
;   $D800         colour RAM

.export _xmas_main
.exportzp zg
.import snd_init, snd_tune, snd_play
.import scroll_shift, scroll_newcol
.include "xmas_assets.inc"

SCREEN  = $c000
SPRPTR  = $c3f8
SPRDATA = $c400
BITMAP  = $e000
COLRAM  = $d800
EVA     = $be00                 ; event buffers, page aligned
EVB     = $bf00

; fields of an event buffer
E_LINE  = $00                   ; raster line of the event (24 + split + frame)
E_K     = $20                   ; sprite 0-7, $80 the split, $81 the frame
E_Y     = $40
E_X     = $60
E_M     = $80                   ; X bit 8
E_P     = $a0                   ; sprite pointer
F_Y     = $c0                   ; each sprite's first position in the frame
F_X     = $c8
F_P     = $d0
F_MSB   = $d8                   ; $D010 for the first positions

SPLIT_LINE = 233                ; the split interrupt...
SPLIT_WAIT = 234                ; ...writes during this (black) line
FRAME_LINE = 252                ; the frame interrupt, in the lower border
VIC_D011   = $3b                ; bitmap, display on, 25 rows, YSCROLL 3

T_MISS      = $0350             ; telemetry: frames the snow did not move

.segment "ZEROPAGE"
zs:      .res 2                 ; source pointer
zd:      .res 2                 ; destination pointer
zg:      .res 2                 ; the glyph going into the scroll text
zt:      .res 2                 ; the scroll text
zc:      .res 2                 ; a colour RAM cell
t0:      .res 1
t1:      .res 1
t2:      .res 1
t3:      .res 1
rnd:     .res 2

.segment "BSS"
frame:      .res 2
frame_flag: .res 1
ready:      .res 1
live_hi:    .res 1
ev_i:       .res 1
msb_cur:    .res 1
xs_cur:     .res 1
shift_due:  .res 1
scrolling:  .res 1
half:       .res 1
is_ntsc:    .res 1
ntsc_c:     .res 1
fading:     .res 1
fade_lv:    .res 1
fade_sub:   .res 1
bulb_ci:    .res 32
bulb_mode:  .res 1
bulb_ph:    .res 1
glint_i:    .res 1
ph:         .res 1             ; frame & 3 of this pass of the main loop
fade_scr:   .res 256

lane_flo:   .res 8
lane_base:  .res 8
lane_q:     .res 8
lane_yf:    .res 8
lane_ord:   .res 8
inst_xl:    .res 32
inst_xh:    .res 32
inst_ph:    .res 32
inst_img:   .res 32
inst_cxl:   .res 32             ; x with the sway, low byte
inst_cxh:   .res 32             ; ...and bit 8
inst_lay:   .res 32             ; the layer of each flake-sprite
sw_lo:      .res 3
sw_hi:      .res 3

.segment "RODATA"
; the snow: 3 far lanes, 3 middle, 2 near
lane_layer: .byte 0, 0, 0, 1, 1, 1, 2, 2
lane_slo:   .byte $58, $64, $6c, $b0, $c4, $d8, $40, $68
lane_shi:   .byte $00, $00, $00, $00, $00, $00, $01, $01
lane_col:   .byte 12, 12, 12, 15, 15, 15, 1, 1
layer_img:  .byte 16, 20, 24      ; pointer of the layer's first image
layer_ofs:  .byte 0, 64, 128      ; its sway table
sw_rlo:     .byte $30, $50, $78   ; how fast each layer sways
bit_tab:    .byte $01, $02, $04, $08, $10, $20, $40, $80
nbit_tab:   .byte $fe, $fd, $fb, $f7, $ef, $df, $bf, $7f
; the lights' colours
bulb_pal:   .byte 2, 7, 14, 10, 1, 3, 8, 4
star_seq:   .byte 7, 7, 7, 7, 15, 1, 1, 1, 15, 7, 7, 7, 7, 7, 7, 7
ray_seq:    .byte 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 11, 12, 15, 1
            .byte 1, 1, 15, 12, 11, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0
sky_pal:    .byte 1, 1, 15, 15, 12, 11, 0, 7
win_pal:    .byte 7, 7, 7, 8, 7, 0, 7, 8
t0_glint:   .byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7
            .byte 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 7, 15, 1, 1, 15, 7
t1_glint:   .byte 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8
            .byte 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 10, 7, 1, 7, 10
; the scroll text: top colour (screen RAM, high nybble) and bottom colour
; (colour RAM), a pair every letter
scr_top:    .byte 1, 7, 13, 3, 14, 10, 7, 15
scr_bot:    .byte 15, 8, 5, 14, 6, 2, 10, 12

.segment "CODE"

; ======================================================================
_xmas_main:
        sei
        lda #$35
        sta $01
        lda #<nmi_rti
        sta $fffa
        lda #>nmi_rti
        sta $fffb
        lda #<irq_frame
        sta $fffe
        lda #>irq_frame
        sta $ffff
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #0
        sta $d01a
        sta $d015
        sta $d020
        sta $d021
        lda #$ff
        sta $d019
        lda #VIC_D011 & $ef     ; display off while we build
        sta $d011
        lda $dd02               ; VIC bank 3: $C000-$FFFF
        ora #$03
        sta $dd02
        lda $dd00
        and #$fc
        sta $dd00
        lda #$08                ; screen $C000, bitmap $E000
        sta $d018
        lda #$10                ; multicolour, 38 columns, no fine scroll
        sta $d016
        jsr clear_colours
        jsr unpack_bitmap
        jsr copy_sprites
        jsr detect_pal
        lda #$2d                ; any seed but zero
        sta rnd
        lda #$71
        sta rnd+1
        lda #0
        sta T_MISS
        sta T_MISS+1
        jsr snd_init
        lda #1
        jsr snd_tune
        jsr snow_init
        jsr ev_init
        lda #>EVA
        sta live_hi
        jsr patch_live
        jsr snow_frame          ; into EVB, which the first frame
        lda #1                  ; interrupt will show
        sta ready
        sta fading
        lda #0
        sta fade_lv
        sta fade_sub
        sta frame_flag
        sta xs_cur
        sta scrolling
        sta half
        lda #<scroll_text
        sta zt
        lda #>scroll_text
        sta zt+1
        lda #FRAME_LINE
        sta $d012
        lda #1
        sta $d01a
        lda #$ff
        sta $d019
        cli
        lda #$ff
        sta $d015
        jsr wait_frame
        lda #VIC_D011
        sta $d011
        jmp main_go             ; (that frame has begun: no waiting)

; ---------------------------------------------------------- main loop
main:   jsr wait_frame
main_go:
        lda frame
        and #3
        sta ph
        lda shift_due           ; the scroll text's cell step first: it must
        beq @nosh               ; be done before the beam reaches the text
        jsr scroll_step
        lda #0
        sta shift_due
@nosh:  jsr snow_frame          ; then the snow: its events must be ready
        lda #1                  ; by the next frame interrupt
        sta ready
        lda fading
        beq @live
        jsr fade_step
        jmp main
@live:  lda ph                  ; the cell step's frame has no time left
        cmp #1
        beq main
        jsr twinkle
        jsr scroll_colours
        jmp main

wait_frame:
:       lda frame_flag
        beq :-
        lda #0
        sta frame_flag
        rts

nmi_rti:
        rti

; ======================================================================
; the frame interrupt, line 252: the snow's first positions, the scroll
; text's fine scroll, the music
irq_frame:
        pha
        txa
        pha
        tya
        pha
        lda #$01
        sta $d019
irq_frame_body:
        lda #$10                ; the picture: no fine scroll
        sta $d016
        lda ready               ; a new set of events?
        bne :+
        inc T_MISS              ; (telemetry: the main loop was late)
        bne ir_keep
        inc T_MISS+1
        jmp ir_keep
:
        lda #0
        sta ready
        lda live_hi
        eor #1
        sta live_hi
        jsr patch_live
ir_keep:  ldx #7
ir_first: txa
        asl a
        tay
pfy = *          ; (patched by patch_live)
        lda EVA+F_Y,x
        sta $d001,y
pfx = *          ; (patched by patch_live)
        lda EVA+F_X,x
        sta $d000,y
pfp = *          ; (patched by patch_live)
        lda EVA+F_P,x
        sta SPRPTR,x
        dex
        bpl ir_first
pfm = *          ; (patched by patch_live)
        lda EVA+F_MSB
        sta msb_cur
        sta $d010
        lda scrolling           ; the scroll text's fine scroll for the
        beq ir_music              ; next frame, 2 pixels a frame: 6 4 2 0;
        lda frame               ; at 6 the main loop moves the bitmap one
        eor #3                  ; cell. It follows the frame count, so the
        and #3                  ; cell step always runs when frame & 3 = 1,
        asl a                   ; never with the text colours (3) or the
        sta xs_cur              ; title glint (0, 2): together they would
        cmp #6                  ; not fit in one frame
        bne ir_music
        inc shift_due
ir_music: lda is_ntsc             ; 60 Hz: skip every sixth tick
        beq ir_play
        inc ntsc_c
        lda ntsc_c
        cmp #6
        bcc ir_play
        lda #0
        sta ntsc_c
        beq ir_noplay
ir_play:  jsr snd_play
ir_noplay:
        inc frame
        bne :+
        inc frame+1
:       lda #1
        sta frame_flag
        lda #0
        sta ev_i
        jmp ev_run

; an event interrupt: one or more sprites move to their next position
irq_ev:
        pha
        txa
        pha
        tya
        pha
        lda #$01
        sta $d019
ev_run: ldx ev_i
        lda $d011               ; lines 256 and up: all of the next frame
        bmi ir_later              ; is still ahead
        lda $d012
        cmp #FRAME_LINE - 2     ; just after the frame interrupt: likewise
        bcs ir_later
        adc #1
pel1 = *          ; (patched by patch_live)
        cmp EVA+E_LINE,x
        bcc ir_later              ; more than a line away: wait for it
pek1 = *          ; (patched by patch_live)
        lda EVA+E_K,x
        bmi ir_special
        tay
pep = *          ; (patched by patch_live)
        lda EVA+E_P,x
        sta SPRPTR,y
pem = *          ; (patched by patch_live)
        lda EVA+E_M,x
        beq ir_lo
        lda msb_cur
        ora bit_tab,y
        bne ir_msb
ir_lo:    lda msb_cur
        and nbit_tab,y
ir_msb:   sta msb_cur
        sta $d010
        tya
        asl a
        tay
pey = *          ; (patched by patch_live)
        lda EVA+E_Y,x
        sta $d001,y
pex = *          ; (patched by patch_live)
        lda EVA+E_X,x
        sta $d000,y
        inx
        stx ev_i
        jmp ev_run
ir_special:
        cmp #$80
        bne ir_frm
ir_w:     lda $d012               ; the split: wait for the black line,
        cmp #SPLIT_WAIT         ; then the scroll text's fine scroll
        bcc ir_w
        lda xs_cur
        ora #$10
        sta $d016
        inx
        stx ev_i
        jmp ev_run
ir_frm: jmp irq_frame_body      ; (only if we were very late)
ir_later:
pek2 = *          ; (patched by patch_live)
        lda EVA+E_K,x
        bmi ir_spl
pel2 = *          ; (patched by patch_live)
        lda EVA+E_LINE,x        ; a snow event waits for the end of its
        cmp #208                ; 16-line band (8 near the bottom, to be
        bcs ir_b8               ; done before the split): one interrupt
        ora #15                 ; for all the events in it (they have 41
        bne ir_setl             ; lines of slack)
ir_b8:  ora #7
ir_setl: sta $d012
        jmp ir_vev
ir_spl: cmp #$81
        beq ir_vf
        lda #SPLIT_LINE
        sta $d012
ir_vev: lda #<irq_ev
        sta $fffe
        lda #>irq_ev
        sta $ffff
        jmp ir_exit
ir_vf:    lda #FRAME_LINE
        sta $d012
        lda #<irq_frame
        sta $fffe
        lda #>irq_frame
        sta $ffff
ir_exit:  pla
        tay
        pla
        tax
        pla
        rti

; point every read of the shown event buffer at live_hi
patch_live:
        lda live_hi
        sta pfy+2
        sta pfx+2
        sta pfp+2
        sta pfm+2
        sta pel1+2
        sta pek1+2
        sta pep+2
        sta pem+2
        sta pey+2
        sta pex+2
        sta pel2+2
        sta pek2+2
        rts

; the two fixed entries at the end of both buffers
ev_init:
        ldx #1
@b:     lda ev_pages,x
        sta zd+1
        lda #0
        sta zd
        ldy #E_LINE + 24
        lda #SPLIT_LINE
        sta (zd),y
        ldy #E_K + 24
        lda #$80
        sta (zd),y
        ldy #E_LINE + 25
        lda #FRAME_LINE
        sta (zd),y
        ldy #E_K + 25
        lda #$81
        sta (zd),y
        dex
        bpl @b
        rts
ev_pages: .byte >EVA, >EVB

; ======================================================================
; snow
snow_init:
        ldx #7
@l:     jsr rand
        sta lane_base,x
        lda #0
        sta lane_flo,x
        lda lane_base,x
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        sta lane_q,x
        txa
        sta lane_ord,x
        lda #0                  ; black until the fade brings it up
        sta $d027,x
        dex
        bpl @l
        lda #0
        sta $d01b               ; flakes in front of the picture
        sta $d01c               ; hires
        sta $d017
        sta $d01d
        lda #0
        sta xc_half
        ldy #31
@i:     tya
        lsr a
        lsr a
        tax
        lda lane_layer,x
        sta inst_lay,y
        jsr new_flake
        jsr xc_one
        dey
        bpl @i
        rts

; a flake-sprite starts again at the top: Y = instance (lane*4 + n)
new_flake:
        jsr rand                ; x: 12..330
        sta t0
        jsr rand
        and #63
        clc
        adc #12
        adc t0
        sta inst_xl,y
        lda #0
        adc #0
        sta inst_xh,y
        jsr rand
        sta inst_ph,y
        tya
        lsr a
        lsr a
        tax
        lda lane_layer,x
        tax
        jsr rand
        and #3
        clc
        adc layer_img,x
        sta inst_img,y
        rts

; the next frame's sprite positions and events, into the buffer not shown.
; Every store into that buffer is absolute,X; their high bytes are set here.
snow_frame:
        lda live_hi
        eor #1
        sta wfy+2
        sta wfx+2
        sta wfp+2
        sta wfm+2
        sta w1x+2
        sta w1m+2
        sta w1p+2
        sta w1k+2
        sta w1y+2
        sta w1l+2
        sta w2x+2
        sta w2m+2
        sta w2p+2
        sta w2k+2
        sta w2y+2
        sta w2l+2
        sta w3x+2
        sta w3m+2
        sta w3p+2
        sta w3k+2
        sta w3y+2
        sta w3l+2
        ldx #2                  ; the layers' sway clocks
sf_sw:  clc
        lda sw_lo,x
        adc sw_rlo,x
        sta sw_lo,x
        bcc :+
        inc sw_hi,x
:       dex
        bpl sf_sw
        ldx #7                  ; every lane falls
sf_lane:  clc
        lda lane_flo,x
        adc lane_slo,x
        sta lane_flo,x
        lda lane_base,x
        adc lane_shi,x
        sta lane_base,x
        and #63
        sta lane_yf,x
        lda lane_base,x
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        cmp lane_q,x
        beq sf_same
        sta lane_q,x            ; a flake-sprite left at the bottom and is
        lda #4                  ; now the lane's first, at the top
        sec
        sbc lane_q,x
        and #3
        sta t0
        txa
        asl a
        asl a
        ora t0
        tay
        stx t1
        jsr new_flake
        jsr xc_one              ; its x at once (the others: below)
        ldx t1
sf_same:  dex
        bpl sf_lane
        ; the lanes in order of their first flake's height (insertion
        ; sort; from frame to frame the order hardly changes)
        ldx #1
sf_sort:  lda lane_ord,x
        sta t0                  ; the lane being placed
        tay
        lda lane_yf,y
        sta t1                  ; ...and its height
        txa
        tay
sf_ins:   dey
        bmi sf_put
        lda lane_ord,y
        sta t2
        stx t3
        tax
        lda lane_yf,x
        ldx t3
        cmp t1
        bcc sf_put
        beq sf_put
        lda t2                  ; higher: move it up one place
        sta lane_ord+1,y
        jmp sf_ins
sf_put:   iny
        lda t0
        sta lane_ord,y
        inx
        cpx #8
        bne sf_sort
        ; the flakes' x with their sway: half of them, the halves in
        ; turn, on every frame but the cell step's (a layer's sway moves
        ; one step every 2-5 frames)
        lda ph
        cmp #1
        beq sf_noxc
        lda xc_half
        eor #16
        sta xc_half
        tay
        clc
        adc #16
        sta sf_end
sf_xc:  jsr xc_one
        iny
        cpy sf_end
        bne sf_xc
sf_noxc:
        ; emit, lane by lane in order of height: rank r = 0..7 gives the
        ; events r, r+8, r+16 (slots 1-3; they come out sorted, as the
        ; slots cover separate bands of lines)
        lda #0
        sta msb_acc
        ldx #7
sf_rank:
        stx rank
        lda lane_ord,x
        sta lane_k
        tax                     ; X = the lane
        lda lane_yf,x
        sta yf
        lda #4
        sec
        sbc lane_q,x
        and #3
        sta t0
        txa
        asl a
        asl a
        ora t0
        tay                     ; Y = its flake-sprite in slot 0
        lda yf                  ; slot 0: the first position, set by the
wfy:    sta EVA+F_Y,x           ; frame interrupt
        lda inst_cxl,y
wfx:    sta EVA+F_X,x
        lda inst_img,y
wfp:    sta EVA+F_P,x
        lda inst_cxh,y
        beq :+
        lda msb_acc
        ora bit_tab,x
        sta msb_acc
:       ldx rank
        lda next4,y             ; slot 1: the lane's next flake-sprite
        tay
        lda inst_cxl,y
w1x:   sta EVA+E_X,x
        lda inst_cxh,y
w1m:   sta EVA+E_M,x
        lda inst_img,y
w1p:   sta EVA+E_P,x
        lda lane_k
w1k:   sta EVA+E_K,x
        lda yf
        clc
        adc #64
w1y:   sta EVA+E_Y,x
        sec                     ; the event: 23 lines after the previous
        sbc #64 - 23            ; flake-sprite of this sprite started
w1l:   sta EVA+E_LINE,x
        txa
        ora #8
        tax
        lda next4,y             ; slot 2: the lane's next flake-sprite
        tay
        lda inst_cxl,y
w2x:   sta EVA+E_X,x
        lda inst_cxh,y
w2m:   sta EVA+E_M,x
        lda inst_img,y
w2p:   sta EVA+E_P,x
        lda lane_k
w2k:   sta EVA+E_K,x
        lda yf
        clc
        adc #128
w2y:   sta EVA+E_Y,x
        sec                     ; the event: 23 lines after the previous
        sbc #64 - 23            ; flake-sprite of this sprite started
w2l:   sta EVA+E_LINE,x
        txa
        eor #$18
        tax
        lda next4,y             ; slot 3: the lane's next flake-sprite
        tay
        lda inst_cxl,y
w3x:   sta EVA+E_X,x
        lda inst_cxh,y
w3m:   sta EVA+E_M,x
        lda inst_img,y
w3p:   sta EVA+E_P,x
        lda lane_k
w3k:   sta EVA+E_K,x
        lda yf
        clc
        adc #192
w3y:   sta EVA+E_Y,x
        sec                     ; the event: 23 lines after the previous
        sbc #64 - 23            ; flake-sprite of this sprite started
w3l:   sta EVA+E_LINE,x
        ldx rank
        dex
        bmi :+
        jmp sf_rank
:       lda msb_acc
wfm:    sta EVA+F_MSB
        rts

; Y = a flake-sprite: its x with the sway of its layer, into inst_cx*
; (keeps Y)
xc_one: ldx inst_lay,y
        lda inst_ph,y
        clc
        adc sw_hi,x
        and #63
        ora layer_ofs,x
        tax
        lda sway_tab,x
        bmi xc_neg
        clc
        adc inst_xl,y
        sta inst_cxl,y
        lda inst_xh,y
        adc #0
        and #1
        sta inst_cxh,y
        rts
xc_neg: clc
        adc inst_xl,y
        sta inst_cxl,y
        lda inst_xh,y
        adc #$ff
        and #1
        sta inst_cxh,y
        rts

.segment "RODATA"
next4:  .repeat 32, i           ; the next flake-sprite of the same lane
        .byte (i & $1c) | ((i + 1) & 3)
        .endrepeat
.segment "CODE"

.segment "BSS"
msb_acc: .res 1
rank:    .res 1
lane_k:  .res 1
yf:      .res 1
sf_end:  .res 1
xc_half: .res 1
.segment "CODE"

; ======================================================================
; the scroll text
scroll_step:
        jsr scroll_shift
        lda half
        bne @second
        ldy #0
        lda (zt),y
        cmp #$ff
        bne :+
        lda #<scroll_text
        sta zt
        lda #>scroll_text
        sta zt+1
        lda (zt),y
:       tax
        lda #<glyph_data
        clc
        adc glyph_lo,x
        sta zg
        lda #>glyph_data
        adc glyph_hi,x
        sta zg+1
        ldy #0
        jsr scroll_newcol
        lda #1
        sta half
        rts
@second:
        ldy #16
        jsr scroll_newcol
        lda #0
        sta half
        inc zt
        bne :+
        inc zt+1
:       rts

; the scroll text's colours: a pair per letter, drifting along. Every
; fourth frame, on the one that is otherwise free (frame & 3 = 3)
scroll_colours:
        lda frame
        and #3
        cmp #3
        bne @r
        lda frame
        lsr a
        lsr a
        lsr a
        sta t0                  ; the drift
        ldx #39
@c:     txa
        lsr a
        clc
        adc t0
        and #7
        tay
        lda scr_top,y
        asl a
        asl a
        asl a
        asl a
        ora #11                 ; the shadow: dark grey
        sta SCREEN + 23 * 40,x
        sta SCREEN + 24 * 40,x
        lda scr_bot,y
        sta COLRAM + 23 * 40,x
        sta COLRAM + 24 * 40,x
        dex
        bpl @c
@r:     rts

; ======================================================================
; the fade-in, eight levels of 18 sub-steps, one a frame, each small
; enough to share the frame with the snow: the level's table in two
; halves, then eight eighths of screen RAM and eight of colour RAM
fade_step:
        lda fade_sub
        cmp #2
        bcs @apply
        tax
        bne :+
        inc fade_lv             ; level 1..8
:       lda fade_lv
        asl a
        asl a
        asl a
        asl a
        sta t3                  ; its fade_tab row
        txa                     ; half 0: entries 0-127, half 1: 128-255
        beq :+
        ldx #128
:       ; fade_scr[x] = faded high nybble | faded low nybble
@h:     txa
        lsr a
        lsr a
        lsr a
        lsr a
        clc
        adc t3
        tay
        lda fade_tab,y
        asl a
        asl a
        asl a
        asl a
        sta t1
        ldy t3
@l:     lda fade_tab,y
        ora t1
        sta fade_scr,x
        iny
        inx
        txa
        and #15
        bne @l
        txa
        and #127
        bne @h
        lda fade_sub
        bne :+
        jmp @done
:       ldx #7                  ; with the second half, the snow's colours
@sp:    lda lane_col,x
        clc
        adc t3
        tay
        lda fade_tab,y
        sta $d027,x
        dex
        bpl @sp
        jmp @done
@apply: cmp #10
        bcs @col
        sbc #1                  ; sub 2..9: an eighth of screen RAM (C clear: -2)
        tax
        lda #<screen_src
        clc
        adc eighth_lo,x
        sta zs
        lda #>screen_src
        adc eighth_hi,x
        sta zs+1
        lda #<SCREEN
        clc
        adc eighth_lo,x
        sta zd
        lda #>SCREEN
        adc eighth_hi,x
        sta zd+1
        ldy #124
@s:     lda (zs),y
        tax
        lda fade_scr,x
        sta (zd),y
        dey
        bpl @s
        jmp @done
@col:   sbc #10                 ; sub 10..17: an eighth of colour RAM
        tax
        lda #<colour_src
        clc
        adc eighth_lo,x
        sta zs
        lda #>colour_src
        adc eighth_hi,x
        sta zs+1
        lda #<COLRAM
        clc
        adc eighth_lo,x
        sta zd
        lda #>COLRAM
        adc eighth_hi,x
        sta zd+1
        lda fade_lv
        asl a
        asl a
        asl a
        asl a
        sta t3
        ldy #124
@k:     lda (zs),y
        clc
        adc t3
        tax
        lda fade_tab,x
        sta (zd),y
        dey
        bpl @k
@done:  inc fade_sub
        lda fade_sub
        cmp #18
        bcc @r2
        lda #0
        sta fade_sub
        lda fade_lv
        cmp #8
        bcc @r2
        lda #0                  ; done: the lights and the text take over
        sta fading
        lda #1
        sta scrolling
        ldx #N_BULB - 1
@b:     lda bulb_col,x
        and #7
        sta bulb_ci,x
        dex
        bpl @b
@r2:    rts

.segment "RODATA"
eighth_lo:  .repeat 8, i
            .byte <(i * 125)
            .endrepeat
eighth_hi:  .repeat 8, i
            .byte >(i * 125)
            .endrepeat
.segment "CODE"

; ======================================================================
; the twinkling: lights, star, rays, sky, windows, title
.macro SETCOL lo, hi            ; A = colour, X = index into lo/hi
        pha
        lda lo,x
        sta zc
        lda hi,x
        sta zc+1
        pla
        ldy #0
        sta (zc),y
.endmacro

twinkle:
        ; -- the lights: three moods, each for about ten seconds
        lda frame+1
        lsr a
@mod3:  cmp #3
        bcc :+
        sbc #3
        jmp @mod3
:       sta bulb_mode
        cmp #1
        beq @chase
        cmp #2
        beq @alt
        ; mood 0: two lights change colour each frame, at random
        jsr bulb_random
        jsr bulb_random
        jmp @star
@chase: lda frame               ; mood 1: the colours run along the garlands
        and #3
        bne @star
        lda frame
        lsr a
        lsr a
        sta t1
        ldx #N_BULB - 1
@ch:    txa
        clc
        adc t1
        and #7
        tay
        lda bulb_pal,y
        SETCOL bulb_lo, bulb_hi
        dex
        bpl @ch
        jmp @star
@alt:   lda frame               ; mood 2: red and yellow, blinking in turn
        and #15
        bne @star
        lda frame
        lsr a
        lsr a
        lsr a
        lsr a
        and #1
        sta t1
        ldx #N_BULB - 1
@al:    txa
        eor t1
        and #1
        tay
        lda alt_pal,y
        SETCOL bulb_lo, bulb_hi
        dex
        bpl @al
@star:  ; -- the star breathes, its rays flash
        lda frame
        and #3
        bne @rays
        lda frame
        lsr a
        lsr a
        and #15
        tay
        lda star_seq,y
        ldx #N_STAR - 1
:       SETCOL star_lo, star_hi
        dex
        bpl :-
@rays:  lda frame
        and #1
        bne @sky
        lda frame
        lsr a
        and #31
        tay
        lda ray_seq,y
        ldx #N_RAY - 1
:       SETCOL ray_lo, ray_hi
        dex
        bpl :-
@sky:   ; -- a star of the sky changes every other frame
        lda frame
        and #1
        bne @win
        lda #N_SKY
        jsr rand_below
        tax
        jsr rand
        and #7
        tay
        lda sky_pal,y
        SETCOL sky_lo, sky_hi
@win:   ; -- now and then a window goes dark or lights up
        lda frame
        and #31
        bne @bauble
        lda #N_WINDOW
        jsr rand_below
        tax
        jsr rand
        and #7
        tay
        lda win_pal,y
        SETCOL window_lo, window_hi
@bauble:; -- a bauble catches the light
        lda frame
        and #7
        bne @title
        ldx glint_i             ; the last one back to its colour
        lda bauble_col,x
        SETCOL bauble_lo, bauble_hi
        lda #N_BAUBLE
        jsr rand_below
        sta glint_i
        tax
        lda #1
        SETCOL bauble_lo, bauble_hi
@title: ; -- a glint runs along the title, every other frame; only the
        ; columns at glint index 24-31 (the glint and its wake) are written
        lda frame
        and #1
        bne @r
        lda frame
        lsr a
        sta t1                  ; where the glint is
        ldy #31
@tk:    sty t3                  ; glint index k: column (k + t1) & 31, and
        tya                     ; that plus 32 if it is on the screen
        clc
        adc t1
        and #31
        sta t2
        jsr @gcol
        lda t2
        clc
        adc #32
        cmp #40
        bcs :+
        sta t2
        jsr @gcol
:       ldy t3
        dey
        cpy #24
        bcs @tk
@r:     rts
@gcol:  ldx t2                  ; t2 = column, t3 = glint index
        lda t0_bycol,x
        bmi :+
        tax
        ldy t3
        lda t0_glint,y
        SETCOL t0_lo, t0_hi
:       ldx t2
        lda t1_bycol,x
        bmi :+
        tax
        ldy t3
        lda t1_glint,y
        SETCOL t1_lo, t1_hi
:       rts

bulb_random:
        lda #N_BULB
        jsr rand_below
        tax
        jsr rand
        and #1
        sec
        adc bulb_ci,x
        and #7
        sta bulb_ci,x
        tay
        lda bulb_pal,y
        SETCOL bulb_lo, bulb_hi
        rts

.segment "RODATA"
alt_pal: .byte 2, 7
.segment "CODE"

; ======================================================================
; helpers

; a 16-bit Galois LFSR; A = a new byte
rand:   lda rnd
        asl a
        rol rnd+1
        bcc :+
        eor #$39
:       sta rnd
        eor rnd+1
        rts

; A = n; returns A = a random number below n
rand_below:
        sta t2
        jsr rand
:       cmp t2
        bcc :+
        sbc t2
        jmp :-
:       rts

; colours all black before the display comes on
clear_colours:
        ldx #0
        lda #0
:       sta SCREEN,x
        sta SCREEN + $100,x
        sta SCREEN + $200,x
        sta SCREEN + $2e8,x
        sta COLRAM,x
        sta COLRAM + $100,x
        sta COLRAM + $200,x
        sta COLRAM + $2e8,x
        inx
        bne :-
        rts

; the bitmap, RLE: $00-$7F n+1 literals, $80-$FF the next byte n-$80+2 times
unpack_bitmap:
        lda #<bitmap_rle
        sta zs
        lda #>bitmap_rle
        sta zs+1
        lda #<BITMAP
        sta zd
        lda #>BITMAP
        sta zd+1
@next:  lda zd+1                ; done at $E000 + 8000 = $FF40
        cmp #>(BITMAP + 8000)
        bne :+
        lda zd
        cmp #<(BITMAP + 8000)
        beq @done
:       ldy #0
        lda (zs),y
        jsr @inc_s
        cmp #$80
        bcs @run
        tax                     ; literals
        inx
@lit:   lda (zs),y
        sta (zd),y
        jsr @inc_s
        jsr @inc_d
        dex
        bne @lit
        beq @next
@run:   and #$7f
        clc
        adc #2
        tax
        lda (zs),y
        jsr @inc_s
@rep:   sta (zd),y
        jsr @inc_d
        dex
        bne @rep
        beq @next
@done:  rts
@inc_s: inc zs
        bne :+
        inc zs+1
:       rts
@inc_d: inc zd
        bne :+
        inc zd+1
:       rts

copy_sprites:
        ldx #0
:       lda sprite_data,x
        sta SPRDATA,x
        lda sprite_data + $100,x
        sta SPRDATA + $100,x
        lda sprite_data + $200,x
        sta SPRDATA + $200,x
        inx
        bne :-
        rts

; PAL (312 lines) or NTSC (262-263)? On PAL the raster passes line $110.
detect_pal:
        lda #0
        sta is_ntsc
        sta ntsc_c
:       lda $d011
        bpl :-                  ; wait for line 256
@hi:    lda $d011
        bpl @ntsc               ; back to line 0 without passing $110
        lda $d012
        cmp #$10
        bcc @hi
        rts
@ntsc:  lda #1
        sta is_ntsc
        rts
