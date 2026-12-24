.cpu z80

; ---- ZX81 interrupt, once per scan line ----

; The same instructions as the ZX81 ROM's own routine at this address. The
; video hardware fixes the timing.

.section zx81
.org $0038
zx81_int:
    dec c
    jp nz, .same_row
    pop hl              ; the byte after the row's HALT starts the next row
    dec b
    ret z
    set 3, c
.run:
    ld r, a
    ei
    jp (hl)
.same_row:
    pop de
    ret z               ; never taken. Matches the other path's 41 cycles
    jr .run

.section z80
.org $0213
z80_start::
    di
    jp find_machine

; ---- Machine descriptions, addressed by IX ----

NAME  = 0
POS   = 2               ; screen address of the picture's top left
PUTC  = 4
SKIP  = 6               ; from the end of one row to the start of the next
SOUND = 7
PORT  = 9               ; sound port
PARAM = 10              ; video port, or the beeper's initial output
FLIP  = 11              ; beeper bits to toggle
TEMPO = 12              ; beeper quaver length

.org $0800
find_machine:
    sub a               ; sets parity on an 8085 and clears overflow on a Z80
    jp pe, vt102
    ld hl, $3C00
    ld ix, .is_3c00
    jp has_ram
.is_3c00:
    jr nz, .try_4000
    ld h, $38
    ld ix, .is_3800
    jp has_ram
.is_3800:
    jp z, aquarius
    jp trs80

.try_4000:
    ld h, $40
    ld ix, .is_4000
    jp has_ram
.is_4000:
    jr nz, .try_vdp
    in a, ($FE)         ; bit 7 is the ZX81's idle tape input. The Spectrum's
    rla                 ; is always 1
    jp nc, zx81

.try_vdp:
    ld ix, vdp_machines
    ld b, 4
.vdp:
    ld c, (ix+PARAM)
    inc c
    xor a
    out (c), a
    ld a, $40
    out (c), a
    dec c
    ld de, $5AA5
    out (c), d
    ex (sp), hl         ; 8us between VDP accesses
    ex (sp), hl
    out (c), e
    inc c
    xor a
    out (c), a
    nop
    out (c), a
    dec c
    ex (sp), hl
    ex (sp), hl
    in a, (c)
    cp d
    jr nz, .no_vdp
    in a, (c)
    cp e
    jp z, tms9918
.no_vdp:
    ld de, 12
    add ix, de
    djnz .vdp

    ld hl, $4000
    ld ix, .is_spectrum
    jp has_ram
.is_spectrum:
    jp z, spectrum
    jp vz200

; Z is set if (HL) is RAM. Both values survive a TRS-80 with 7-bit video RAM.
has_ram:
    ld a, $2A
    ld (hl), a
    cp (hl)
    jr nz, .done
    ld a, $95
    ld (hl), a
    cp (hl)
.done:
    jp (ix)

; ---- Shared by every machine ----

start:
    ld l, (ix+PUTC)
    ld h, (ix+PUTC+1)
    push hl
    pop iy
play:
    ld hl, tune
.note:
    ld a, (hl)
    inc hl
    or a
    jr z, play
    push hl
    push af
    ld a, l
    and 1
    ld c, a
    call draw
    pop af
    call .sound
    pop hl
    jr .note
.sound:
    ld l, (ix+SOUND)
    ld h, (ix+SOUND+1)
    jp (hl)

; C is 0 or 1 and picks which lights are lit.
draw:
    ld e, (ix+POS)
    ld d, (ix+POS+1)
draw_at:
    ld hl, picture
    ld b, ROWS
.row:
    call .line
    djnz .row
    ld l, (ix+NAME)
    ld h, (ix+NAME+1)
.line:
    push bc
    ld b, COLS
.col:
    ld a, (hl)
    inc hl
    cp '*'
    jr c, .steady
    cp '+'+1
    jr nc, .steady
    xor c
.steady:
    push bc
    push hl
    call .putc
    pop hl
    pop bc
    djnz .col
    ld a, (ix+SKIP)
    add a, e
    ld e, a
    jr nc, .same_page
    inc d
.same_page:
    pop bc
    ret
.putc:
    jp (iy)

; HL = table + the character's class. Characters $20-$2F are the picture's and
; each is its own class. Letters and digits share the class of '-'.
class:
    cp $30
    jr c, .picture
    ld a, '-'
.picture:
    and 15
add_a:
    add a, l
    ld l, a
    ret nc
    inc h
    ret

; Undo the recoding of the picture's '\' and '='.
ascii:
    cp '!'
    jr nz, .not_edge
    ld a, $5C
.not_edge:
    cp $22
    ret nz
    ld a, '='
    ret

; HL = the glyph for character A
glyph:
    sub $20
    ld l, a
    ld h, 0
    add hl, hl
    add hl, hl
    add hl, hl
    ld a, h
    add a, hi(font)
    ld h, a
    ret

; Fill BC bytes from HL with the byte already at HL.
fill:
    ld d, h
    ld e, l
    inc de
    ldir
    ret

