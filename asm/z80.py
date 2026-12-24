import re
from .core import AsmError

BIG_ENDIAN = False
R8 = {"b": 0, "c": 1, "d": 2, "e": 3, "h": 4, "l": 5, "(hl)": 6, "a": 7}
RP = {"bc": 0, "de": 1, "hl": 2, "sp": 3}
RP2 = {"bc": 0, "de": 1, "hl": 2, "af": 3}
CC = {"nz": 0, "z": 1, "nc": 2, "c": 3, "po": 4, "pe": 5, "p": 6, "m": 7}
ALU = {"add": 0, "adc": 1, "sub": 2, "sbc": 3, "and": 4, "xor": 5, "or": 6,
       "cp": 7}
ROT = {"rlc": 0, "rrc": 1, "rl": 2, "rr": 3, "sla": 4, "sra": 5, "srl": 7}
BIT = {"bit": 0x40, "res": 0x80, "set": 0xC0}
PLAIN = {
    "nop": [0], "rlca": [7], "rrca": [0xF], "rla": [0x17], "rra": [0x1F],
    "daa": [0x27], "cpl": [0x2F], "scf": [0x37], "ccf": [0x3F],
    "halt": [0x76], "ret": [0xC9], "exx": [0xD9], "di": [0xF3], "ei": [0xFB],
    "neg": [0xED, 0x44], "reti": [0xED, 0x4D], "ldi": [0xED, 0xA0],
    "ldir": [0xED, 0xB0], "ldd": [0xED, 0xA8], "lddr": [0xED, 0xB8],
    "cpir": [0xED, 0xB1], "outi": [0xED, 0xA3], "otir": [0xED, 0xB3],
}
FIXED = {
    ("ld", "a", "(bc)"): [0x0A], ("ld", "a", "(de)"): [0x1A],
    ("ld", "(bc)", "a"): [0x02], ("ld", "(de)", "a"): [0x12],
    ("ld", "sp", "hl"): [0xF9], ("ld", "a", "i"): [0xED, 0x57],
    ("ld", "a", "r"): [0xED, 0x5F], ("ld", "i", "a"): [0xED, 0x47],
    ("ld", "r", "a"): [0xED, 0x4F], ("ex", "de", "hl"): [0xEB],
    ("ex", "af", "af'"): [0x08], ("ex", "(sp)", "hl"): [0xE3],
    ("jp", "(hl)"): [0xE9], ("im", "0"): [0xED, 0x46],
    ("im", "1"): [0xED, 0x56], ("im", "2"): [0xED, 0x5E],
}


def mem(op):
    return op.startswith("(") and op.endswith(")")


def encode(a, mn, ops):
    ops = [re.sub(r"\s*([()+])\s*", r"\1", o) for o in ops]
    low = [o.lower() for o in ops]
    for i, o in enumerate(low):
        m = re.fullmatch(r"\((ix|iy)(?:\+(.+))?\)", ops[i], re.I)
        if m and mn != "jp":
            disp = a.byte(m.group(2) or "0")
            sub = ops[:i] + ["(hl)"] + ops[i + 1:]
            code = encode(a, mn, sub)
            pre = [0xDD if "ix" in o else 0xFD]
            return pre + code[:1] + [disp] + code[1:]
        if o in ("ix", "iy") or m:
            sub = ops[:i] + ["(hl)" if m else "hl"] + ops[i + 1:]
            return [0xDD if "ix" in o else 0xFD] + encode(a, mn, sub)
    key = (mn, *low)
    if mn in PLAIN and not ops:
        return PLAIN[mn]
    if key in FIXED:
        return FIXED[key]
    if mn == "ld":
        d, s = low
        if d in R8 and s in R8 and (d, s) != ("(hl)", "(hl)"):
            return [0x40 | R8[d] << 3 | R8[s]]
        if d in RP and mem(s):
            n = a.le(a.word(ops[1][1:-1]))
            return ([0x2A] if d == "hl" else [0xED, 0x4B | RP[d] << 4]) + n
        if s in RP and mem(d):
            n = a.le(a.word(ops[0][1:-1]))
            return ([0x22] if s == "hl" else [0xED, 0x43 | RP[s] << 4]) + n
        if d in RP:
            return [0x01 | RP[d] << 4] + a.le(a.word(ops[1]))
        if d == "a" and mem(s):
            return [0x3A] + a.le(a.word(ops[1][1:-1]))
        if s == "a" and mem(d):
            return [0x32] + a.le(a.word(ops[0][1:-1]))
        if d in R8:
            return [0x06 | R8[d] << 3, a.byte(ops[1])]
    if mn in ("push", "pop"):
        return [(0xC5 if mn == "push" else 0xC1) | RP2[low[0]] << 4]
    if mn in ("inc", "dec"):
        dec = mn == "dec"
        if low[0] in RP:
            return [(0x0B if dec else 0x03) | RP[low[0]] << 4]
        return [0x04 | dec | R8[low[0]] << 3]
    if low and low[0] == "hl" and len(low) == 2 and low[1] in RP:
        rp = RP[low[1]] << 4
        if mn == "add":
            return [0x09 | rp]
        return [0xED, {"adc": 0x4A, "sbc": 0x42}[mn] | rp]
    if mn in ALU:
        s = low[-1]
        if s in R8:
            return [0x80 | ALU[mn] << 3 | R8[s]]
        return [0xC6 | ALU[mn] << 3, a.byte(ops[-1])]
    if mn in ROT:
        return [0xCB, ROT[mn] << 3 | R8[low[0]]]
    if mn in BIT:
        return [0xCB, BIT[mn] | a.ev(ops[0]) << 3 | R8[low[1]]]
    if mn in ("jp", "call"):
        to = a.le(a.word(ops[-1]))
        if len(ops) == 2:
            return [(0xC2 if mn == "jp" else 0xC4) | CC[low[0]] << 3] + to
        return [0xC3 if mn == "jp" else 0xCD] + to
    if mn == "ret":
        return [0xC0 | CC[low[0]] << 3]
    if mn == "jr":
        op = 0x20 | CC[low[0]] << 3 if len(ops) == 2 else 0x18
        return [op, a.rel(ops[-1], 2)]
    if mn == "djnz":
        return [0x10, a.rel(ops[0], 2)]
    if mn == "rst":
        return [0xC7 | a.ev(ops[0])]
    if mn == "in":
        if low[1] == "(c)":
            return [0xED, 0x40 | R8[low[0]] << 3]
        return [0xDB, a.byte(ops[1][1:-1])]
    if mn == "out":
        if low[0] == "(c)":
            return [0xED, 0x41 | R8[low[1]] << 3]
        return [0xD3, a.byte(ops[0][1:-1])]
    raise AsmError(f"unknown instruction {mn} {', '.join(ops)}")
