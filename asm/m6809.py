import re
from .core import AsmError

BIG_ENDIAN = True
INHERENT = dict(nop=0x12, sync=0x13, daa=0x19, sex=0x1D, rts=0x39, abx=0x3A,
                rti=0x3B, mul=0x3D)
IMMEDIATE = dict(orcc=0x1A, andcc=0x1C, cwai=0x3C)
BRANCH = dict(
    bra=0x20, brn=0x21, bhi=0x22, bls=0x23, bcc=0x24, bhs=0x24, bcs=0x25,
    blo=0x25, bne=0x26, beq=0x27, bvc=0x28, bvs=0x29, bpl=0x2A, bmi=0x2B,
    bge=0x2C, blt=0x2D, bgt=0x2E, ble=0x2F, bsr=0x8D)
UNARY = dict(neg=0, com=3, lsr=4, ror=6, asr=7, asl=8, lsl=8, rol=9, dec=0xA,
             inc=0xC, tst=0xD, jmp=0xE, clr=0xF)
ACC = dict(sub=0, cmp=1, sbc=2, bit=5, ld=6, st=7, eor=8, adc=9, add=0xB)
ACC["and"], ACC["or"] = 4, 0xA
WIDE = dict(
    subd=[0x83], addd=[0xC3], cmpx=[0x8C], ldx=[0x8E], stx=[0x8F],
    ldd=[0xCC], std=[0xCD], ldu=[0xCE], stu=[0xCF], cmpd=[0x10, 0x83],
    cmpy=[0x10, 0x8C], ldy=[0x10, 0x8E], sty=[0x10, 0x8F], lds=[0x10, 0xCE],
    sts=[0x10, 0xCF], cmpu=[0x11, 0x83], cmps=[0x11, 0x8C])
LEA = dict(leax=0x30, leay=0x31, leas=0x32, leau=0x33)
STACK = dict(pshs=0x34, puls=0x35, pshu=0x36, pulu=0x37)
STACKED = dict(cc=1, a=2, b=4, d=6, dp=8, x=16, y=32, u=64, s=64, pc=128)
PAIR = dict(d=0, x=1, y=2, u=3, s=4, pc=5, a=8, b=9, cc=10, dp=11)
INDEX = dict(x=0x00, y=0x20, u=0x40, s=0x60)


def indexed(a, off, reg, size):
    """Postbyte and offset bytes for `off,reg`. `size` is the opcode size."""
    reg = reg.lower()
    if reg == "pcr":
        d = a.ev(off) - (a.pc + size + 2)
        if -128 <= d <= 127 and a.passno > 1 and not off.startswith(">"):
            return [0x8C, d & 0xFF]
        return [0x8D] + a.be(a.ev(off.lstrip(">")) - (a.pc + size + 3))
    m = re.fullmatch(r"(-{0,2})([xyus])(\+{0,2})", reg)
    pre, r, post = m.groups()
    r = INDEX[r]
    if pre or post:
        return [r | {("", "+"): 0x80, ("", "++"): 0x81, ("-", ""): 0x82,
                     ("--", ""): 0x83}[pre, post]]
    if not off:
        return [r | 0x84]
    if off.lower() in ("a", "b", "d"):
        return [r | {"a": 0x86, "b": 0x85, "d": 0x8B}[off.lower()]]
    v = a.ev(off)
    if -16 <= v <= 15:
        return [r | v & 0x1F]
    if -128 <= v <= 127:
        return [r | 0x88, v & 0xFF]
    return [r | 0x89] + a.be(v)


def operand(a, op, ops, wide=False):
    """`op` is the opcode of the immediate form."""
    pre, base = op[:-1], op[-1]
    if ops[0][:1] == "#":
        v = ops[0][1:]
        return op + (a.be(a.word(v)) if wide else [a.byte(v)])
    if len(ops) == 2:
        return pre + [base | 0x20] + indexed(a, *ops, len(op))
    v = a.word(ops[0].lstrip("<"))
    if ops[0][0] == "<":
        return pre + [base | 0x10, v & 0xFF]
    return pre + [base | 0x30] + a.be(v)


def encode(a, mn, ops):
    if mn in INHERENT:
        return [INHERENT[mn]]
    if mn in IMMEDIATE:
        return [IMMEDIATE[mn], a.byte(ops[0][1:])]
    if mn in BRANCH:
        return [BRANCH[mn], a.rel(ops[0], 2)]
    if mn in ("lbra", "lbsr"):
        return [0x16 if mn == "lbra" else 0x17] + a.be(a.rel(ops[0], 3, 16))
    if mn[0] == "l" and mn[1:] in BRANCH:
        return [0x10, BRANCH[mn[1:]]] + a.be(a.rel(ops[0], 4, 16))
    if mn in WIDE:
        return operand(a, WIDE[mn], ops, True)
    if mn in LEA:
        return [LEA[mn]] + indexed(a, *ops, 1)
    if mn in STACK:
        return [STACK[mn], sum(STACKED[o.lower()] for o in ops)]
    if mn in ("exg", "tfr"):
        s, d = (PAIR[o.lower()] for o in ops)
        return [0x1E if mn == "exg" else 0x1F, s << 4 | d]
    if mn == "jsr":
        return operand(a, [0x8D], ops)
    if mn in UNARY:
        if len(ops) == 2:
            return [0x60 | UNARY[mn]] + indexed(a, *ops, 1)
        if ops[0][0] == "<":
            return [UNARY[mn], a.ev(ops[0][1:]) & 0xFF]
        return [0x70 | UNARY[mn]] + a.be(a.word(ops[0]))
    stem, reg = mn[:-1], mn[-1]
    if reg in "ab":
        if stem in UNARY and not ops:
            return [(0x40 if reg == "a" else 0x50) | UNARY[stem]]
        if stem in ACC:
            return operand(a, [(0x80 if reg == "a" else 0xC0) | ACC[stem]],
                           ops)
    raise AsmError(f"unknown instruction {mn} {', '.join(ops)}")
