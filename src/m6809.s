; ---- Machines with the ROM at $E000 ----

.cpu m6809, $E000

.section m6809
.org $1978
m6809_e000::
    ldd #$2A95          ; RAM at $C800 is the Vectrex's
    std $C800
    cmpd $C800
    lbeq vectrex
    lbra mo5

; ---- Shared by the CoCo and MO5 ----

; Position independent, as the ROM is at $A000 in one and $E000 in the other.
; These variables are in the direct page.
putc  = $80
pos   = $82             ; screen address of the picture's top left
skip  = $84             ; from the end of one row to the start of the next
name  = $86
port  = $88             ; sound port
mask  = $8A             ; sound bit
phase = $8B
pitch = $8C
count = $8D

play:
    leau tune, pcr
.note:
    lda ,u+
    beq play
    pshs a
    tfr u, d
    andb #1
    stb <phase
    pshs u
    bsr draw
    puls u
    puls a
    bsr beep
    bra .note

draw:
    leax picture, pcr
    ldy <pos
    ldu <putc
    lda #ROWS
.row:
    bsr .line
    deca
    bne .row
    ldx <name
.line:
    pshs a
    lda #COLS
.col:
    ldb ,x+
    cmpb #'*'
    beq .light
    cmpb #'+'
    bne .steady
.light:
    eorb <phase
.steady:
    pshs a, x
    jsr ,u
    puls a, x
    deca
    bne .col
    ldd <skip
    leay d, y
    puls a, pc

; A = the byte for character B in the table at X.
class:
    tfr b, a
    cmpa #$30
    blo .picture
    lda #'-'
.picture:
    anda #15
    lda a, x
    rts

; A is the note.
beep:
    tfr a, b
    andb #7
    leax pitches, pcr
    ldb b, x
    stb <pitch
    lsra
    lsra
    lsra
    clrb
    ldx <port
.quaver:
    pshs a
    ldd #17800          ; quaver length in half period units
    std <count
    clrb
.toggle:
    eorb <mask
    stb ,x
    pshs b
    ldb <pitch
.delay:
    nop
    nop
    decb
    bne .delay
    ldd <count
    subb <pitch
    sbca #0
    std <count
    puls b
    bcc .toggle
    puls a
    deca
    bne .quaver
    ldx #5000
.gap:
    leax -1, x
    bne .gap
    rts

; Half periods in 9-cycle units at 0.89MHz.
pitches:
    .byte 164, 146, 129, 121, 108, 95, 90, 79

; ---- Thomson MO5 ----

.section mo5
mo5:
    lda #$30
    tfr a, dp
    lds #$3080
    ldd #$5F7F
    std $A7C0
    ldd #$0404
    std $A7C2
    clra
    clrb
    std $A7C0
    tfr d, x
.clear:
    clr $A7C0           ; colour plane
    clr ,x
    inc $A7C0           ; pixel plane
    clr ,x+
    cmpx #8000
    blo .clear
    leax mo5_putc, pcr
    stx <putc
    ldx #4*320+9
    stx <pos
    ldx #7*40+19
    stx <skip
    ldx #name_mo5
    stx <name
    ldx #$A7C1
    stx <port
    lda #1
    sta <mask
    lbra play

mo5_putc:
    leax rgb_colours, pcr
    lbsr class
    pshs a
    subb #$20
    lda #8
    mul
    leax font, pcr
    leax d, x
    ldb #8
.line:
    lda #1              ; pixel plane
    sta $A7C0
    lda ,x+
    sta ,y
    clr $A7C0           ; colour plane
    lda ,s
    sta ,y
    leay 40, y
    decb
    bne .line
    leay -319, y
    puls a, pc

; ---- CoCo and Dragon, with the ROM at $A000 ----

.base $A000
.section coco
coco::
    lds #$0400
    ldx #$FFC0          ; clear every SAM bit
.sam:
    sta ,x++
    cmpx #$FFE0
    blo .sam
    sta $FFC9           ; screen at $0400
    clr $FF23
    lda #$FA
    sta $FF22
    lda #4
    sta $FF23
    clr $FF22           ; text
    ldx #$0400
    lda #$80
.clear:
    sta ,x+
    cmpx #$0600
    blo .clear
    ldx #coco_putc
    stx <putc
    ldx #$0405
    stx <pos
    ldx #11
    stx <skip
    ldx #name_coco
    stx <name
    ldx #$FF22
    stx <port
    lda #2
    sta <mask
    lbra play

coco_putc:
    leax vdg_blocks, pcr
    lbsr class
    tsta
    bne .block
    tfr b, a
    anda #$3F
.block:
    sta ,y+
    rts

; ---- Vectrex: the tree is vectors and the text is the shared font ----

.base $E000
ORB = $00               ; these are in direct page $D0
ORA = $01               ; the DAC, or sound chip data
T1L = $04
T1H = $05
T2L = $08
SR  = $0A               ; the beam
ACR = $0B
PCR = $0C
IFR = $0D

text   = $C880          ; two lines of eight rows of 21 bytes
v_note = $C800
v_time = $C802          ; frames left of this beat
v_beam = $C803
LIGHTS = 7
FLAKES = 7
SCALE  = $80            ; cycles a move takes

