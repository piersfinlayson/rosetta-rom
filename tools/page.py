#!/usr/bin/env python3
"""Build build/explorer.html from the image and the last test run."""
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "test"))
from machines import ABOUT  # noqa: E402

J, H, V = "jump", "harmless", "value"
SKIP = "skip"
# How each CPU reads the bytes from an offset, as (length, meaning, kind).
VIEWS = [
    (0x0000, "The first 16 bytes, where eight CPU families start", [
        ("Z80", [(3, "JP 0213", J)]),
        ("8085", [(3, "JMP 0213", J)]),
        ("TMS9900", [(2, "workspace", V), (2, "start: 0200", J)]),
        ("68000", [(4, "stack pointer", V), (4, "start: 001B08", J)]),
        ("PDP-11", [(2, "MOV (PC),R3", H), (2, "BR 0008", J), (4, "", SKIP),
                    (2, "BR 0050", J)]),
        ("2650", [(1, "STRZ", H), (1, "SPSL", H), (1, "LODZ", H),
                  (1, "LODZ", H), (2, "BSTR 0006", J), (2, "BCTR 0010", J)]),
        ("1802", [(3, "LBDF 1302", J), (1, "LDN", H), (1, "SKP", J),
                  (1, "", SKIP), (1, "INC", H), (1, "LDN", H), (1, "DEC", H),
                  (1, "LDN", H), (3, "LBR 0F00", J)]),
        ("F8", [(1, "AS", H), (1, "SL", H), (1, "LR", H), (1, "LR", H),
                (1, "DS", H), (1, "LR", H), (1, "EI", H), (1, "LR", H),
                (2, "XI 01", H), (1, "AS", H), (1, "LR", H), (1, "LR", H),
                (2, "BR 0014", J)]),
    ]),
    (0x1FE0, "The start code the 6803 and 6809 share", [
        ("6803", [(3, "LDAA BFF0", H), (2, "CMPA #EA", H), (2, "BEQ", J),
                  (3, "JMP F874", J), (3, "JMP coco", J)]),
        ("6809", [(3, "LDA BFF0", H), (2, "CMPA #EA", H), (2, "BEQ", J),
                  (3, "JMP F874", J), (3, "JMP coco", J)]),
    ]),
    (0x1FF0, "The last 16 bytes, where the other CPUs start", [
        ("8088", [(5, "JMP F000:EC40", J)]),
        ("6502", [(10, "", SKIP), (2, "NMI", V), (2, "start: F306", J)]),
        ("6803", [(14, "", SKIP), (2, "start: FFE0", J)]),
        ("6809", [(14, "", SKIP), (2, "start: FFE0", J)]),
    ]),
]


def main():
    image = (ROOT / "build" / "rosetta_xmas.bin").read_bytes()
    reads = json.loads((ROOT / "build" / "reads.json").read_text())
    machines = []
    for name, (title, family, cpu, seen) in ABOUT.items():
        shot = sorted((ROOT / "build" / "test" / name).glob("*.png"))[-1]
        machines.append(dict(
            id=name, title=title, family=family, cpu=cpu, seen=seen,
            reads=reads[name],
            shot=base64.b64encode(shot.read_bytes()).decode()))
    listing = json.loads((ROOT / "build" / "listing.json").read_text())
    data = dict(image=image.hex(), listing=listing, machines=machines,
                views=[dict(at=a, title=t, rows=r) for a, t, r in VIEWS])
    page = (ROOT / "tools" / "page.html").read_text()
    text = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    out = ROOT / "build" / "explorer.html"
    out.write_text(page.replace("/*DATA*/null", text))
    print(f"{out.name}: {out.stat().st_size // 1024}KB, "
          f"{len(machines)} machines")


if __name__ == "__main__":
    main()
