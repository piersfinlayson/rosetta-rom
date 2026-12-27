.cpu mos6502, $E000

; $00 and $01 are the C64's memory port.
src    = $02
dst    = $04
aux    = $06
rows   = $08
phase  = $09
notes  = $0A            ; tune position
machine = $10           ; copy of the machine's description
pos    = machine
name   = machine+2
stride = machine+4
putc   = machine+5
on     = machine+7
off    = machine+9
colour = machine+11     ; page offset from screen to colour RAM
tempo  = machine+12
MACHINE_SIZE = 13

.section mos6502
.org $1305
nmi::
    rti
mos6502_start::
    sei
    cld
    ldx #$FF
    txs
    lda #$10            ; the BBC Master's main memory and I/O. Undefined at
    sta $FE34           ; power-on, and the probes read I/O
    ldx #0
.probe:
    lda probes, x
    sta src
    lda probes+1, x
    sta src+1
    lda #$AA
    jsr .echoes
    bne .next
    lda #$D5
    jsr .echoes
    bne .next
    lda #0
    tay
    sta (src), y
    lda probes+3, x
    sta aux
    lda probes+4, x
    sta aux+1
    jmp (aux)
.next:
    inx
    inx
    inx
    inx
    inx
    cpx #probes_end-probes
    bne .probe
    jmp vic20

; Z is set if A written to (src) reads back at the probe's mirror.
.echoes:
    ldy #0
    sta (src), y
    sta aux
    ldy probes+2, x
    lda (src), y
    cmp aux
    rts

; An address, the distance to its mirror and the machine that has both. The
; VIC-20 is what remains: $8000 is its character ROM.
probes:
    .word $D000
    .byte $40
    .word c64
    .word $1802
    .byte $10
    .word c1541
    .word $D300
    .byte $04
    .word atari
    .word $FE62
    .byte $10
    .word bbc
    .word $FF19
    .byte 0
    .word plus4
    .word $8000
    .byte 0
    .word apple2e
probes_end:

; ---- Shared by every machine ----

; X is the machine's offset in `machines`.
start:
    ldy #0
.copy:
    lda machines, x
    sta machine, y
    inx
    iny
    cpy #MACHINE_SIZE
    bne .copy
play:
    lda #lo(tune)
    sta notes
    lda #hi(tune)
    sta notes+1
next_note:
    ldy #0
    lda (notes), y
    beq play
    inc notes
    bne .same_page
    inc notes+1
.same_page:
    pha
    lda notes
    and #1
    sta phase
    jsr draw
    pla
    pha
    and #7
    tax
    jsr .on
    pla
    lsr a
    lsr a
    lsr a
    jsr wait
    jsr .off
    ldy #20
    jsr wait_short
    jmp next_note
.on:
    jmp (on)
.off:
    jmp (off)

draw:
    ldx #3
.pointers:
    lda .start-1, x
    sta src-1, x
    dex
    bne .pointers
    lda pos
    sta dst
    lda pos+1
    sta dst+1
    ldx #ROWS+1
.row:
    stx rows
    ldy #0
.col:
    lda (src), y
    cmp #'*'
    bcc .steady
    cmp #'+'+1
    bcs .steady
    eor phase
.steady:
    jsr .putc
    iny
    cpy #COLS
    bne .col
    clc
    tya
    adc src
    sta src
    bcc .src_done
    inc src+1
.src_done:
    clc
    lda dst
    adc stride
    sta dst
    bcc .dst_done
    inc dst+1
.dst_done:
    ldx rows
    dex
    beq .done
    cpx #1
    bne .row
    lda name
    sta src
    lda name+1
    sta src+1
    bne .row
.done:
    rts
.start:
    .word picture
    .byte 0
.putc:
    jmp (putc)

; X = the class of character A, as in z80.s
class:
    cmp #$30
    bcc .picture
    lda #'-'
.picture:
    and #15
    tax
    rts

; Wait A quavers.
wait:
    sta rows
.quaver:
    ldy tempo
    jsr wait_short
    dec rows
    bne .quaver
    rts
wait_short:
    ldx #0
.loop:
    nop
    nop
    nop
    dex
    bne .loop
    dey
    bne .loop
    rts

; Copy the font to page A.
copy_font:
    sta dst+1
    ldy #0
    sty dst
.loop:
    lda font, y
    sta (dst), y
    iny
    bne .loop
    inc dst+1
