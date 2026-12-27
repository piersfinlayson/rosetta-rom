#!/usr/bin/env python3
"""Assemble src/ into build/rosetta_xmas.bin and the 512KB Amiga image."""
import json
import sys
from pathlib import Path

from asm.core import SIZE, Assembler

ROOT = Path(__file__).parent
SOURCES = ["header", "data", "tables", "names", "z80", "i8085", "mos6502",
           "m6803", "m6809", "i8088", "pdp11", "s2650", "tms9900", "m68k",
           "f8", "cdp1802"]


def amiga(image, start):
    """A 512KB Kickstart image. Bootloaders jump to the start address after the
    ROM's copy at address 0 is switched off, so the first copy's is changed to
    one that doesn't depend on it."""
    first = image[:4] + start.to_bytes(4, "big") + image[8:]
    return first + image * 63


def main():
    a = Assembler()
    image = a.assemble([ROOT / "src" / f"{s}.s" for s in SOURCES])
    out = ROOT / "build"
    out.mkdir(exist_ok=True)
    rom = bytes(b or 0 for b in image)
    (out / "rosetta_xmas.bin").write_bytes(rom)
    start = 0xFC0000 + a.symbols["m68k:amiga.high"][1]
    (out / "rosetta_xmas_amiga_512k.bin").write_bytes(amiga(rom, start))
    (out / "listing.json").write_text(json.dumps(a.listing))
    free, run = [], 0
    for i, b in enumerate(image + [0]):
        if b is None:
            run += 1
        elif run:
            free.append((i - run, run))
            run = 0
    print(f"{SIZE - sum(n for _, n in free)} of {SIZE} bytes used")
    if "-v" in sys.argv:
        for at, n in free:
            print(f"  free {at:04X}-{at + n - 1:04X} {n}")


if __name__ == "__main__":
    main()