; Wait A quavers, at 3.58MHz.
wait:
    ld de, 21000
.loop:
    dec de
    ld b, a
    ld a, d
    or e
    ld a, b
    jr nz, .loop
    dec a
    jr nz, wait
    ret

; ---- One-bit sound: Spectrum, Aquarius, VZ200, TRS-80 ----

; Toggles port PORT and the VZ200's latch.
beeper:
    ld c, a
    and 7
    ld hl, beeps
    call add_a
    ld e, (hl)          ; half period
    ld d, 0
    ld a, c
    rrca
    rrca
    rrca
    and 7
    ld b, a
    push bc
    ld a, (ix+PARAM)
    ld c, (ix+PORT)
.quaver:
    push bc
    ld h, (ix+TEMPO)
    or a
.toggle:
    xor (ix+FLIP)
    out (c), a
    ld ($6800), a
    ld b, e
.delay:
    nop
    nop
    nop
    nop
    nop
    djnz .delay
    or a
    sbc hl, de
    jr nc, .toggle
    pop bc
    djnz .quaver
    pop bc
    ld de, 3000
.gap:
    dec de
    ld a, d
    or e
    jr nz, .gap
    ret

beeps:
    .byte 178, 158, 141, 133, 118, 105, 99, 88

; ---- ZX81: the CPU generates the picture ----

ZX_LINE = 27            ; 5 spaces, 21 characters and a HALT

.section zx81
zx81:
    ld sp, $4400
    ld hl, $4000
    ld (hl), l
    ld bc, 2*16*ZX_LINE
    call fill
    ld de, ZX_LINE
    ld hl, $4000
    ld b, 33
.halts:
    ld (hl), $76
    add hl, de
    djnz .halts
    ld ix, zx81_desc
    ld iy, zx81_putc
    ld de, $4001+5
    ld c, 0
    call draw_at
    ld c, 1
    call draw_at
    ld a, hi(font)
    ld i, a
    im 1
    exx
.restart:
    ld hl, tune-1
    ld b, 1             ; frames left of this beat
.frame:
    in a, ($FE)         ; vsync on
    out ($FD), a        ; NMIs off
    djnz .same_beat
    inc hl
    ld a, (hl)
    or a
    jr z, .restart
    and $F8             ; 8 frames a quaver
    ld b, a
.same_beat:
    ld a, l
    exx
    ld hl, $C000
    rra
    jr nc, .first
    ld hl, $C000+16*ZX_LINE
.first:
    in a, ($FE)
    ld c, 63
    bit 6, a            ; set on 50Hz machines
    jr z, .vsync
    ld c, 87
.vsync:
    ld b, 75
    djnz *
    out ($FF), a        ; vsync off
    ld b, 7             ; centres the picture
    djnz *
    push bc
    push hl
    call .margin
    pop hl
    ld bc, 17 << 8 | 1
    call .lines
    pop bc
    call .margin
    exx
    jr .frame
.margin:
    ld hl, $C000        ; a HALT on its own is a blank line
    ld b, 1
.lines:
    ld a, $F5
    ld r, a
    ld a, $DD
    ei
    jp (hl)

zx81_putc:
    sub $20
    ld (de), a
    inc de
    ret

zx81_desc:
    .word name_zx81, 0, 0
    .byte 6

; ---- Spectrum ----

.section spectrum
spectrum:
    ld sp, $8000
    xor a
    out ($FE), a
    ld hl, $4000
    ld (hl), a
    ld bc, $1AFF
    call fill
    ld ix, spectrum_desc
    jp start

; DE is the attribute address.
spectrum_putc:
    push af
    ld hl, spectrum_colours
    call class
    ld a, (hl)
    ld (de), a
    pop af
    call glyph
    push de
    ld a, d
    and 3
    rlca
    rlca
    rlca
    or $40
    ld d, a
    ld b, 8
.line:
    ld a, (hl)
    ld (de), a
    inc hl
    inc d
    djnz .line
    pop de
    inc de
    ret

spectrum_colours:
    .byte 0, $04, $47, $04, 0, $42, 0, 0, 0, 0, $46, $42, 0, $47, $45, $04

spectrum_desc:
    .word name_spectrum, $5800+4*32+5, spectrum_putc
    .byte 11
    .word beeper
    .byte $FE, 0, $10, 72

; ---- VZ200 ----

.section vz200
vz200:
    ld sp, $7FFF
    ld hl, $7000
    ld (hl), $80
    ld bc, 511
    call fill
    ld ix, vz200_desc
    jp start

vz200_putc:
    ld c, a
    ld hl, vdg_blocks
    call class
    ld a, (hl)
    or a
    jr nz, .block
    ld a, c
    and $3F
.block:
    ld (de), a
    inc de
    ret

vz200_desc:
    .word name_vz200, $7000+5, vz200_putc
    .byte 11
    .word beeper
    .byte 0, $20, $21, 82

; ---- TRS-80 Model I and III ----

