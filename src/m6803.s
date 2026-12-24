.cpu m6803, $E000

; ---- Tandy MC-10 ----

src   = $80
dst   = $82
notes = $84
phase = $86
cols  = $88
pitch = $89
LATCH = $BFFF           ; bit 7 is the sound output

.section m6803
.org $1877
    lds #$00FF
    ldx #$4000
    ldaa #$80
.clear:
    staa 0, x
    inx
    cpx #$4200
    bne .clear
    ldaa #0
    staa LATCH

play:
    ldx #tune
.note:
    ldaa 0, x
    beq play
    inx
    stx notes
    psha
    ldaa notes+1
    anda #1
    staa phase
    bsr draw
    pulb
    bsr beep
    ldx notes
    bra .note

draw:
    ldx #$4005
    stx dst
    ldx #picture
    ldaa #ROWS
.row:
    bsr .line
    deca
    bne .row
    ldx #name_mc10
.line:
    psha
    stx src
    ldab #COLS
    stab cols
.col:
    ldx src
    ldaa 0, x
    inx
    stx src
    cmpa #'*'
    beq .light
    cmpa #'+'
    bne .steady
.light:
    eora phase
.steady:
    ldx #vdg_blocks
    tab
    cmpb #$30
    bcs .picture
    ldab #'-'
.picture:
    andb #15
    abx
    ldab 0, x
    bne .block
    anda #$3F
    tab
.block:
    ldx dst
    stab 0, x
    inx
    stx dst
    dec cols
    bne .col
    ldx dst
    ldab #11
    abx
    stx dst
    ldx src
    pula
    rts

; B is the note.
beep:
    tba
    andb #7
    ldx #pitches
    abx
    ldab 0, x
    stab pitch
    lsra
    lsra
    lsra
    clrb
.quaver:
    psha
    ldx #17800          ; quaver length in half period units
    stx dst
.toggle:
    eorb #$80
    stab LATCH
    ldaa pitch
.delay:
    nop
    nop
    deca
    bne .delay
    pshb
    ldd dst
    subb pitch
    sbca #0
    std dst
    pulb
    bcc .toggle
    pula
    deca
    bne .quaver
    ldx #5000
.gap:
    dex
    bne .gap
    rts

; Half periods in 9-cycle units at 0.89MHz.
pitches:
    .byte 164, 146, 129, 121, 108, 95, 90, 79
