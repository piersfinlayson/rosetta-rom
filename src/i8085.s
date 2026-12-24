; ---- DEC VT102 terminal ----

; Written in the Z80 instructions that the 8085 shares.
; The video chip reads each line as characters, $7F, then the next line's
; width and address, high byte first.
.cpu z80

LINES = $2000

.section i8085
.org $0229
vt102::
    ld sp, $3FFF
    ld a, $F0
    out ($42), a        ; brightness
    xor a
    out ($C2), a        ; 80 columns
    ld a, $20
    out ($C2), a        ; 60Hz
    ld a, $0B
    out ($A2), a        ; light on dark
vt102_play:
    ld bc, tune
vt102_note:
    ld a, (bc)
    inc bc
    or a
    jp z, vt102_play
    push af
    push bc
    jp vt102_draw

vt102_drawn:
    ld a, h             ; the last line points at itself
    add a, $30
    ld d, a
    ld e, l
    ld (hl), $7F
    inc hl
    ld (hl), d
    inc hl
    ld (hl), e
    pop bc
    pop af
    and $F8
.wait:
    ld de, 2600
.loop:
    dec de
    ld h, a
    ld a, d
    or e
    ld a, h
    jp nz, .loop
    dec a
    jp nz, .wait
    jp vt102_note

.org $12BF
vt102_draw:
    ld hl, LINES
    ld b, 5             ; two lines above the screen then three blank
.blank:
    call vt102_eol
    dec b
    jp nz, .blank
    ld de, picture
    ld b, ROWS+1
vt102_row:
    push bc
    ld b, 9
.pad:
    ld (hl), ' '
    inc hl
    dec b
    jp nz, .pad
    ld b, COLS
    jp vt102_col
vt102_row_done:
    call vt102_eol
    pop bc
    dec b
    jp z, vt102_drawn
    ld a, b
    cp 1
    jp nz, vt102_row
    ld de, name_vt102
    jp vt102_row

.org $1FC0
vt102_eol:
    ld (hl), $7F
    inc hl
    ld a, l
    add a, 2
    push af
    ld a, h
    adc a, $30          ; double width, in the RAM at $2000
    ld (hl), a
    inc hl
    pop af
    ld (hl), a
    inc hl
    ret

.org $193B
vt102_col:
    ld a, (de)
    inc de
    cp $30
    jp nc, .text
    push hl
    ld l, a
    and $FE
    cp '*'
    ld a, l
    jp nz, .steady
    ld a, c
    and 1
    xor l
.steady:
    and 15
    ld hl, vt102_chars
    add a, l
    ld l, a
    ld a, (hl)
    pop hl
.text:
    ld (hl), a
    inc hl
    dec b
    jp nz, vt102_col
    jp vt102_row_done

; 1 is a diamond, 2 a chequerboard and $A0 a solid block.
vt102_chars:
    .byte ' ', $5C, $A0, 2, 0, $A3, 0, 0, 0, 0, '*', 1, 0, '-', '.', '/'
