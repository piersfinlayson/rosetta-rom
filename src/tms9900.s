; ---- TI-99/4A. Its two ROMs hold the image's even and odd bytes ----

.cpu tms9900

.section tms9900
.org $0200
tms9900_start::
    lwpi $8300
    b @.main

.org $0DC0
.main:
    limi 0
    li r15, $8C02       ; VDP address
    li r14, $8C00       ; VDP data
    li r13, $8400       ; sound
    li r1, tms_registers
    li r2, 8
    li r3, $8000
.register:
    movb *r1+, *r15
    movb r3, *r15
    ai r3, $0100
    dec r2
    jne .register
    li r0, $4000        ; clear all 16KB
    bl @.address
    li r2, $4000
    clr r3
.clear:
    movb r3, *r14
    dec r2
    jne .clear
    li r0, $4000+$20*8
    li r1, font
    li r2, 512
    bl @.copy
    li r1, font
    li r0, $4000+$80*8  ; one class per colour group
.special:
    li r2, 8
    bl @.copy
    ai r0, 64
    ci r0, $4800
    jne .special
    li r0, $6000
    li r1, tms_colours
    li r2, 32
    bl @.copy
    li r0, $5B00
    li r1, tms_no_sprites
    li r2, 1
    bl @.copy

.restart:
    li r10, tune
.note:
    movb *r10+, r9
    jeq .restart
    mov r10, r6
    andi r6, 1          ; the beat picks which lights are lit
    li r0, $5800+4*32+5
    li r1, picture
    li r5, ROWS+1
.row:
    bl @.address
    li r2, COLS
.col:
    movb *r1+, r4
    srl r4, 8
    mov r4, r3
    andi r3, $FFFE
    ci r3, '*'
    jne .steady
    xor r6, r4
.steady:
    ci r4, $30
    jhe .text
    andi r4, 15
    sla r4, 3
    ori r4, $80
.text:
    swpb r4
    movb r4, *r14
    dec r2
    jne .col
    ai r0, 32
    ci r5, 2
    jne .shared
    li r1, name_ti99
.shared:
    dec r5
    jne .row

    srl r9, 8
    mov r9, r3
    andi r3, 7
    a r3, r3
    movb @sn_periods(r3), *r13
    movb @sn_periods+1(r3), *r13
    li r3, $9200
    movb r3, *r13
    srl r9, 3
.quaver:
    li r3, 30000
.wait:
    dec r3
    jne .wait
    dec r9
    jne .quaver
    li r3, $FF00        ; silence all four channels
.mute:
    movb r3, *r13
    ai r3, -$2000
    ci r3, $7F00
    jne .mute
    jmp .note

; Set the VDP address to r0.
.address:
    swpb r0
    movb r0, *r15
    swpb r0
    movb r0, *r15
    rt

; Copy r2 bytes from r1 to VDP address r0.
.copy:
    swpb r0
    movb r0, *r15
    swpb r0
    movb r0, *r15
.byte:
    movb *r1+, *r14
    dec r2
    jne .byte
    rt
