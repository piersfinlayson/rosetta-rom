from .core import AsmError

BIG_ENDIAN = True
INHERENT = dict(
    nop=0x01, lsrd=0x04, asld=0x05, tap=0x06, tpa=0x07, inx=0x08, dex=0x09,
    clv=0x0A, sev=0x0B, clc=0x0C, sec=0x0D, cli=0x0E, sei=0x0F, sba=0x10,
    cba=0x11, tab=0x16, tba=0x17, aba=0x1B, tsx=0x30, ins=0x31, pula=0x32,
    pulb=0x33, des=0x34, txs=0x35, psha=0x36, pshb=0x37, pulx=0x38, rts=0x39,
    abx=0x3A, rti=0x3B, pshx=0x3C, mul=0x3D)
BRANCH = dict(
    bra=0x20, brn=0x21, bhi=0x22, bls=0x23, bcc=0x24, bcs=0x25, bne=0x26,
    beq=0x27, bvc=0x28, bvs=0x29, bpl=0x2A, bmi=0x2B, bge=0x2C, blt=0x2D,
    bgt=0x2E, ble=0x2F, bsr=0x8D)
UNARY = dict(neg=0, com=3, lsr=4, ror=6, asr=7, asl=8, lsl=8, rol=9, dec=0xA,
             inc=0xC, tst=0xD, clr=0xF)
ACC = dict(sub=0, cmp=1, sbc=2, bit=5, lda=6, sta=7, eor=8, adc=9, ora=0xA,
           add=0xB)
ACC["and"] = 4
# opcode of the immediate form, width of the immediate operand
WIDE = dict(subd=0x83, addd=0xC3, cpx=0x8C, lds=0x8E, sts=0x8F, ldd=0xCC,
            std=0xCD, ldx=0xCE, stx=0xCF)


def operand(a, base, ops, wide):
    if ops[0][0] == "#":
        v = ops[0][1:]
        return [base] + (a.be(a.word(v)) if wide else [a.byte(v)])
    if len(ops) == 2 and ops[1].lower() == "x":
        return [base | 0x20, a.byte(ops[0] or "0")]
    v = a.word(ops[0])
    return [base | 0x10, v] if v < 0x100 else [base | 0x30] + a.be(v)


def encode(a, mn, ops):
    if mn in INHERENT:
        return [INHERENT[mn]]
    if mn in BRANCH:
        return [BRANCH[mn], a.rel(ops[0], 2)]
    if mn in WIDE:
        return operand(a, WIDE[mn], ops, True)
    if mn in ("jsr", "jmp"):
        if mn == "jsr":
            return operand(a, 0x8D, ops, True)
        if len(ops) == 2:
            return [0x6E, a.byte(ops[0] or "0")]
        return [0x7E] + a.be(a.word(ops[0]))
    stem, reg = mn[:-1], mn[-1]
    if stem in UNARY and reg in "ab" and not ops:
        return [(0x40 if reg == "a" else 0x50) | UNARY[stem]]
    if mn in UNARY:
        if len(ops) == 2:
            return [0x60 | UNARY[mn], a.byte(ops[0] or "0")]
        return [0x70 | UNARY[mn]] + a.be(a.word(ops[0]))
    if stem in ACC and reg in "ab":
        return operand(a, (0x80 if reg == "a" else 0xC0) | ACC[stem], ops,
                       False)
    raise AsmError(f"unknown instruction {mn} {', '.join(ops)}")