.section vectrex
.org $1B10
vectrex:
    lds #$CBF0
    lda #$D0
    tfr a, dp
    ldd #$9FFF
    std <$02            ; directions
    ldd #$98CC
    std <ACR
    lda #SCALE
    sta <T1L
    ldx #picture+14*COLS
    ldu #text
    bsr .rasterise
    ldx #name_vectrex
    ldu #text+8*COLS
    bsr .rasterise
    ldd #$073E          ; tone A only
    lbsr psg
.restart:
    ldx #tune
    bra .beat
.frame:
    ldd #$3075          ; 30000 cycles, 20ms
    std <T2L
    lbsr vectrex_draw
.wait:
    lda <IFR
    bita #$20
    beq .wait
    ldx v_note
    dec v_time
    bne .same_beat
.beat:
    lda ,x+
    beq .restart
    stx v_note
    pshs a
    anda #$F8           ; 12 frames a quaver
    lsra
    ldb #3
    mul
    stb v_time
    puls a
    anda #7
    lsla
    ldx #psg_pitches
    ldd a, x
    pshs a
    clra
    bsr psg
    puls b
    lda #1
    bsr psg
    lda #12
    bra .volume
.same_beat:
    lda v_time
    cmpa #2
    bhi .frame
    clra
.volume:
    tfr a, b
    lda #8
    bsr psg
    bra .frame

; Turn the 21 characters at X into eight rows of 21 bytes at U.
.rasterise:
    lda #COLS
.glyph:
    pshs a, x, u
    lda ,x
    suba #$20
    ldb #8
    mul
    addd #font
    tfr d, x
    ldb #8
.row:
    lda ,x+
    sta ,u
    leau COLS, u
    decb
    bne .row
    puls a, x, u
    leax 1, x
    leau 1, u
    deca
    bne .glyph
    rts

; Sound chip register A = B
psg:
    sta <ORA
    lda #$19
    sta <ORB
    lda #$01
    sta <ORB
    stb <ORA
    lda #$11
    sta <ORB
    lda #$01
    sta <ORB
    rts

psg_pitches:
    .word 319, 284, 253, 239, 213, 190, 179, 160

vectrex_draw:
    lbsr centre
    ldx #tree
    lbsr shape
    lbsr centre
    ldx #ground
    lbsr shape
    ldx #lights
    lda v_note+1        ; the beat picks which lights are lit
    bita #1
    beq .lights
    leax LIGHTS*2, x
.lights:
    ldu #light
    lda #LIGHTS
    lbsr scatter
    ldx #snow
    ldu #flake
    lda #FLAKES
    lbsr scatter

    ldu #text
    lda #-60
    bsr .line
    lda #-82
.line:
    ldb #8
.text_row:
    pshs a, b
    lbsr centre
    lda ,s
    ldb #-100
    bsr move
    clr <ORA
    clr <ORB
    nop
    inc <ORB
    lda #64
    sta <ORA            ; sweep right
    ldd #$018C          ; for a little over 21 characters
    stb <T1L
    sta <T1H
    ldb #COLS
.char:
    lda ,u+             ; 18 cycles each
    sta <SR
    brn .char
    decb
    bne .char
    clr <SR
    ldb #SCALE
    stb <T1L
    puls a, b
    suba #2
    decb
    bne .text_row
    rts

; Draw the shape at U at each of A positions at X.
scatter:
    pshs a, x
    bsr centre
    ldx 1, s
    ldd ,x++
    stx 1, s
    bsr move
    leax ,u
    bsr lines
    puls a, x
    deca
    bne scatter
    rts

; X points to a start position, a count and that many lines.
shape:
    ldd ,x++
    bsr move
lines:
    ldb ,x+
.line:
    pshs b
    ldd ,x++
    bsr line
    puls b
    decb
    bne .line
    rts

; Move or draw by A up and B right.
move:
    clr v_beam
    bra trace
line:
    pshs a
    lda #$FF
    sta v_beam
    puls a
trace:
    sta <ORA
    clr <ORB
    nop
    nop
    inc <ORB
    stb <ORA
    lda v_beam
    clrb
    sta <SR
    stb <T1H
    lda #$40
.wait:
    bita <IFR
    beq .wait
    stb <SR
    rts

centre:
    ldd #$00CC
    sta <SR
    stb <PCR
    sta <ORA
    ldd #$0302
    sta <ORB
    stb <ORB
    ldd #$0504          ; brightness
    sta <ORB
    lda #$60
    sta <ORA
    stb <ORB
    nop
    nop
    lda #1
    sta <ORB
    lda #$CE
    sta <PCR
    rts

tree:
    .byte 95, 0, 15
    .byte -40, 32, 0, -18, -40, 36, 0, -28, -50, 48, 0, -62, -15, 0, 0, -16
    .byte 15, 0, 0, -62, 50, 48, 0, -28, 40, 36, 0, -18, 40, 32
ground:
    .byte -50, -100, 2, 0, 100, 0, 100
light:
    .byte 4, -5, 5, -5, -5, 5, -5, 5, 5
flake:
    .byte 1, 0, 2

lights:
    .byte 105, 0, 70, -6, 38, 20, 20, -26, -8, 30, -22, -44, 4, 0
    .byte 105, 0, 55, 8, 30, -12, -2, -24, -20, 6, -22, 46, 26, 34
snow:
    .byte 80, -70, 50, 80, 100, 50, 20, -85, 5, 90, 60, -90, 85, 90
