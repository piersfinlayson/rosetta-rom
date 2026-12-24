import re
from .core import AsmError

BIG_ENDIAN = True
DOUBLE = dict(szc=0x4000, szcb=0x5000, s=0x6000, sb=0x7000, c=0x8000,
              cb=0x9000, a=0xA000, ab=0xB000, mov=0xC000, movb=0xD000,
              soc=0xE000, socb=0xF000)
SRC_REG = dict(coc=0x2000, czc=0x2400, xor=0x2800, mpy=0x3800, div=0x3C00)
SINGLE = dict(blwp=0x0400, b=0x0440, x=0x0480, clr=0x04C0, neg=0x0500,
              inv=0x0540, inc=0x0580, inct=0x05C0, dec=0x0600, dect=0x0640,
              bl=0x0680, swpb=0x06C0, seto=0x0700, abs=0x0740)
JUMP = dict(jmp=0x10, jlt=0x11, jle=0x12, jeq=0x13, jhe=0x14, jgt=0x15,
            jne=0x16, jnc=0x17, joc=0x18, jno=0x19, jl=0x1A, jh=0x1B,
            jop=0x1C)
SHIFT = dict(sra=0x08, srl=0x09, sla=0x0A, src=0x0B)
IMMEDIATE = dict(li=0x0200, ai=0x0220, andi=0x0240, ori=0x0260, ci=0x0280)
CRU = dict(sbo=0x1D, sbz=0x1E, tb=0x1F)


def reg(o):
    if m := re.fullmatch(r"r(\d+)", o, re.I):
        return int(m.group(1))


def operand(a, o):
    if (r := reg(o)) is not None:
        return r, []
    if o[0] == "*":
        if o[-1] == "+":
            return 0x30 | reg(o[1:-1]), []
        return 0x10 | reg(o[1:]), []
    if m := re.fullmatch(r"@(.+)\((r\d+)\)", o, re.I):
        return 0x20 | reg(m.group(2)), a.be(a.word(m.group(1)))
    if o[0] == "@":
        return 0x20, a.be(a.word(o[1:]))
    raise AsmError(f"bad operand {o}")


def encode(a, mn, ops):
    if mn == "rt":
        return a.be(0x045B)
    if mn == "nop":
        return a.be(0x1000)
    if mn == "lwpi":
        return a.be(0x02E0) + a.be(a.word(ops[0]))
    if mn == "limi":
        return a.be(0x0300) + a.be(a.word(ops[0]))
    if mn in IMMEDIATE:
        return a.be(IMMEDIATE[mn] | reg(ops[0])) + a.be(a.word(ops[1]))
    if mn in JUMP:
        return [JUMP[mn], a.rel(ops[0], 2, 8, 2)]
    if mn in CRU:
        return [CRU[mn], a.byte(ops[0])]
    if mn in SHIFT:
        n = 0 if ops[1].lower() == "r0" else a.ev(ops[1])
        return [SHIFT[mn], n << 4 | reg(ops[0])]
    if mn in SINGLE:
        s, x = operand(a, ops[0])
        return a.be(SINGLE[mn] | s) + x
    if mn in SRC_REG:
        s, x = operand(a, ops[0])
        return a.be(SRC_REG[mn] | reg(ops[1]) << 6 | s) + x
    if mn in DOUBLE:
        s, sx = operand(a, ops[0])
        d, dx = operand(a, ops[1])
        return a.be(DOUBLE[mn] | d << 6 | s) + sx + dx
    raise AsmError(f"unknown instruction {mn} {', '.join(ops)}")
