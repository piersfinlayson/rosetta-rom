; Tables shared by CPUs that drive the same chips. Colours are indexed by the
; low four bits of characters $20 to $2F.

.section tables
.org $0600

tms_registers::
    .byte $00, $C0, $06, $80, $00, $36, $00, $01

; One colour byte per eight characters: 16 for text then the 16 classes.
tms_colours::
    .byte $F1, $F1, $F1, $F1, $F1, $F1, $F1, $F1
    .byte $F1, $F1, $F1, $F1, $F1, $F1, $F1, $F1
    .byte $F1, $21, $F1, $21, $F1, $61, $F1, $F1
    .byte $F1, $F1, $B1, $91, $F1, $F1, $71, $21

tms_no_sprites::
    .byte $D0

; For a 3.58MHz clock, as the chip's two command bytes.
sn_periods::
    .byte $80 | 381 & 15, 381 >> 4
    .byte $80 | 339 & 15, 339 >> 4
    .byte $80 | 302 & 15, 302 >> 4
    .byte $80 | 285 & 15, 285 >> 4
    .byte $80 | 254 & 15, 254 >> 4
    .byte $80 | 226 & 15, 226 >> 4
    .byte $80 | 214 & 15, 214 >> 4
    .byte $80 | 190 & 15, 190 >> 4

; MC6847 semigraphics. Zero is text.
vdg_blocks::
    .byte $80, $8B, $C3, $8F, 0, $FF, 0, 0
    .byte 0, 0, $9F, $BF, 0, 0, $C1, $87

; Paper and ink as RGB bits, with the ink in the high nibble.
rgb_colours::
    .byte $70, $20, $70, $20, 0, $10, 0, 0, 0, 0, $30, $10, 0, $70, $70, $20
