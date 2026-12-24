import re
from .core import AsmError

BIG_ENDIAN = False
REG = {f"r{i}": i for i in range(8)} | {"sp": 6, "pc": 7}
DOUBLE = dict(mov=0o010000, cmp=0o020000, bit=0o030000, bic=0o040000,
              bis=0o050000)
DOUBLE |= {k + "b": v | 0o100000 for k, v in DOUBLE.items()}
DOUBLE |= dict(add=0o060000, sub=0o160000)
SINGLE = dict(clr=0o5000, com=0o5100, inc=0o5200, dec=0o5300, neg=0o5400,
              adc=0o5500, sbc=0o5600, tst=0o5700, ror=0o6000, rol=0o6100,
              asr=0o6200, asl=0o6300)
SINGLE |= {k + "b": v | 0o100000 for k, v in SINGLE.items()}
SINGLE |= dict(jmp=0o100, swab=0o300)
BRANCH = dict(br=0o400, bne=0o1000, beq=0o1400, bge=0o2000, blt=0o2400,
              bgt=0o3000, ble=0o3400, bpl=0o100000, bmi=0o100400,
              bhi=0o101000, blos=0o101400, bcc=0o103000, bhis=0o103000,
              bcs=0o103400, blo=0o103400)
PLAIN = dict(halt=0, nop=0o240, clc=0o241, sec=0o261, rti=2)


def operand(a, o, ext):
    """Return the 6-bit mode and register, and the extra word if any."""
    o = o.replace(" ", "")
    deferred = o[0] == "@"
    if deferred:
        o = o[1:]
    d = 0o10 if deferred else 0
    low = o.lower()
    if low in REG:
        return d | REG[low], []
    if m := re.fullmatch(r"(-?)\((\w+)\)(\+?)", low):
        r = REG[m.group(2)]
        if m.group(3):
            return 0o20 | d | r, []
        if m.group(1):
            return 0o40 | d | r, []
        return (0o70 | r, [0, 0]) if deferred else (0o10 | r, [])
    if o[0] == "#":
        return 0o27 | d, a.le(a.word(o[1:]))
    if m := re.fullmatch(r"(.+)\((\w+)\)", o):
        return 0o60 | d | REG[m.group(2).lower()], a.le(a.word(m.group(1)))
    return 0o67 | d, a.le(a.ev(o) - (a.pc + ext + 2))


def encode(a, mn, ops):
    if mn in PLAIN:
        return a.le(PLAIN[mn])
    if mn in BRANCH:
        return a.le(BRANCH[mn] | a.rel(ops[0], 2, 8, 2))
    if mn == "sob":
        n = (a.pc + 2 - a.ev(ops[1])) // 2
        if not 0 <= n < 64 and a.final:
            raise AsmError("sob out of range")
        return a.le(0o77000 | REG[ops[0].lower()] << 6 | n & 63)
    if mn in DOUBLE:
        s, sx = operand(a, ops[0], 2)
        d, dx = operand(a, ops[1], 2 + len(sx))
        return a.le(DOUBLE[mn] | s << 6 | d) + sx + dx
    if mn in ("jsr", "xor"):
        d, dx = operand(a, ops[1], 2)
        return a.le((0o4000 if mn == "jsr" else 0o74000)
                    | REG[ops[0].lower()] << 6 | d) + dx
    if mn == "rts":
        return a.le(0o200 | REG[ops[0].lower()])
    if mn in SINGLE:
        d, dx = operand(a, ops[0], 2)
        return a.le(SINGLE[mn] | d) + dx
    raise AsmError(f"unknown instruction {mn} {', '.join(ops)}")
