; ---- Elektronika BK-0010 ----

.cpu pdp11, $8000

SCREEN  = $4000         ; 64 bytes a line, two bits a pixel
SCROLL  = $FFB4
SPEAKER = $FFCE
drawn   = $1000         ; set once the parts that don't change are drawn

.section pdp11
.org $0050
pdp11_start::
    mov #$1000, sp
    mov #$02D8, @#SCROLL
    mov #SCREEN, r0
.clear:
    clr (r0)+
    tst r0
    bpl .clear
    clr @#drawn
.restart:
    mov #tune, r4
.note:
    movb (r4)+, r0
    beq .restart
    mov r0, -(sp)
    mov #picture, r1
    mov #SCREEN+64*64+12, r5
    mov #ROWS, r2
.row:
    jsr pc, .line
    sob r2, .row
    mov #name_bk0010, r1
    jsr pc, .line
    mov sp, @#drawn
    mov (sp)+, r0
    jsr pc, .beep
    br .note

.line:
    mov r2, -(sp)
    mov #COLS, r2
.col:
    movb (r1)+, r0
    mov r0, r3
    bic #1, r3
    cmp r3, #'*'
    bne .steady
    bit #1, r4          ; the beat picks which lights are lit
    beq .draw
    mov #1, r3
    xor r3, r0
    br .draw
.steady:
    tst @#drawn
    beq .draw
    tst (r5)+
    br .next
.draw:
    mov r1, -(sp)
    mov r2, -(sp)
    mov r0, r3
    cmp r3, #$30
    blo .picture
    mov #'-', r3
.picture:
    movb .colours-$20(r3), r3
    asl r0
    asl r0
    asl r0
    add #font-$100, r0
    mov #8, r2
.byte:
    movb (r0)+, r1
    mov r2, -(sp)
    mov #8, r2
.pixel:                 ; the leftmost pixel goes in the low bits
    asl (r5)
    asl (r5)
    rorb r1
    bcc .blank
    bis r3, (r5)
.blank:
    sob r2, .pixel
    add #64, r5
    mov (sp)+, r2
    sob r2, .byte
    sub #8*64-2, r5
    mov (sp)+, r2
    mov (sp)+, r1
.next:
    dec r2
    bne .col
    add #8*64-2*COLS, r5
    mov (sp)+, r2
    rts pc

.beep:
    mov r0, r1
    bic #$FFF8, r1
    movb .pitches(r1), r1
    bic #$FF00, r1
    asl r1
    asr r0
    asr r0
    asr r0
    mov #$80, r5        ; tape motor off
.quaver:
    mov #32000, r2      ; quaver length in half period units
.toggle:
    mov r1, r3
    sob r3, *
    mov #$40, r3
    xor r3, r5
    mov r5, @#SPEAKER
    sub r1, r2
    bcc .toggle
    sob r0, .quaver
    mov #4000, r2
    sob r2, *
    rts pc

.pitches:
    .byte 138, 123, 109, 103, 92, 82, 77, 68
; 1 is blue, 2 green and 3 red.
.colours:
    .byte 0, 2, 3, 2, 0, 3, 0, 0, 0, 0, 3, 1, 0, 3, 1, 2
pdp11_end::
