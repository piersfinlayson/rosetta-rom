"""The machines the image is tested on, and how each one's boot ROM is cut
from it."""
from font import (FONT, apple2e_font, apple2p_font, cd2650_font, cga_font,
                  glyphs, narrow, vt102_font)


def whole(image):
    return image


def repeat(n):
    return lambda image: image * n


def first(n):
    return lambda image: image[:n]


def part(start, end):
    return lambda image: image[start:end]


def lane(n):
    """One byte lane of a 16-bit ROM."""
    return lambda image: image[n::2]


def fixed(data):
    """The image's own font, for a machine with a separate character ROM."""
    return lambda image: data


MACHINES = {
    "zx81": dict(system="zx81", roms={"zx81b.rom": whole}),
    "spectrum": dict(system="spectrum", roms={"spectrum.rom": repeat(2)}),
    "coleco": dict(system="coleco",
                   roms={"313_10031-4005_73108a.u2": whole}),
    "sms": dict(system="sms1", roms={"mpr-10052.rom": whole}),
    "m5": dict(system="m5", roms={"sordjap.ic21": whole},
               media={"blank.bin": bytes(8192)},
               args=["-cart1", "blank.bin"]),
    "mtx": dict(system="mtx500", roms={"mtx1a.9h": whole}),
    "vz200": dict(system="vz200", roms={"vtechv20.u09": whole}),
    "aquarius": dict(system="aquarius",
                     roms={"aq_s2.u2": whole,
                           "aq2.u5": fixed(glyphs(FONT, 256))}),
    "trs80m3": dict(system="trs80m3",
                    roms={"8041364.u104": whole,
                          "8044316a.u36": fixed(glyphs(FONT, 256))}),
    "c64": dict(system="c64p", roms={"901227-03.u4": whole},
                dumps=["906114-01.u17"]),
    "vic20": dict(system="vic20", roms={"901486-06.ue12": whole}),
    "vic20p": dict(system="vic20p", roms={"901486-07.ue12": whole}),
    "plus4": dict(system="plus4p", roms={"318004-05.u24": repeat(2)}),
    "atari": dict(system="a800xl", roms={"co61598b.rom": repeat(2)}),
    "apple2e": dict(system="apple2e",
                    roms={"342-0134-a.64": whole,
                          "342-0133-a.chr": fixed(apple2e_font(FONT))}),
    "bbc": dict(system="bbcb", roms={"os12.rom": repeat(2)}),
    # FE34 is undefined at power-on. This value hides the I/O and displays the
    # wrong memory.
    "bbcm": dict(system="bbcm", roms={"mos320.ic24": repeat(16)},
                 poke="fe34=41"),
    "mc10": dict(system="mc10", roms={"mc10.rom": whole}),
    "coco": dict(system="coco", roms={"bas12.rom": whole}),
    "dragon": dict(system="dragon32",
                   roms={"dragon_data_ltd_1-1.ic17": whole}),
    "mo5": dict(system="mo5", roms={"mo5.i04": repeat(2)}),
    "vectrex": dict(system="vectrex", roms={"exec_rom.bin": whole}),
    "pc": dict(system="ibm5150",
               roms={"1501476.u33": whole,
                     "5788005.u33": fixed(cga_font(FONT))}),
    "pc_mda": dict(system="ibm5150", args=["-isa1", "mda"],
                   roms={"1501476.u33": whole,
                         "5788005.u33": fixed(cga_font(FONT))}),
    "bk0010": dict(system="bk0010", roms={"monit10.rom": whole}),
    "ti99": dict(system="ti99_4a", roms={"994a_rom_hb.u610": lane(0),
                                         "994a_rom_lb.u611": lane(1)}),
    "cd2650": dict(system="cd2650",
                   roms={"cd2650.rom": first(1024),
                         "char.rom": fixed(cd2650_font(FONT))}),
    "channelf": dict(system="channelf",
                     roms={"sl90025.rom": part(0, 1024),
                           "sl31254.rom": part(1024, 2048)}),
    "ql": dict(system="ql", roms={"ql.js 0000.ic33": repeat(4),
                                  "ql.js 8000.ic34": repeat(2)}),
    "amiga": dict(system="a500", roms={"315093-02.u2": repeat(32)}),
    "comx35": dict(system="comx35p", roms={"comx_10.u21": repeat(2)},
                   args=["-exp", ""]),
    "vt102": dict(system="vt102",
                  roms={"23-226e4-00.e71": whole,
                        "23-018e2-00.e3": fixed(vt102_font(FONT))}),
    "alice": dict(system="alice", roms={"alice.rom": whole}),
    "ts1000": dict(system="ts1000", roms={"zx81a.rom": whole}),
    "mtx512": dict(system="mtx512", roms={"mtx1a.9h": whole}),
    "xt": dict(system="ibm5160",
               roms={"62x0890.u18": repeat(4),
                     "5788005.u33": fixed(cga_font(FONT))}),
    "a600": dict(system="a600", roms={"391304-02.u6": repeat(64)},
                 # The keyboard controller resets the Amiga unless it is
                 # running its program.
                 dumps=["6570-036"]),
    "a2000": dict(system="a2000", roms={"315093-02.u2": repeat(32)}),
    "atari800": dict(system="a800",
                     roms={"co12499b.rom": part(0, 0x1000),
                           "co14599b.rom": part(0x1000, 0x2000)}),
    "apple2p": dict(system="apple2p",
                    roms={"341-0013.e0": part(0, 0x800),
                          "341-0014.e8": part(0x800, 0x1000),
                          "341-0015.f0": part(0x1000, 0x1800),
                          "341-0020-00.f8": part(0x1800, 0x2000),
                          "341-0036.chr":
                              fixed(apple2p_font(FONT))}),
    "trs80m1": dict(system="trs80l2",
                    roms={"rom-a.z1": part(0, 0x1000),
                          "rom-b.z2": part(0x1000, 0x2000),
                          "mcm6670p.z29":
                              fixed(narrow(glyphs(FONT, 128)))}),
    "c16": dict(system="c16p", roms={"318004-05.u4": repeat(2)}),
}

