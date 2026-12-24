; The bytes where the CPUs overlap. Each block assembles them as one CPU reads
; them. Assembly stops if two blocks produce different bytes.

.shared on

; ---- Offset 0, where most of the CPUs start ----

.cpu z80                ; starts at 0, as does the 8085
.org 0
    jp z80_start

.cpu pdp11              ; 1801VM1, starts at the bottom of the ROM
.org 0
    mov (pc), r3
    br .past_vector
.org 8
.past_vector:
    br pdp11_start

.cpu m68k               ; reads its stack pointer then its start address
.org 0
    .word $C313, $0201
    .word $3800, m68k_start

.cpu tms9900            ; reads its workspace pointer then its start address
.org 0
    .word $C313
    .word tms9900_start + 1     ; bit 0 is ignored

.cpu cdp1802            ; starts at 0. The carry is undefined at reset
.org 0
    lbdf cdp1802_carry
    ldn r1
    skp
    .byte 0
    inc rb
    ldn r8
    dec r3
    ldn r1
    lbr cdp1802_start

.cpu f8                 ; starts at 0
.org 0
    as r3
    sl 1
    lr a, qu
    lr a, kl
    ds r8
    lr a, ku
    ei
    lr k, p
    xi 1
    as r0
    .byte hi(cdp1802_start), lo(cdp1802_start)
    br f8_start

.cpu s2650              ; starts at 0
.org 0
    strz r3
    spsl
    lodz r2
    lodz r1
    bstr,eq .next
.next:
    bctr,un s2650_start

; ---- The top: CPUs that start from an address stored here ----

.cpu mos6502, $E000
.at $FFFA
    .word nmi
    .word mos6502_start

; The 6803 and 6809 read this as a big-endian start address. The 6502 reads
; the same bytes as its interrupt vector, which nothing here uses.
.cpu m6809, $E000
.at $FFFE
    .word motorola_start

; The CoCo and Dragon have this ROM at $A000 and the others have it at $E000.
; Its last 32 bytes also appear at $FFE0 on all of them, so they start there.
; Every opcode below is the same on the 6803 and 6809.
.at $FFE0
motorola_start:
    lda $BFF0
    cmpa #$EA           ; the 8088's jump, if this ROM is at $A000
    beq .at_a000
    jmp motorola_e000
.at_a000:
    jmp coco - $4000

; The 6809 branches here. On the 6803 the same bytes are TAB, NOP and NOP, and
; it runs on into m6803.s.
.org $1874
motorola_e000::
    lbra m6809_e000
.cpu m6803, $E000
.org $1874
    tab
    nop
    nop

.cpu i8088, $E000       ; starts 16 bytes from the top
.at $FFF0
    jmp $F000:i8088_start
