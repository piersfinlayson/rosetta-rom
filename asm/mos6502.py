import re
from .core import AsmError

BIG_ENDIAN = False
IMPLIED = dict(
    brk=0x00, clc=0x18, sec=0x38, cli=0x58, sei=0x78, clv=0xB8, cld=0xD8,
    sed=0xF8, php=0x08, plp=0x28, pha=0x48, pla=0x68, rti=0x40, rts=0x60,
    tax=0xAA, txa=0x8A, tay=0xA8, tya=0x98, tsx=0xBA, txs=0x9A, inx=0xE8,
    dex=0xCA, iny=0xC8, dey=0x88, nop=0xEA)
BRANCH = dict(bpl=0x10, bmi=0x30, bvc=0x50, bvs=0x70, bcc=0x90, bcs=0xB0,
              bne=0xD0, beq=0xF0)
# imm, zp, zpx, abs, absx, absy, (ind,x), (ind),y
ALU = dict(ora=0x00, eor=0x40, adc=0x60, sta=0x80, lda=0xA0, cmp=0xC0,
           sbc=0xE0)
ALU["and"] = 0x20
ALU_MODE = dict(imm=0x09, zp=0x05, zpx=0x15, abs=0x0D, absx=0x1D, absy=0x19,
                indx=0x01, indy=0x11)
SHIFT = dict(asl=0x00, rol=0x20, lsr=0x40, ror=0x60, dec=0xC0, inc=0xE0)
SHIFT_MODE = dict(a=0x0A, zp=0x06, zpx=0x16, abs=0x0E, absx=0x1E)
OTHER = {
    "ldx": dict(imm=0xA2, zp=0xA6, zpy=0xB6, abs=0xAE, absy=0xBE),
    "ldy": dict(imm=0xA0, zp=0xA4, zpx=0xB4, abs=0xAC, absx=0xBC),
    "stx": dict(zp=0x86, zpy=0x96, abs=0x8E),
    "sty": dict(zp=0x84, zpx=0x94, abs=0x8C),
    "cpx": dict(imm=0xE0, zp=0xE4, abs=0xEC),
    "cpy": dict(imm=0xC0, zp=0xC4, abs=0xCC),
    "bit": dict(zp=0x24, abs=0x2C),
    "jmp": dict(abs=0x4C, ind=0x6C),
    "jsr": dict(abs=0x20),
}


def modes(mn):
    if mn in ALU:
        return {m: ALU[mn] | v for m, v in ALU_MODE.items()}
    if mn in SHIFT:
        return {m: SHIFT[mn] | v for m, v in SHIFT_MODE.items()}
    return OTHER.get(mn, {})


def encode(a, mn, ops):
    if mn in IMPLIED and not ops:
        return [IMPLIED[mn]]
    if mn in BRANCH:
        return [BRANCH[mn], a.rel(ops[0], 2)]
    table = modes(mn)
    text = ",".join(ops)
    if not ops or text.lower() == "a":
        return [table["a"]]
    if text[0] == "#":
        return [table["imm"], a.byte(text[1:])]
    if m := re.fullmatch(r"\((.+),\s*[xX]\)", text):
        return [table["indx"], a.byte(m.group(1))]
    if m := re.fullmatch(r"\((.+)\),\s*[yY]", text):
        return [table["indy"], a.byte(m.group(1))]
    if m := re.fullmatch(r"\((.+)\)", text):
        return [table["ind"]] + a.le(a.word(m.group(1)))
    index = ops[1].lower() if len(ops) == 2 else ""
    v = a.word(ops[0])
    if v < 0x100 and "zp" + index in table:
        return [table["zp" + index], v]
    if "abs" + index in table:
        return [table["abs" + index]] + a.le(v)
    raise AsmError(f"unknown instruction {mn} {text}")