.second:
    lda font+256, y
    sta (dst), y
    iny
    bne .second
    rts

; Clear Y pages from page A to 0, or to X.
clear:
    ldx #0
clear_to_x:
    sta dst+1
    sty rows
    ldy #0
    sty dst
    txa
.loop:
    sta (dst), y
    iny
    bne .loop
    inc dst+1
    dec rows
    bne .loop
    rts

machines:
c64_machine:
    .word $0400+4*40+9, name_c64
    .byte 40
    .word cbm_putc, sid_on, sid_off
    .byte $D4, 60
vic20_machine:
    .word $1E00+3*22, name_vic20
    .byte 22
    .word cbm_putc, vic_on, vic_off
    .byte $78, 66
plus4_machine:
    .word $0C00+4*40+9, name_plus4
    .byte 40
    .word ted_putc, ted_on, ted_off
    .byte $FC, 52
atari_machine:
    .word $0601, name_atari
    .byte 24
    .word atari_putc, pokey_on, pokey_off
    .byte 0, 125
apple2e_machine:
    .word $0400+4*128+9, name_apple2e
    .byte 128
    .word apple2e_putc, speaker, none
    .byte 0, 0
bbc_machine:
    .word $3000+7*640+128+9*16, name_bbc
    .byte 128
    .word bbc_putc, bbc_on, bbc_off
    .byte 0, 88
c1541_machine:
    .word 0, name_c64
    .byte 0
    .word none, led_on, led_off
    .byte 0, 78

; ---- C64, VIC-20, Plus/4 and 16 text screens ----

.section cbm
cbm_putc:
    jsr cbm_cell
    lda cbm_colours, x
    sta (aux), y
none:
    rts
ted_putc:
    jsr cbm_cell
    lda ted_colours, x
    sta (aux), y
    rts

cbm_cell:
    pha
    sec
    sbc #$20
    sta (dst), y
    lda dst
    sta aux
    lda dst+1
    clc
    adc colour
    sta aux+1
    pla
    jmp class

cbm_colours:
    .byte 0, 5, 1, 5, 0, 2, 0, 0, 0, 0, 7, 2, 0, 1, 3, 5
ted_colours:
    .byte 0, $35, $71, $35, 0, $29, 0, 0, 0, 0, $77, $42, 0, $71, $63, $35

; Write (register, value) pairs from src to page dst+1, up to a register of $FF.
registers:
    sta src
    sty src+1
    ldx #0
    stx dst
    ldy #0
.pair:
    lda (src), y
    cmp #$FF
    beq .done
    sta dst
    iny
    lda (src), y
    iny
    sta (dst, x)
    bcc .pair
.done:
    rts

.section c64
c64:
    lda #$20
    jsr copy_font
    lda #$04
    ldy #4
    jsr clear
    lda #$D0
    sta dst+1
    lda #lo(vic2_registers)
    ldy #hi(vic2_registers)
    jsr registers
    lda #$D4
    sta dst+1
    lda #lo(sid_registers)
    ldy #hi(sid_registers)
    jsr registers
    ldx #c64_machine-machines
    jmp start

vic2_registers:
    .byte $11, $1B, $15, 0, $16, $08, $18, $18, $20, 0, $21, 0, $FF
sid_registers:
    .byte $05, $09, $06, $A6, $18, $0F, $FF

sid_on:
    lda sid_pitch_lo, x
    sta $D400
    lda sid_pitch_hi, x
    sta $D401
    lda #$11
    bne sid_gate
sid_off:
    lda #$10
sid_gate:
    sta $D404
    rts

sid_pitch_lo:
    .byte lo(4927), lo(5530), lo(6207), lo(6577)
    .byte lo(7382), lo(8286), lo(8779), lo(9854)
sid_pitch_hi:
    .byte hi(4927), hi(5530), hi(6207), hi(6577)
    .byte hi(7382), hi(8286), hi(8779), hi(9854)

.section vic20
vic20:
    lda #$1C
    jsr copy_font
    lda #$1E
    ldy #2
    jsr clear
    ldx #15
.register:
    lda vic20_registers, x
    sta $9000, x
    dex
    bpl .register
    ldy #0              ; only PAL reaches raster line $120
.raster:
    lda $9004
    cmp #$90
    bcs .pal
    dex
    bne .raster
    iny
    bne .raster
    beq .ntsc
