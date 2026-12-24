; ---- Fairchild Channel F, which has the first 2KB of the image ----

; About 100x57 pixels are visible, so each picture character is a 4x3
; block and the text is squeezed to 6 pixels a letter.
; Colours are inverted, as the video port requires.
BLANK = $C0
BLUE  = $80
RED   = $40
GREEN = $00

; r0 = beat, r1 = x, r2 = y, r3 = colour, r4 and r5 = columns and rows left
; r8 = 0 once the parts that don't change are drawn. Q = tune position

.cpu f8
.section f8
.org $0014
f8_start::
    jmp .main

.org $06A0
.main:
    lis 0
    outs 0
    lr r0, a
    lr r2, a
.clear_row:
    lis 0
    lr r1, a
.clear:
    li BLANK
    lr r3, a
    lr a, r1
    ci 126              ; this column picks the row's palette
    bnz .plot
    lr a, r2
    ci 39
    bnc .plot           ; black under the text
    li GREEN            ; grey behind the tree
    lr r3, a
.plot:
    pi plot
    lr a, r1
    inc
    lr r1, a
    bp .clear
    lr a, r2
    inc
    lr r2, a
    ci 64
    bnz .clear_row

    dci picture+14*COLS+3
    li 45
    lr r2, a
    pi text
    dci .name
    li 53
    lr r2, a
    pi text
    lis 1
    lr r8, a

.restart:
    dci tune
.note:
    lm
    ci 0
    bz .restart
    lr q, dc
    ni $F8
    lr r9, a
    lr a, r0
    xi 1
    lr r0, a

    dci picture
    lis 4
    lr r2, a
    li ROWS-2
    lr r5, a
.row:
    li 12
    lr r1, a
    li COLS
    lr r4, a
.col:
    lm
    lr r7, a
    ni $FE
    ci '*'
    bz .light
    lr a, r8
    ci 0
    bz .skip
    br .colour
.light:
    lr a, r7
    xs r0
    lr r7, a
.colour:
    lr h, dc
    dci .colours-$20
    lr a, r7
    adc
    lm
    lr dc, h
    lr r3, a
    ci BLANK
    bz .skip
    pi cell
.skip:
    lr a, r1
    ai 4
    lr r1, a
    ds r4
    bnz .col
    lr a, r2
    ai 3
    lr r2, a
    ds r5
    bnz .row
    lis 0
    lr r8, a

.wait:                  ; r9 is 8 for each quaver
    li 25
    lr r6, a
.outer:
    ds r7
    bnz .outer
    ds r6
    bnz .outer
    ds r9
    bnz .wait
    lr dc, q
    br .note

.colours:
    .byte BLANK, GREEN, BLUE, GREEN, 0, RED, 0, 0
    .byte 0, 0, RED, BLUE, 0, 0, BLUE, GREEN
.name:
    .byte "CHANNEL F - F8 "

; Plot colour r3 at (r1, r2).
plot:
    lr a, r1
    com
    outs 4
    lr a, r2
    com
    ni $3F              ; the top bits are sound
    outs 5
    lr a, r3
    outs 1
    li $60
    outs 0
    li $50
    outs 0
    pop

; Fill the 4x3 block at (r1, r2).
cell:
    lr k, p
    lis 3
    lr r6, a
.row:
    lis 4
    lr r7, a
.col:
    pi plot
    lr a, r1
    inc
    lr r1, a
    ds r7
    bnz .col
    ai -4
    lr r1, a
    lr a, r2
    inc
    lr r2, a
    ds r6
    bnz .row
    ai -3
    lr r2, a
    pk

; Draw 15 characters from DC at row r2.
text:
    lr k, p
    lis 0
    lr r3, a
    li 9
    lr r1, a
    lis 15
    lr r4, a
.char:
    lm
    lr h, dc
    ai -$20
    sl 1
    dci font
    adc
    adc
    adc
    adc
    lis 8
    lr r5, a
.line:
    lm                  ; drop the third column of pixels
    lr r7, a
    ni $C0
    lr r6, a
    lr a, r7
    sl 1
    ni $3C
    as r6
    lr r7, a
    lis 6
    lr r6, a
.pixel:
    lr a, r7
    ni $80
    bz .off
    pi plot
.off:
    lr a, r7
    sl 1
    lr r7, a
    lr a, r1
    inc
    lr r1, a
    ds r6
    bnz .pixel
    ai -6
    lr r1, a
    lr a, r2
    inc
    lr r2, a
    ds r5
    bnz .line
    ai -8
    lr r2, a
    lr a, r1
    ai 6
    lr r1, a
    lr dc, h
    ds r4
    bnz .char
    pk
