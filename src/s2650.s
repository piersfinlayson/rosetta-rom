; ---- Central Data 2650, which has the first 1KB of the image ----

.cpu s2650

; Column x of row y is at $1000 + 16x + y.
LEFT  = $11D0
src   = $1600           ; pointers, high byte first
dst   = $1602
phase = $1604

.section s2650
.org $0010
s2650_start::
    bcta,un .main
.org pdp11_end
.main:
    cpsl $18            ; register bank 0, add without carry
    ppsl $02            ; unsigned compares
    lodi,r1 0
    lodi,r0 ' '
.clear:
    stra,r0 $1000, r1
    stra,r0 $1100, r1
    stra,r0 $1200, r1
    stra,r0 $1300, r1
    stra,r0 $1400, r1
    birr,r1 .clear
.frame:
    loda,r0 phase       ; not initialised, so only bit 0 is kept
    eori,r0 1
    andi,r0 1
    stra,r0 phase
    lodi,r0 hi(picture)
    stra,r0 src
    lodi,r0 lo(picture)
    stra,r0 src+1
    lodi,r1 0
.row:
    lodi,r0 hi(LEFT)
    stra,r0 dst
    lodi,r0 lo(LEFT)
    addz,r1
    stra,r0 dst+1
    lodi,r2 0
.col:
    loda,r0 *src, r2
    strz,r3
    andi,r3 $FE
    comi,r3 '*'
    bcfr,eq .steady
    andi,r0 1
    eora,r0 phase
    iori,r0 '*'
.steady:
    comi,r0 '!'         ; the two characters the picture recodes
    bcfr,eq .not_edge
    lodi,r0 $5C
.not_edge:
    comi,r0 $22
    bcfr,eq .out
    lodi,r0 '='
.out:
    stra,r0 *dst
    lodi,r3 2
    lodi,r0 16
    bsta,un .add
    addi,r2 1
    comi,r2 COLS
    bcfr,eq .col
    lodi,r3 0
    lodi,r0 COLS
    bsta,un .add
    addi,r1 1
    comi,r1 ROWS+1
    bcfa,eq .row
    lodi,r1 160
.wait:
    bdrr,r2 .wait
    bdrr,r1 .wait
    bcta,un .frame

.org $0217
; Add r0 to the pointer r3 bytes past src.
.add:
    adda,r0 src+1, r3
    stra,r0 src+1, r3
    tpsl $01            ; carry
    retc,lt
    loda,r0 src, r3
    addi,r0 1
    stra,r0 src, r3
    retc,un