.pal:
    lda #12
    sta $9000
    lda #38
    sta $9001
.ntsc:
    ldx #vic20_machine-machines
    jmp start

vic20_registers:
    .byte 5, 25, $96, $2E, 0, $FF, 0, 0, 0, 0, 0, 0, 0, 0, 0, $08

vic_on:
    lda vic_pitch, x
    sta $900C
    lda #15
    sta $900E
    rts
vic_off:
    lda #0
    sta $900C
    rts
vic_pitch:
    .byte 201, 207, 212, 215, 219, 223, 225, 228

.section plus4
plus4:
    lda #$08
    ldy #8
    jsr clear
    lda #$FF
    sta dst+1
    lda #lo(ted_registers)
    ldy #hi(ted_registers)
    jsr registers
    ldx #plus4_machine-machines
    jmp start

; The font is read straight from this ROM at $E400.
ted_registers:
    .byte $06, $1B, $07, $08, $0A, 0, $12, $04, $13, $E4, $14, $08
    .byte $15, 0, $19, 0, $FF

ted_on:
    lda ted_pitch, x
    sta $FF0E
    cpx #4              ; pitch bits 8 and 9 are 2 or 3
    lda #6
    adc #0
    sta $FF12
    lda #$18
    bne ted_volume
ted_off:
    lda #0
ted_volume:
    sta $FF11
    rts
ted_pitch:
    .byte lo(643), lo(685), lo(722), lo(739)
    .byte lo(770), lo(797), lo(810), lo(834)

; ---- 1541: the drive light flashes the tune ----

.section c1541
c1541:
    lda #8
    sta $1C02
    ldx #c1541_machine-machines
    jmp start
led_on:
    lda #8
    bne led
led_off:
    lda #0
led:
    sta $1C00
    rts

; ---- Apple II Plus and IIe ----

.section apple2e
apple2e:
    sta $C000           ; no 80 column store. The II Plus ignores these three
    sta $C00C           ; 40 columns
    sta $C00E           ; main character set
    lda $C051           ; text
    lda $C054           ; page 1
    lda #$04
    ldy #4
    ldx #$A0
    jsr clear_to_x
    ldx #apple2e_machine-machines
    jmp start

apple2e_putc:
    pha
    tya
    bne .same_row
    lda dst+1           ; every eighth row steps back to a new third
    cmp #8
    bcc .same_row
    lda dst
    sbc #$D8
    sta dst
    lda dst+1
    sbc #3
    sta dst+1
.same_row:
    pla
    cmp #$30
    bcs .text
    jsr class
    lda apple2e_blocks, x
    bcc .out
.text:
    ora #$80
.out:
    sta (dst), y
    rts

; $20 is a solid block.
apple2e_blocks:
    .byte $A0, $DC, $20, $20, $A0, $A3, $A0, $A0
    .byte $A0, $A0, $AA, $AB, $A0, $AD, $AE, $AF

; Plays the whole note then returns to the tune, dropping the return address
; and the note from the stack.
speaker:
    pla
    pla
    pla
    lsr a
    lsr a
    lsr a
    sta rows
    lda speaker_pitch, x
    sta aux
.quaver:
    lda #hi(26000)
    sta aux+1
    lda #lo(26000)
.toggle:
    sta $C030
    ldy aux
.delay:
    nop
    dey
    bne .delay
    sec
    sbc aux
    bcs .toggle
    dec aux+1
    bne .toggle
    dec rows
    bne .quaver
    ldy #20
    jsr wait_short
    jmp next_note
speaker_pitch:
    .byte 244, 218, 193, 182, 162, 144, 136, 120

; ---- Atari 800 and 800XL ----

.section atari
atari:
    lda #0
    tax
.reset:
    sta $D000, x
    sta $D200, x
    sta $D400, x
    inx
    bpl .reset
    lda #$06
    ldy #2
    jsr clear
    lda #$D0
    sta dst+1
    lda #lo(gtia_registers)
    ldy #hi(gtia_registers)
    jsr registers
    lda #$D4
    sta dst+1
    lda #lo(antic_registers)
    ldy #hi(antic_registers)
    jsr registers
    lda #3
    sta $D20F
    ldx #atari_machine-machines
    jmp start

gtia_registers:
    .byte $16, $C6, $17, $1C, $18, $36, $19, $0E, $FF
