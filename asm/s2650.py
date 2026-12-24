import re
from .core import AsmError

BIG_ENDIAN = True
CC = {"eq": 0, "z": 0, "gt": 1, "p": 1, "lt": 2, "n": 2, "un": 3}
MEMORY = {"lod": 0x00, "eor": 0x20, "and": 0x40, "ior": 0x60, "add": 0x80,
          "sub": 0xA0, "str": 0xC0, "com": 0xE0}
BRANCH = dict(bct=0x18, bst=0x38, brn=0x58, bsn=0x78, bcf=0x98, bsf=0xB8,
              bir=0xD8, bdr=0xF8)
PLAIN = dict(spsu=0x12, spsl=0x13, halt=0x40, lpsu=0x92, lpsl=0x93, nop=0xC0)
STATUS = dict(cpsu=0x74, cpsl=0x75, ppsu=0x76, ppsl=0x77, tpsu=0xB4,
              tpsl=0xB5)
ONE = dict(redc=0x30, rrr=0x50, redd=0x70, dar=0x94, wrtc=0xB0, rrl=0xD0,
           wrtd=0xF0)
PORT = dict(rede=0x54, wrte=0xD4, tmi=0xF4)


def field(o):
    o = o.lower()
    return CC[o] if o in CC else int(o[1])


def encode(a, mn, ops):
    mn, _, sel = mn.partition(",")
    if mn in PLAIN:
        return [PLAIN[mn]]
    if mn in STATUS:
        return [STATUS[mn], a.byte(ops[0])]
    if mn == "retc":
        return [0x14 | field(sel)]
    if mn in ONE:
        return [ONE[mn] | field(sel or ops[0])]
    if mn in PORT:
        return [PORT[mn] | field(sel), a.byte(ops[0])]
    stem, mode = mn[:3], mn[3:]
    if stem in BRANCH and mode in ("r", "a"):
        op = BRANCH[stem] | field(sel)
        ind = ops[0][0] == "*"
        to = ops[0].lstrip("*")
        if mode == "r":
            return [op, a.rel(to, 2, 7) | ind << 7]
        return [op | 4] + a.be(a.word(to) | ind << 15)
    if stem in MEMORY and mode in ("z", "i", "r", "a"):
        op = MEMORY[stem]
        if mode == "z":
            return [op | field(sel or ops[0])]
        if mode == "i":
            return [op | 4 | field(sel), a.byte(ops[0])]
        ind = ops[0][0] == "*"
        to = ops[0].lstrip("*")
        if mode == "r":
            return [op | 8 | field(sel), a.rel(to, 2, 7) | ind << 7]
        ctl, r = 0, field(sel)
        if len(ops) > 1:
            r = field(ops[1])
            ctl = {"+": 1, "-": 2, "": 3}[ops[2] if len(ops) > 2 else ""]
        return [op | 0xC | r] + a.be(a.word(to) & 0x1FFF | ctl << 13
                                     | ind << 15)
    raise AsmError(f"unknown instruction {mn} {', '.join(ops)}")
