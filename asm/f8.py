from .core import AsmError

BIG_ENDIAN = True
LR = {("a", "ku"): 0, ("a", "kl"): 1, ("a", "qu"): 2, ("a", "ql"): 3,
      ("ku", "a"): 4, ("kl", "a"): 5, ("qu", "a"): 6, ("ql", "a"): 7,
      ("k", "p"): 8, ("p", "k"): 9, ("a", "is"): 0xA, ("is", "a"): 0xB,
      ("p0", "q"): 0xD, ("q", "dc"): 0xE, ("dc", "q"): 0xF,
      ("dc", "h"): 0x10, ("h", "dc"): 0x11, ("w", "j"): 0x1D,
      ("j", "w"): 0x1E}
PLAIN = dict(pk=0x0C, lm=0x16, st=0x17, com=0x18, lnk=0x19, di=0x1A, ei=0x1B,
             pop=0x1C, inc=0x1F, nop=0x2B, xdc=0x2C, clr=0x70, am=0x88,
             xm=0x8C, cm=0x8D, adc=0x8E)
IMMEDIATE = dict(li=0x20, ni=0x21, oi=0x22, xi=0x23, ai=0x24, ci=0x25,
                 out=0x27)
IMMEDIATE["in"] = 0x26
ADDRESS = dict(pi=0x28, jmp=0x29, dci=0x2A)
NIBBLE = dict(lis=0x70, ins=0xA0, outs=0xB0)
SCRATCH = {"ds": 0x30, "as": 0xC0, "asd": 0xD0, "xs": 0xE0, "ns": 0xF0}
BRANCH = dict(bp=0x81, bc=0x82, bz=0x84, br7=0x8F, br=0x90, bm=0x91,
              bnc=0x92, bnz=0x94, bno=0x98)
INDIRECT = {"s": 12, "i": 13, "d": 14}


def scratch(o):
    o = o.lower()
    if o in INDIRECT:
        return INDIRECT[o]
    if o[0] == "r" and o[1:].isdigit() and int(o[1:]) < 12:
        return int(o[1:])
    raise AsmError(f"bad register {o}")


def encode(a, mn, ops):
    if mn in PLAIN and not ops:
        return [PLAIN[mn]]
    if mn == "lr":
        pair = tuple(o.lower() for o in ops)
        if pair in LR:
            return [LR[pair]]
        if pair[0] == "a":
            return [0x40 | scratch(ops[1])]
        return [0x50 | scratch(ops[0])]
    if mn in ("sr", "sl"):
        return [{"sr1": 0x12, "sl1": 0x13, "sr4": 0x14, "sl4": 0x15}[
            mn + ops[0]]]
    if mn in ("lisu", "lisl"):
        return [(0x60 if mn == "lisu" else 0x68) | a.ev(ops[0])]
    if mn in NIBBLE:
        return [NIBBLE[mn] | a.ev(ops[0])]
    if mn in IMMEDIATE:
        return [IMMEDIATE[mn], a.byte(ops[0])]
    if mn in ADDRESS:
        return [ADDRESS[mn]] + a.be(a.word(ops[0]))
    if mn in SCRATCH:
        return [SCRATCH[mn] | scratch(ops[0])]
    if mn in BRANCH:
        return [BRANCH[mn], a.rel(ops[0], 1)]
    raise AsmError(f"unknown instruction {mn} {', '.join(ops)}")