; The display list and font are read straight from this ROM.
antic_registers:
    .byte $01, 2, $02, lo(display_list), $03, hi(display_list)
    .byte $09, hi(font), $00, $23, $FF
display_list:
    .byte $70, $70, $70, $70, $70, $70, $46
    .word $0600
    .byte 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, 6, $41
    .word display_list

atari_putc:
    pha
    jsr class
    pla
    sec
    sbc #$20
    ora atari_colours, x
    sta (dst), y
    rts
atari_colours:
    .byte 0, 0, $C0, 0, 0, $80, 0, 0, 0, 0, $40, $80, 0, $C0, $C0, 0

pokey_on:
    lda pokey_pitch, x
    sta $D200
    lda #$A8
    bne pokey_volume
pokey_off:
    lda #0
pokey_volume:
    sta $D201
    rts
pokey_pitch:
    .byte 108, 96, 85, 81, 72, 64, 60, 53

; ---- BBC Micro, 320x256 in four colours ----

.section bbc
bbc:
    ldx #13
.crtc:
    stx $FE00
    lda bbc_crtc, x
    sta $FE01
    dex
    bpl .crtc
    lda #$D8
    sta $FE20
    ldx #15
.palette:
    lda bbc_palette, x
    sta $FE21
    dex
    bpl .palette
    lda #$30
    ldy #$50
    jsr clear
    ldx #$0F
    lda $FE34
    cmp #$10            ; only the Master reads back what was written
    bne .port
    ldx #$CF            ; its clock chip shares the sound bus. Bits 6 and 7
.port:                  ; low disable it
    stx $FE42
    lda #$FF
    sta $FE43
    ldx #$0F            ; the speech chip and keyboard share the sound bus
.latch:
    stx $FE40
    dex
    cpx #7
    bne .latch
    jsr bbc_off
    ldx #bbc_machine-machines
    jmp start

glyph_ptr = $20
bits      = $22
bbc_putc:
    cpy #0
    bne .same_row
    ldx dst
    stx aux
    inc dst+1           ; rows are 640 bytes apart and stride is 128
    inc dst+1
    ldx dst+1
    stx aux+1
.same_row:
    sty bits+1
    pha
    sec
    sbc #$20
    ldx #0
    stx glyph_ptr+1
    asl a
    asl a
    asl a
    rol glyph_ptr+1
    sta glyph_ptr
    lda glyph_ptr+1
    adc #hi(font)
    sta glyph_ptr+1
    pla
    jsr class
    lda bbc_colours, x
    tax
    ldy #7
.line:
    lda (glyph_ptr), y
    pha
    lsr a
    lsr a
    lsr a
    lsr a
    jsr .paint
    sta (aux), y
    pla
    and #15
    jsr .paint
    pha
    tya
    ora #8
    tay
    pla
    sta (aux), y
    tya
    and #7
    tay
    dey
    bpl .line
    lda aux
    clc
    adc #16
    sta aux
    bcc .same_page
    inc aux+1
.same_page:
    ldy bits+1
    rts
; Four pixels in A's low bits, in colour X.
.paint:
    sta bits
    cpx #1
    beq .painted
    asl a
    asl a
    asl a
    asl a
    cpx #3
    bne .painted
    ora bits
.painted:
    rts
bbc_colours:
    .byte 0, 1, 3, 1, 0, 2, 0, 0, 0, 0, 3, 2, 0, 3, 3, 1

bbc_on:
    txa
    asl a
    tax
    lda sn_periods, x
    jsr bbc_sound
    lda sn_periods+1, x
    jsr bbc_sound
    lda #$92
    bne bbc_sound
bbc_off:
    lda #$FF
.mute:
    jsr bbc_sound
    sec
    sbc #$20
    bmi .mute
    rts
bbc_sound:
    sta $FE4F
    ldy #0              ; pulse the sound chip's write line
    sty $FE40
    ldy #4
.pulse:
    dey
    bne .pulse
    ldy #8
    sty $FE40
    rts

.org $0FC8
bbc_crtc:
    .byte 127, 80, 98, $28, 38, 0, 32, 34, 1, 7, $20, 8, 6, 0
; Colour 1 is green, 2 red and 3 white.
bbc_palette:
    .byte $07, $17, $25, $35, $47, $57, $65, $75
    .byte $86, $96, $A0, $B0, $C6, $D6, $E0, $F0
