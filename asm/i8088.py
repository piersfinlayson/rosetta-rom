import re
from .core import AsmError

BIG_ENDIAN = False
R8 = {r: i for i, r in enumerate("al cl dl bl ah ch dh bh".split())}
R16 = {r: i for i, r in enumerate("ax cx dx bx sp bp si di".split())}
SEG = {r: i for i, r in enumerate("es cs ss ds".split())}
MEM = {"bx+si": 0, "bx+di": 1, "bp+si": 2, "bp+di": 3, "si": 4, "di": 5,
       "bp": 6, "bx": 7}
PLAIN = dict(
    nop=[0x90], cbw=[0x98], cwd=[0x99], movsb=[0xA4], movsw=[0xA5],
    stosb=[0xAA], stosw=[0xAB], lodsb=[0xAC], lodsw=[0xAD], ret=[0xC3],
    hlt=[0xF4], cli=[0xFA], sti=[0xFB], cld=[0xFC], std=[0xFD], clc=[0xF8],
    stc=[0xF9], pushf=[0x9C], popf=[0x9D], xlat=[0xD7])
PREFIX = {"rep": 0xF3, "es": 0x26, "cs": 0x2E, "ss": 0x36, "ds": 0x3E}
ALU = {m: i for i, m in enumerate("add or adc sbb and sub xor cmp".split())}
SHIFT = dict(rol=0, ror=1, rcl=2, rcr=3, shl=4, shr=5, sar=7)
UNARY = {"not": 2, "neg": 3, "mul": 4, "div": 6}
JCC = dict(jo=0, jno=1, jc=2, jb=2, jnc=3, jae=3, jz=4, je=4, jnz=5, jne=5,
           jbe=6, ja=7, js=8, jns=9, jp=10, jnp=11, jl=12, jge=13, jle=14,
           jg=15)
LOOP = dict(loopnz=0xE0, loopz=0xE1, loop=0xE2, jcxz=0xE3)


def modrm(a, reg, op):
    op = op.lower() if op.lower() in R8 or op.lower() in R16 else op
    if op in R8 or op in R16:
        return [0xC0 | reg << 3 | (R8.get(op, R16.get(op)))]
    inner = op[1:-1].replace(" ", "")
    m = re.fullmatch(r"((?:bx|bp)(?:\+(?:si|di))?|si|di)(?:([+-].+))?", inner)
    if not m:
        return [reg << 3 | 6] + a.le(a.word(inner))
    rm, disp = MEM[m.group(1)], a.ev(m.group(2).lstrip("+") if m.group(2)
                                     else "0")
    if not disp and rm != 6:
        return [reg << 3 | rm]
    if -128 <= disp <= 127 and not re.search(r"[A-Za-z_]", m.group(2) or ""):
        return [0x40 | reg << 3 | rm, disp & 0xFF]
    return [0x80 | reg << 3 | rm] + a.le(disp)


def encode(a, mn, ops):
    if mn in PREFIX:
        inner = ops[0].split(None, 1)
        rest = [inner[1]] + ops[1:] if len(inner) > 1 else []
        return [PREFIX[mn]] + encode(a, inner[0].lower(), rest)
    if mn in PLAIN:
        return PLAIN[mn]
    size = None
    for i, o in enumerate(ops):
        if m := re.match(r"(byte|word)\s+(?=\[)", o):
            size = m.group(1) == "word"
            ops[i] = o[m.end():]
    low = [o.lower() for o in ops]
    kind = ["r8" if o in R8 else "r16" if o in R16 else "seg" if o in SEG
            else "mem" if o[0] == "[" else "imm" for o in low]
    wide = "r16" in kind if size is None else size
    imm = (lambda t: a.le(a.word(t))) if wide else (lambda t: [a.byte(t)])
    if mn in JCC:
        return [0x70 | JCC[mn], a.rel(ops[0], 2)]
    if mn in LOOP:
        return [LOOP[mn], a.rel(ops[0], 2)]
    if mn == "jmp":
        if ":" in ops[0]:
            seg, off = ops[0].split(":")
            return [0xEA] + a.le(a.word(off)) + a.le(a.word(seg))
        if low[0].startswith("short "):
            return [0xEB, a.rel(ops[0][6:], 2)]
        return [0xE9] + a.le(a.rel(ops[0], 3, 16))
    if mn == "call":
        return [0xE8] + a.le(a.rel(ops[0], 3, 16))
    if mn == "mov":
        if kind == ["seg", "r16"]:
            return [0x8E] + modrm(a, SEG[low[0]], ops[1])
        if kind == ["r16", "seg"]:
            return [0x8C] + modrm(a, SEG[low[1]], ops[0])
        if kind == ["r8", "imm"]:
            return [0xB0 | R8[low[0]], a.byte(ops[1])]
        if kind == ["r16", "imm"]:
            return [0xB8 | R16[low[0]]] + a.le(a.word(ops[1]))
        if kind == ["mem", "imm"]:
            return [0xC6 | wide] + modrm(a, 0, ops[0]) + imm(ops[1])
        if kind[0] == "mem":
            return [0x88 | wide] + modrm(a, (R8 | R16)[low[1]], ops[0])
        return [0x8A | wide] + modrm(a, (R8 | R16)[low[0]], ops[1])
    if mn in ALU:
        n = ALU[mn] << 3
        if kind[1] == "imm":
            if low[0] in ("al", "ax"):
                return [n | 4 | wide] + imm(ops[1])
            v = a.ev(ops[1])
            if wide and -128 <= v <= 127:
                return [0x83] + modrm(a, ALU[mn], ops[0]) + [v & 0xFF]
            return [0x80 | wide] + modrm(a, ALU[mn], ops[0]) + imm(ops[1])
        if kind[0] == "mem":
            return [n | wide] + modrm(a, (R8 | R16)[low[1]], ops[0])
        return [n | 2 | wide] + modrm(a, (R8 | R16)[low[0]], ops[1])
    if mn == "test":
        if kind[1] == "imm":
            if low[0] in ("al", "ax"):
                return [0xA8 | wide] + imm(ops[1])
            return [0xF6 | wide] + modrm(a, 0, ops[0]) + imm(ops[1])
        return [0x84 | wide] + modrm(a, (R8 | R16)[low[1]], ops[0])
    if mn in SHIFT:
        op = 0xD2 if low[1] == "cl" else 0xD0
        wide = kind[0] == "r16" if size is None else size
        return [op | wide] + modrm(a, SHIFT[mn], ops[0])
    if mn in UNARY:
        return [0xF6 | wide] + modrm(a, UNARY[mn], ops[0])
    if mn in ("inc", "dec"):
        n = (mn == "dec") << 3
        if kind[0] == "r16":
            return [0x40 | n | R16[low[0]]]
        return [0xFE | wide] + modrm(a, n >> 3, ops[0])
    if mn in ("push", "pop"):
        n = mn == "pop"
        if kind[0] == "seg":
            return [0x06 | SEG[low[0]] << 3 | n]
        return [0x50 | n << 3 | R16[low[0]]]
    if mn == "xchg":
        if low[0] == "ax" and kind[1] == "r16":
            return [0x90 | R16[low[1]]]
        return [0x86 | wide] + modrm(a, (R8 | R16)[low[0]], ops[1])
    if mn in ("in", "out"):
        port, acc = (1, 0) if mn == "in" else (0, 1)
        n = 0xE4 | (mn == "out") << 1 | (low[acc] == "ax")
        return [n | 8] if low[port] == "dx" else [n, a.byte(ops[port])]
    raise AsmError(f"unknown instruction {mn} {', '.join(ops)}")
