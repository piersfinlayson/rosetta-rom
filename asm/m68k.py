import re
from .core import AsmError

BIG_ENDIAN = True
CC = {c: i for i, c in enumerate(
    "t f hi ls cc cs ne eq vc vs pl mi ge lt gt le".split())}
SIZES = {"b": 0, "w": 1, "l": 2}
MOVE = {"b": 1, "w": 3, "l": 2}
IMM = dict(ori=0, andi=2, subi=4, addi=6, eori=10, cmpi=12)
BITOP = dict(btst=0, bchg=1, bclr=2, bset=3)
SHIFT = {"as": 0, "ls": 1, "ro": 3}
UNARY = {"clr": 0x42, "neg": 0x44, "not": 0x46, "tst": 0x4A}


def reg(o):
    o = "a7" if o.lower() == "sp" else o.lower()
    if re.fullmatch(r"[ad][0-7]", o):
        return (o[0] == "a", int(o[1]))


def ea(a, o, size, ext):
    """Return mode<<3|reg and the extension bytes. `ext` is the number of
    bytes between the instruction's start and this operand's extension."""
    if r := reg(o):
        return r[0] << 3 | r[1], []
    if o[0] == "#":
        v = a.ev(o[1:])
        if size == "l":
            return 0x3C, a.be(v >> 16) + a.be(v)
        return 0x3C, a.be(v & 0xFF if size == "b" else v)
    if m := re.fullmatch(r"(-?)\((a[0-7]|sp)\)(\+?)", o, re.I):
        n = reg(m.group(2))[1]
        return {("", ""): 2, ("", "+"): 3, ("-", ""): 4}[
            m.group(1), m.group(3)] << 3 | n, []
    if m := re.fullmatch(r"(.*)\((a[0-7]|sp|pc)(?:,\s*([ad][0-7])\.([wl]))?\)",
                         o, re.I):
        disp, base, idx, isz = m.groups()
        pc = base.lower() == "pc"
        v = a.ev(disp or "0") - (a.pc + ext if pc else 0)
        if idx:
            r = reg(idx)
            mode = 0x3B if pc else 6 << 3 | reg(base)[1]
            return mode, [r[0] << 7 | r[1] << 4 | (isz.lower() == "l") << 3,
                          v & 0xFF]
        return 0x3A if pc else 5 << 3 | reg(base)[1], a.be(v)
    if o.lower().endswith(".w"):
        return 0x38, a.be(a.ev(o[:-2]))
    v = a.ev(o[:-2] if o.lower().endswith(".l") else o)
    return 0x39, a.be(v >> 16) + a.be(v)


def register_mask(text):
    mask = 0
    for part in text.split("/"):
        first, _, last = part.partition("-")
        (area, lo), (_, hi) = reg(first), reg(last or first)
        for n in range(lo, hi + 1):
            mask |= 1 << area * 8 + n
    return mask


