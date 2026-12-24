#!/usr/bin/env python3
"""Run the image in a 1541 and check that its light flashes the tune. The C64
it is attached to has blank ROMs."""
import re
import sys

import run
from tune import expected


def main():
    work = run.OUT / "c1541"
    roms = work / "roms" / "c64p"
    roms.mkdir(parents=True, exist_ok=True)
    for file in run.rom_sizes(run.listxml("c1541")):
        if ".uab5" in file:
            (roms / file).write_bytes(run.IMAGE)
    log = run.mame("c64p", work, 12, "led.lua")
    changes = [(int(on), float(at)) for on, at in
               re.findall(r"LED (\d) ([\d.]+)", log)]
    lit = [b - a for (on, a), (_, b) in zip(changes, changes[1:]) if on]
    unit = min(lit, default=1)
    got = [round(t / unit) for t in lit]
    want = [n for _, n in expected()][:len(got)]
    good = len(got) >= 8 and got == want
    print(f"c1541      {len(got)} flashes "
          + ("match the tune" if good else f"{got}, expected {want}"))
    return good


if __name__ == "__main__":
    sys.exit(not main())
