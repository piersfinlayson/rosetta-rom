from .core import AsmError

BIG_ENDIAN = True
REGISTER = dict(ldn=0x00, inc=0x10, dec=0x20, lda=0x40, str=0x50, glo=0x80,
                ghi=0x90, plo=0xA0, phi=0xB0, sep=0xD0, sex=0xE0)
PLAIN = dict(
    idl=0x00, skp=0x38, irx=0x60, ret=0x70, dis=0x71, ldxa=0x72, stxd=0x73,
    adc=0x74, sdb=0x75, shrc=0x76, smb=0x77, sav=0x78, mark=0x79, req=0x7A,
    seq=0x7B, shlc=0x7E, nop=0xC4, lsnq=0xC5, lsnz=0xC6, lsnf=0xC7,
    lskp=0xC8, lsie=0xCC, lsq=0xCD, lsz=0xCE, lsdf=0xCF, ldx=0xF0, shr=0xF6,
    add=0xF4, sd=0xF5, sm=0xF7, shl=0xFE, xor=0xF3)
PLAIN |= {"or": 0xF1, "and": 0xF2}
IMMEDIATE = dict(adci=0x7C, sdbi=0x7D, smbi=0x7F, ldi=0xF8, ori=0xF9,
                 ani=0xFA, xri=0xFB, adi=0xFC, sdi=0xFD, smi=0xFF)
SHORT = dict(br=0x30, bq=0x31, bz=0x32, bdf=0x33, b1=0x34, b2=0x35, b3=0x36,
             b4=0x37, bnq=0x39, bnz=0x3A, bnf=0x3B, bn1=0x3C, bn2=0x3D,
             bn3=0x3E, bn4=0x3F)
LONG = dict(lbr=0xC0, lbq=0xC1, lbz=0xC2, lbdf=0xC3, lbnq=0xC9, lbnz=0xCA,
            lbnf=0xCB)


def encode(a, mn, ops):
    if mn in PLAIN and not ops:
        return [PLAIN[mn]]
    if mn in REGISTER:
        return [REGISTER[mn] | int(ops[0].lower().lstrip("r"), 16)]
    if mn in IMMEDIATE:
        return [IMMEDIATE[mn], a.byte(ops[0])]
    if mn in SHORT:
        to = a.ev(ops[0])
        if (to ^ a.pc + 1) >> 8 and a.final:
            raise AsmError(f"{ops[0]} is in another page")
        return [SHORT[mn], to & 0xFF]
    if mn in LONG:
        return [LONG[mn]] + a.be(a.word(ops[0]))
    if mn in ("out", "inp"):
        return [(0x60 if mn == "out" else 0x68) | a.ev(ops[0])]
    raise AsmError(f"unknown instruction {mn} {', '.join(ops)}")