def encode(a, mn, ops):
    mn, _, size = mn.partition(".")
    sz = SIZES.get(size, 1)
    if mn in ("rts", "nop", "rte"):
        return a.be({"rts": 0x4E75, "nop": 0x4E71, "rte": 0x4E73}[mn])
    if mn == "moveq":
        return [0x70 | reg(ops[1])[1] << 1, a.byte(ops[0][1:])]
    if mn in ("move", "movea"):
        if ops[1].lower() == "sr":
            m, x = ea(a, ops[0], "w", 2)
            return a.be(0x46C0 | m) + x
        s, sx = ea(a, ops[0], size or "w", 2)
        d, dx = ea(a, ops[1], size or "w", 2 + len(sx))
        return a.be(MOVE[size or "w"] << 12 | (d & 7) << 9 | d >> 3 << 6
                    | s) + sx + dx
    if mn == "movem":
        store = ops[1][0] == "-"
        mask = register_mask(ops[not store])
        if store:
            mask = int(f"{mask:016b}"[::-1], 2)
        m, x = ea(a, ops[store], size, 4)
        return a.be((0x4880 if store else 0x4C80) | (size == "l") << 6
                    | m) + a.be(mask) + x
    if mn == "lea":
        m, x = ea(a, ops[0], "l", 2)
        return a.be(0x41C0 | reg(ops[1])[1] << 9 | m) + x
    if mn in ("jmp", "jsr"):
        m, x = ea(a, ops[0], "l", 2)
        return a.be((0x4EC0 if mn == "jmp" else 0x4E80) | m) + x
    if mn == "swap":
        return a.be(0x4840 | reg(ops[0])[1])
    if mn == "ext":
        return a.be((0x48C0 if size == "l" else 0x4880) | reg(ops[0])[1])
    if mn in UNARY:
        m, x = ea(a, ops[0], size, 2)
        return a.be(UNARY[mn] << 8 | sz << 6 | m) + x
    if mn in ("addq", "subq"):
        m, x = ea(a, ops[1], size, 2)
        return a.be(0x5000 | (a.ev(ops[0][1:]) & 7) << 9
                    | (mn == "subq") << 8 | sz << 6 | m) + x
    if mn in BITOP:
        n = BITOP[mn] << 6
        if ops[0][0] == "#":
            m, x = ea(a, ops[1], "b", 4)
            return a.be(0x0800 | n | m) + a.be(a.ev(ops[0][1:])) + x
        m, x = ea(a, ops[1], "b", 2)
        return a.be(0x0100 | reg(ops[0])[1] << 9 | n | m) + x
    if mn[:2] in SHIFT and mn[2:] in ("l", "r"):
        n = 0xE000 | (mn[2] == "l") << 8 | sz << 6 | SHIFT[mn[:2]] << 3
        if ops[0][0] == "#":
            return a.be(n | (a.ev(ops[0][1:]) & 7) << 9 | reg(ops[1])[1])
        return a.be(n | 0x20 | reg(ops[0])[1] << 9 | reg(ops[1])[1])
    if mn in ("bra", "bsr") or mn[0] == "b" and mn[1:] in CC:
        cc = {"bra": 0, "bsr": 1}.get(mn, CC.get(mn[1:]))
        if size == "w":
            return a.be(0x6000 | cc << 8) + a.be(a.rel(ops[0], 2, 16))
        return [0x60 | cc, a.rel(ops[0], 2)]
    if mn[:2] == "db" and (mn[2:] in CC or mn == "dbra"):
        cc = 1 if mn == "dbra" else CC[mn[2:]]
        return a.be(0x50C8 | cc << 8 | reg(ops[0])[1]) + a.be(
            a.rel(ops[1], 2, 16))
    if mn in ("mulu", "divu"):
        m, x = ea(a, ops[0], "w", 2)
        return a.be((0xC0C0 if mn == "mulu" else 0x80C0)
                    | reg(ops[1])[1] << 9 | m) + x
    if mn in IMM or mn in ("add", "sub", "and", "or", "eor", "cmp", "adda",
                           "suba", "cmpa"):
        dst = reg(ops[1])
        if dst and dst[0]:
            base = {"add": 0xD0C0, "sub": 0x90C0, "cmp": 0xB0C0}[mn[:3]]
            m, x = ea(a, ops[0], size, 2)
            return a.be(base | dst[1] << 9 | (size == "l") << 8 | m) + x
        if ops[0][0] == "#":
            n = IMM[mn if mn in IMM else mn + "i"]
            _, sx = ea(a, ops[0], size, 2)
            m, x = ea(a, ops[1], size, 2 + len(sx))
            return a.be(n << 8 | sz << 6 | m) + sx + x
        base = {"add": 0xD000, "sub": 0x9000, "and": 0xC000, "or": 0x8000,
                "eor": 0xB000, "cmp": 0xB000}[mn]
        if dst and mn != "eor":
            m, x = ea(a, ops[0], size, 2)
            return a.be(base | dst[1] << 9 | sz << 6 | m) + x
        m, x = ea(a, ops[1], size, 2)
        return a.be(base | reg(ops[0])[1] << 9 | 0x100 | sz << 6 | m) + x
    raise AsmError(f"unknown instruction {mn} {', '.join(ops)}")
