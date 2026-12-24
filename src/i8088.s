; ---- IBM PC, with a CGA or MDA card ----

; Nothing refreshes the PC's RAM, so the stack is in spare video memory.
.cpu i8088, $E000

.section i8088
.org $0C40
i8088_start::
    cli
    cld
    xor ax, ax
    out $A0, al         ; no parity NMIs
    mov ax, cs
    mov ds, ax
    mov si, .cga
    mov ax, $B800
    mov es, ax
    mov di, $3FF0
    mov ax, $55AA
    es mov [di], ax
    es cmp [di], ax
    je .card
    mov si, .mda
.card:
    lodsw
    mov es, ax
    mov ss, ax
    lodsw
    mov sp, ax
    lodsw
    push ax             ; bp+2, the screen address of the picture's top left
    lodsw
    push ax             ; bp, from the end of one row to the start of the next
    mov bp, sp
    lodsw
    mov dx, ax
    mov bl, 0
.crtc:
    mov al, bl
    out dx, al
    inc dx
    lodsb
    out dx, al
    dec dx
    inc bx
    cmp bl, 14
    jb .crtc
    add dx, 4
    lodsb
    out dx, al          ; mode
    inc dx
    mov al, 0
    out dx, al          ; border
    xor di, di
    mov ax, $0720
    mov cx, 2000
    rep stosw

.restart:
    mov si, tune
.note:
    lodsb
    or al, al
    jz .restart
    push si
    push ax
    mov dx, si
    and dl, 1
    call .draw
    pop ax
    call .beep
    pop si
    jmp short .note

.draw:
    mov si, picture
    mov di, [bp+2]
    mov ch, ROWS
.row:
    call .line
    dec ch
    jnz .row
    mov si, name_pc
.line:
    mov cl, COLS
.col:
    lodsb
    mov ah, 7
    cmp al, $30
    jae .text
    mov bl, al
    and bl, $FE
    cmp bl, '*'
    jne .steady
    xor al, dl
.steady:
    and ax, 15
    mov bx, ax
    add bx, ax
    mov ax, [bx+.looks]
.text:
    stosw
    dec cl
    jnz .col
    add di, [bp]
    ret

.beep:
    push ax
    and ax, 7
    mov bx, ax
    add bx, ax
    mov bx, [bx+.pitches]
    mov al, $B6
    out $43, al
    mov al, bl
    out $42, al
    mov al, bh
    out $42, al
    in al, $61
    or al, 3
    out $61, al
    pop ax
    mov cl, 3
    shr al, cl
.quaver:
    mov cx, 54000
    loop *
    dec al
    jnz .quaver
    in al, $61
    and al, $FC
    out $61, al
    mov cx, 6000
    loop *
    ret

.pitches:
    .word 4063, 3620, 3225, 3044, 2712, 2416, 2280, 2032

; Attribute then character for $20 to $2F.
.looks:
    .word $0720, $025C, $0FDC, $02B1, 0, $06B2, 0, 0
    .word 0, 0, $0E0F, $0C04, 0, $072D, $0BFA, $022F

; Segment, stack, picture address, row skip, CRTC port, CRTC registers, mode
.cga:
    .word $B800, $3FFE, 4*80+18, 38, $3D4
    .byte $38, $28, $2D, $0A, $1F, 6, $19, $1C, 2, 7, $20, 0, 0, 0, $08
.mda:
    .word $B000, $0FFE, 4*160+58, 118, $3B4
    .byte $61, $50, $52, $0F, $19, 6, $19, $19, 2, $0D, $20, 0, 0, 0, $08
