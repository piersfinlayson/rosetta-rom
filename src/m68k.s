.cpu m68k

; The reset address is $001B08 because the 1802 and 2650 run its bytes too.
.org $1B08
m68k_start::
    bra.w m68k_main

.section m68k
.org $1D24
m68k_main:
    lea $20000, a0      ; the QL's RAM. On an Amiga this is still ROM
    move.w #$2A95, (a0)
    cmp.w #$2A95, (a0)
    bne.w amiga

; ---- Sinclair QL, 512x256 in four colours with everything doubled ----

.section ql
    lea $30000, sp
    clr.b $18063        ; mode 4, screen at $20000
    move.w #$3FFF, d0
.clear:
    clr.w (a0)+
    dbra d0, .clear
    lea ql_putc(pc), a4
    lea $20000+12, a5
    lea name_ql(pc), a6
    move.w #16*128-2*2*COLS, d7
    lea nothing(pc), a3
    move.l #21000, d6
    bra.s play

ql_putc:
    move.w d0, d1
    bsr.w glyph
    lea ql_colours(pc), a2
    move.b 0(a2,d1.w), d3   ; bit 0 is red, bit 1 is green
    moveq #7, d2
.line:
    move.b (a1)+, d0
    moveq #1, d5            ; left half then right half
.half:
    moveq #3, d4
    moveq #0, d1
.pixel:
    lsl.w #2, d1
    lsl.b #1, d0
    bcc.s .blank
    addq.w #3, d1
.blank:
    dbra d4, .pixel
    moveq #0, d4
    btst #1, d3
    beq.s .no_green
    move.b d1, d4
.no_green:
    lsl.w #8, d4
    btst #0, d3
    beq.s .no_red
    move.b d1, d4
.no_red:
    move.w d4, 128(a0)
    move.w d4, (a0)+
    dbra d5, .half
    lea 256-4(a0), a0
    dbra d2, .line
    lea 4-8*256(a0), a0
nothing:
    rts

ql_colours:
    .byte 0, 2, 3, 2, 0, 1, 0, 0, 0, 0, 3, 1, 0, 3, 3, 2

; ---- Shared by both ----

; a3 = sound, a4 = putc, a5 = screen, a6 = name, d7 = row skip
; d6 = delay loops in a quaver
play:
    lea tune(pc), a2
.note:
    moveq #0, d0
    move.b (a2)+, d0
    beq.s play
    move.l a2, -(sp)
    move.w d0, -(sp)
    move.w a2, d3
    and.w #1, d3        ; the beat picks which lights are lit
    lea picture(pc), a1
    move.l a5, a0
    moveq #ROWS-1, d2
.row:
    bsr.s line
    dbra d2, .row
    move.l a6, a1
    bsr.s line
    move.w (sp), d0
    and.w #7, d0
    moveq #1, d1
    jsr (a3)
    move.w (sp)+, d0
    lsr.w #3, d0
.quaver:
    move.l d6, d1
.wait:
    subq.l #1, d1
    bne.s .wait
    subq.w #1, d0
    bne.s .quaver
    moveq #0, d1
    jsr (a3)
    move.l (sp)+, a2
    bra.s .note

; Draw 21 characters from a1 at a0.
line:
    moveq #COLS-1, d4
.col:
    moveq #0, d0
    move.b (a1)+, d0
    move.w d0, d1
    and.w #$FE, d1
    cmp.w #'*', d1
    bne.s .steady
    eor.w d3, d0
.steady:
    movem.l d2-d5/a1-a2, -(sp)
    jsr (a4)
    movem.l (sp)+, d2-d5/a1-a2
    dbra d4, .col
    add.w d7, a0
    rts

; a1 = the glyph for character d0, d1 = its class
glyph:
    move.w d0, d1
    cmp.w #$30, d1
    bcs.s .picture
    moveq #'-', d1
.picture:
    and.w #15, d1
    lsl.w #3, d0
    lea font-$100(pc), a1
    add.w d0, a1
    rts

; ---- Amiga ----

.section amiga
CUSTOM = $DFF000
PLANES = $10000         ; three interleaved bitplanes, 40 bytes a line
COPPER = $8000
SAMPLE = $8100

amiga:
    jmp $FC0000+.high   ; out of the copy at 0, which is about to go
.high:
    lea CUSTOM, a6
    move.w #$7FFF, d0
    move.w d0, $9A(a6)
    move.w d0, $96(a6)
    move.b #3, $BFE201
    move.b #2, $BFE001  ; RAM at 0 in place of the ROM
    lea $7000, sp
    lea PLANES, a0
    move.w #3*40*200/4-1, d0
.clear:
    clr.l (a0)+
    dbra d0, .clear
    lea copper_list(pc), a0
    lea COPPER, a1
    moveq #(copper_end-copper_list)/2-1, d0
.copper:
    move.w (a0)+, (a1)+
    dbra d0, .copper
    move.w #$7F80, SAMPLE
    move.l #COPPER, $80(a6)
    move.w d0, $88(a6)
    move.w #$83C0, $96(a6)
    lea amiga_putc(pc), a4
    lea PLANES+32*120+9, a5
    move.w #8*120-COLS, d7
    lea amiga_sound(pc), a3
    lea name_amiga(pc), a6
    move.l #66000, d6
    bra.w play

copper_list:
    .word $00E0, hi16(PLANES), $00E2, PLANES & $FFFF
    .word $00E4, hi16(PLANES), $00E6, PLANES+40 & $FFFF
    .word $00E8, hi16(PLANES), $00EA, PLANES+80 & $FFFF
    .word $008E, $2C81, $0090, $F4C1, $0092, $0038, $0094, $00D0
    .word $0100, $3200, $0102, 0, $0104, 0, $0108, 80, $010A, 80
    .word $0180, $000, $0182, $0A2, $0184, $FD0, $0186, $F33
    .word $0188, $A52, $018A, $FFF, $018C, $6CF
    .word $FFFF, $FFFE
copper_end:

amiga_putc:
    bsr.w glyph
    lea amiga_colours(pc), a2
    move.b 0(a2,d1.w), d3
    moveq #7, d2
.line:
    move.b (a1)+, d0
    moveq #2, d4
    move.b d3, d5
.plane:
    lsr.b #1, d5
    bcc.s .blank
    move.b d0, (a0)
    bra.s .next
.blank:
    clr.b (a0)
.next:
    lea 40(a0), a0
    dbra d4, .plane
    dbra d2, .line
    lea 1-8*120(a0), a0
    rts

amiga_colours:
    .byte 0, 1, 5, 1, 0, 4, 0, 0, 0, 0, 2, 3, 0, 5, 6, 1

; Start note d0 if d1 is 1, and stop if it is 0.
amiga_sound:
    lea CUSTOM, a0
    tst.w d1
    beq.s .stop
    move.l #SAMPLE, $A0(a0)
    move.w #1, $A4(a0)
    add.w d0, d0
    lea paula_pitches(pc), a1
    move.w 0(a1,d0.w), $A6(a0)
    move.w #40, $A8(a0)
    move.w #$8201, $96(a0)
    rts
.stop:
    move.w #1, $96(a0)
    rts
paula_pitches:
    .word 6039, 5380, 4793, 4524, 4031, 3591, 3389, 3019
