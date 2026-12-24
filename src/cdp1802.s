; ---- COMX-35 ----

; The video chip's register values come from the address bus, so OUT 4 to
; OUT 7 send the X register itself. Its memory can only be written while it
; isn't drawing, which is when B1 stops branching.
.cpu cdp1802

PAGE  = $F800           ; 40 columns by 24 rows of character codes
CHARS = $F400           ; the glyph of the character shown at PAGE
TEMP  = $4000
VIDEO = $8088           ; noise off, full height, nine-line characters
GLYPH = $8089           ; the same with writes to CHARS enabled

; r1 = source, r2 = destination, r4 = tune, r5 and r6 = counters
; r7 = video register value, r8 = character, r9 = glyph, ra = its colour
; rb = `define`, rc = `code`, rd = TEMP

.section cdp1802
.org $1302
cdp1802_carry::         ; here if the carry was set at reset
    lbr cdp1802_start

.org $0F00
cdp1802_start::
    dis
    .byte 0
    out 3
    .byte $80           ; 40 columns on black
    ldi hi(code)
    phi rc
    phi rb
    phi ra
    ldi lo(code)
    plo rc
    ldi lo(define)
    plo rb
    ldi hi(TEMP)
    phi rd
    ldi 0
    plo rd
    phi r7
    plo r7
    sex r7
    out 7               ; the page starts at PAGE
    ldi hi(VIDEO)
    phi r7
    ldi lo(VIDEO)
    plo r7
    out 5

    ldi hi(font)
    phi r9
    ldi lo(font)
    plo r9
    ldi $20
    plo r5
.glyph:
    glo r5
    sep rc
    sep rb
    inc r5
    glo r5
    xri $60
    bnz .glyph

    ldi hi(PAGE)
    phi r2
    ldi 0
    plo r2
    ldi 24
    plo r5
.blank_row:
    bn1 *
    b1 *
    ldi 40
    plo r6
.blank:
    ldi $20
    str r2
    inc r2
    dec r6
    glo r6
    bnz .blank
    dec r5
    glo r5
    bnz .blank_row
    lbr cdp1802_draw

; Return D = the page byte for character D, with ra at its colour.
code_done:
    sep r0
code:
    plo r8
    smi $30
    glo r8
    bnf .picture
    ldi '-'
.picture:
    ani 15
    adi lo(comx_colours)
    plo ra
    ldn ra
    shr
    glo r8
    bnf code_done
    ori $80
    br code_done

; Set the glyph of page byte D from r9 and its colour from ra.
define_done:
    sep r0
define:
    phi r8
    ldi hi(PAGE)
    phi r2
    ldi 0
    plo r2
    bn1 *
    b1 *
    ghi r8
    str r2
    ldi hi(GLYPH)
    phi r7
    ldi lo(GLYPH)
    plo r7
    sex r7
    out 5
    ldi 0
    phi r7
    plo r7
    out 6               ; writes go to the glyph shown at PAGE
    ldi hi(CHARS)
    phi r2
    sex rd
    ldi 8
    plo r6
.line:
    lda r9              ; drop the third column of pixels
    plo r8
    ani $C0
    str rd
    glo r8
    shl
    ani $3C
    or
    shr
    shr
    str rd
    ldn ra
    ani $C0
    or
    str r2
    inc r2
    dec r6
    glo r6
    bnz .line
    ldn ra
    ani $C0
    str r2
    ldi hi(VIDEO)
    phi r7
    ldi lo(VIDEO)
    plo r7
    sex r7
    out 5
    ldi hi(PAGE)
    phi r2
    ldi 0
    plo r2
    ldi $20
    str r2
    br define_done

; Red and blue in bits 6 and 7, and green in bit 0.
comx_colours:
    .byte 0, $01, $C1, $01, 0, $40, 0, 0, 0, 0, $41, $C1, 0, $C1, $81, $01

.org names_end
cdp1802_draw:
    ldi hi(picture)
    phi r1
    ldi lo(picture)
    plo r1
    ldi hi(PAGE+4*40+9)
    phi r2
    ldi lo(PAGE+4*40+9)
    plo r2
    ldi ROWS+1
    plo r5
.row:
    bn1 *
    b1 *
    ldi COLS
    plo r6
.col:
    lda r1
    sep rc
    str r2
    inc r2
    dec r6
    glo r6
    bnz .col
    glo r2
    adi 40-COLS
    plo r2
    ghi r2
    adci 0
    phi r2
    glo r5
    xri 2
    bnz .shared
    ldi hi(name_comx35)
    phi r1
    ldi lo(name_comx35)
    plo r1
.shared:
    dec r5
    glo r5
    bnz .row

.restart:
    ldi hi(tune)
    phi r4
    ldi lo(tune)
    plo r4
.note:
    lda r4
    bz .restart
    plo r5
    ani 7
    adi lo(comx_pitches)
    plo ra
    ldi hi(comx_pitches)
    phi ra
    ldn ra
    phi r7
    ldi $28             ; octave and volume
    plo r7
    sex r7
    out 4
    ldi hi(comx_colours)
    phi ra
    ldi '*'
    plo r1
.light:                 ; the beat swaps the glyphs of '*' and '+'
    glo r1
    sep rc
    phi r6
    glo r4
    ani 1
    str rd
    sex rd
    glo r1
    xor
    plo r7
    ani 15
    adi lo(comx_colours)
    plo ra
    glo r7
    shl
    shl
    shl
    plo r9
    ldi hi(font)
    phi r9
    ghi r6
    sep rb
    inc r1
    glo r1
    xri '+'+1
    bnz .light
    glo r5
    ani $F8
    plo r5              ; frames left of this beat
.frame:
    bn1 *
    b1 *
    dec r5
    glo r5
    bnz .frame
    ldi $80
    plo r7
    sex r7
    out 4               ; tone off
    bn1 *
    b1 *
    br .note

comx_pitches:
    .byte 74, 66, 58, 55, 49, 43, 41, 36