.section trs80
trs80:
    ld sp, $4200
    ld a, 8             ; 32 columns, Model I
    out ($FF), a
    rrca                ; 32 columns, Model III
    out ($EC), a
    ld hl, $3C00
    ld (hl), $20
    ld bc, 1023
    call fill
    ld ix, trs80_desc
    jp start

trs80_putc:
    cp $30
    jr nc, .text
    ld hl, trs80_blocks
    call class
    ld a, (hl)
.text:
    ld (de), a
    inc de
    inc de
    ret

trs80_blocks:
    .byte ' ', $B4, $BC, $BF, 0, $95, 0, 0, 0, 0, '*', '+', 0, '-', '.', $B8

trs80_desc:
    .word name_trs80, $3C00+10, trs80_putc
    .byte 22
    .word beeper
    .byte $FF, $09, $03, 48

; ---- Aquarius ----

.section aquarius
aquarius:
    ld sp, $4000
    ld hl, $3000
    ld (hl), $20
    ld bc, 1023
    call fill
    ld hl, $3400
    ld (hl), $70
    ld bc, 1023
    call fill
    ld ix, aquarius_desc
    jp start

aquarius_putc:
    ld b, a
    ld hl, rgb_colours
    call class
    ld a, b
    ld b, (hl)
    call ascii
    ld (de), a
    ld a, b
    set 2, d
    ld (de), a
    res 2, d
    inc de
    ret

aquarius_desc:
    .word name_aquarius, $3000+5*40+9, aquarius_putc
    .byte 19
    .word beeper
    .byte $FC, 0, $01, 82

; ---- TMS9918 and SN76489: ColecoVision, Master System, Sord M5, MTX ----

.section tms9918
tms9918:
    ld sp, $7400        ; ColecoVision and M5
    ld a, (ix+PARAM)
    cp $BE
    jr z, .be
    cp 1
    jr nz, .found
    ld sp, $FF00        ; MTX
    jr .found
.be:
    ld hl, $C000
    ld a, h
    ld (hl), a
    cp (hl)
    jr nz, .found
    ld sp, $DFF0        ; Master System
    ld de, 12
    add ix, de
.found:
    ld hl, tms_registers
    ld bc, 8 << 8 | $80
.register:
    ld e, (hl)
    ld d, c
    inc hl
    inc c
    push bc
    call vdp_control
    pop bc
    djnz .register

    ld de, $4000        ; clear all 16KB
    call vdp_control
.clear:
    xor a
    out (c), a
    inc e
    jr nz, .clear
    inc d
    bit 7, d
    jr z, .clear

    ld de, $4000+$20*8
    ld hl, font
    call copy256
    call copy256
    ld de, $4000+$80*8  ; one class per colour group
    ld hl, font
.special:
    ld b, 8
    push de
    call copy
    pop de
    ld a, 64
    add a, e
    ld e, a
    jr nc, .same_page
    inc d
.same_page:
    bit 3, d
    jr z, .special
    ld de, $6000
    ld hl, tms_colours
    ld b, 32
    call copy
    ld de, $5B00
    ld hl, tms_no_sprites
    ld b, 1
    call copy
    jp start

copy256:
    ld b, 0
    call copy
    inc d
    ret
; Copy B bytes from HL to VRAM. DE is the control word.
copy:
    call vdp_control
.byte:
    ld a, (hl)
    out (c), a
    inc hl
    djnz .byte
    ret

; Returns C = the data port.
vdp_control:
    ld c, (ix+PARAM)
    inc c
    out (c), e
    out (c), d
    dec c
    ret

tms9918_putc:
    set 6, d
    call vdp_control
    res 6, d
    inc de
    ld b, a
    cp $30
    jr nc, .out
    and 15
    rlca
    rlca
    rlca
    or $80
    ld b, a
.out:
    out (c), b
    ret

sn76489:
    push af
    ld c, (ix+PORT)
    call .mute
    and 7
    add a, a
    ld hl, sn_periods
    call add_a
    ld a, (hl)
    call .out
    inc hl
    ld a, (hl)
    call .out
    ld a, $92           ; volume
    call .out
    pop af
    rrca
    rrca
    rrca
    and 7
    call wait
.mute:
    ld l, a
    ld a, $FF
.channel:
    call .out
    sub $20
    jp m, .channel
    ld a, l
    ret
.out:
    out (c), a
    ld b, a
    in a, (3)           ; the MTX's write strobe
    ld a, b
    ret

vdp_machines:
    .word name_coleco, $1800+4*32+5, tms9918_putc
    .byte 11
    .word sn76489
    .byte $FF, $BE, 0

    .word name_sms, $1800+4*32+5, tms9918_putc
    .byte 11
    .word sn76489
    .byte $7F, $BE, 0

    .word name_m5, $1800+4*32+5, tms9918_putc
    .byte 11
    .word sn76489
    .byte $20, $10, 0

    .word name_mtx, $1800+4*32+5, tms9918_putc
    .byte 11
    .word sn76489
    .byte $06, $01, 0
