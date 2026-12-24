#!/usr/bin/env python3
"""Record which bytes of the image each machine reads, into
build/reads.json."""
import json
import sys
from concurrent.futures import ThreadPoolExecutor

import run
from machines import MACHINES, MAPPED

SECONDS = "4"          # emulated. Every read runs a Lua function, so it's slow


def record(name):
    """Return one digit for each byte, 1 if it was read. Uses the ROMs run.py
    left in place."""
    m = MACHINES[name]
    work = run.OUT / name
    out = work / "reads.txt"
    out.unlink(missing_ok=True)
    run.mame(m["system"], work, SECONDS, "reads.lua", m.get("args", []),
             {"READS_CPU": run.first_cpu(run.listxml(m["system"])),
              "READS_RANGES": MAPPED.get(name, "0-1fff"),
              "READS_OUT": str(out)})
    return name, out.read_text()


if __name__ == "__main__":
    with ThreadPoolExecutor(6) as pool:
        reads = dict(pool.map(record, sys.argv[1:] or MACHINES))
    for name, bits in reads.items():
        print(f"{name:10} {bits.count('1'):5} bytes")
    (run.ROOT / "build" / "reads.json").write_text(json.dumps(reads))