# CPU addresses the image appears at, where that isn't just 0-1FFF. An address
# modulo 8KB is the offset in the image.
HIGH = "e000-ffff"
BOTH = "c000-ffff"
MAPPED = {
    "spectrum": "0-3fff", "c64": HIGH, "vic20": HIGH, "vic20p": HIGH,
    "plus4": BOTH, "c16": BOTH, "atari": BOTH, "atari800": HIGH,
    "apple2e": HIGH, "apple2p": HIGH, "bbc": BOTH, "bbcm": BOTH, "mc10": HIGH,
    "alice": HIGH, "coco": "a000-bfff ffe0-ffff",
    "dragon": "a000-bfff ffe0-ffff", "mo5": BOTH, "vectrex": HIGH,
    "pc": "fe000-fffff", "pc_mda": "fe000-fffff", "xt": "f8000-fffff",
    "bk0010": "8000-9fff",
    "ql": "0-bfff", "amiga": "0-1fff fc0000-ffffff",
    "a600": "0-1fff f80000-ffffff",
    "a2000": "0-1fff fc0000-ffffff", "comx35": "0-3fff",
    "cd2650": "0-3ff", "channelf": "0-7ff",
}

# Machine, CPU family, CPU and the ROMs the image is divided or repeated into.
WHOLE = "one 8KB ROM"
ABOUT = {
    "zx81": ("Sinclair ZX81", "Z80", "Z80", WHOLE),
    "ts1000": ("Timex Sinclair 1000", "Z80", "Z80", WHOLE),
    "spectrum": ("ZX Spectrum", "Z80", "Z80", "16KB ROM, image repeated"),
    "coleco": ("ColecoVision", "Z80", "Z80", WHOLE),
    "sms": ("Sega Master System", "Z80", "Z80", WHOLE),
    "m5": ("Sord M5", "Z80", "Z80", WHOLE),
    "mtx": ("Memotech MTX500", "Z80", "Z80", WHOLE),
    "mtx512": ("Memotech MTX512", "Z80", "Z80", WHOLE),
    "vz200": ("VZ200", "Z80", "Z80", WHOLE),
    "aquarius": ("Mattel Aquarius", "Z80", "Z80", WHOLE),
    "trs80m1": ("TRS-80 Model I", "Z80", "Z80", "two 4KB ROMs"),
    "trs80m3": ("TRS-80 Model III", "Z80", "Z80", WHOLE),
    "vt102": ("DEC VT102", "8085", "8085", WHOLE),
    "c64": ("Commodore 64", "6502", "6510", WHOLE),
    "vic20": ("VIC-20", "6502", "6502", WHOLE),
    "plus4": ("Commodore Plus/4", "6502", "7501",
              "16KB ROM, image repeated"),
    "c16": ("Commodore 16", "6502", "7501", "16KB ROM, image repeated"),
    "atari800": ("Atari 800", "6502", "6502", "two 4KB ROMs"),
    "atari": ("Atari 800XL", "6502", "6502C", "16KB ROM, image repeated"),
    "apple2p": ("Apple II Plus", "6502", "6502", "four 2KB ROMs"),
    "apple2e": ("Apple IIe", "6502", "6502", WHOLE),
    "bbc": ("BBC Micro", "6502", "6502", "16KB ROM, image repeated"),
    "bbcm": ("BBC Master", "6502", "65C12", "128KB ROM, image repeated"),
    "mc10": ("Tandy MC-10", "6803", "6803", WHOLE),
    "alice": ("Matra Alice", "6803", "6803", WHOLE),
    "coco": ("TRS-80 Color Computer", "6809", "6809E", WHOLE),
    "dragon": ("Dragon 32", "6809", "6809E", WHOLE),
    "mo5": ("Thomson MO5", "6809", "6809E", "16KB ROM, image repeated"),
    "vectrex": ("Vectrex", "6809", "6809", WHOLE),
    "ql": ("Sinclair QL", "68000", "68008", "48KB of ROM, image repeated"),
    "amiga": ("Amiga 500", "68000", "68000", "256KB ROM, image repeated"),
    "a600": ("Amiga 600", "68000", "68000", "512KB ROM, image repeated"),
    "a2000": ("Amiga 2000", "68000", "68000", "256KB ROM, image repeated"),
    "pc": ("IBM PC", "8088", "8088", WHOLE),
    "xt": ("IBM PC XT", "8088", "8088", "32KB ROM, image repeated"),
    "bk0010": ("Elektronika BK-0010", "PDP-11", "K1801VM1", WHOLE),
    "ti99": ("TI-99/4A", "TMS9900", "TMS9900",
             "two 4KB ROMs, even and odd bytes"),
    "comx35": ("COMX-35", "1802", "CDP1802", "16KB ROM, image repeated"),
    "channelf": ("Fairchild Channel F", "F8", "F8",
                 "two 1KB ROMs, so the first 2KB"),
    "cd2650": ("Central Data 2650", "2650", "2650",
               "one 1KB ROM, so the first 1KB"),
}

# An offset each CPU family reads after a reset and at no other time. The 1802
# also reads 0 when it sends the video chip that address.
FIRST_READ = {"6502": 0x1FFC, "6803": 0x1FFE, "6809": 0x1FFE, "8088": 0x1FF0,
              "68000": 4, "TMS9900": 2, "1802": 1}


def reset_address(name):
    """The CPU address of that offset."""
    family = {"vic20p": "6502", "pc_mda": "8088"}.get(name) or ABOUT[name][1]
    ranges = MAPPED.get(name, "0-1fff").split()
    offset = FIRST_READ.get(family, 0)
    if offset < 0x1000:
        return int(ranges[0].split("-")[0], 16) + offset
    return int(ranges[-1].split("-")[1], 16) - 0x1FFF + offset
