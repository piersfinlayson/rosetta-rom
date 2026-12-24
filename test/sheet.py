#!/usr/bin/env python3
"""Join the last snapshot of each machine into one picture.

usage: sheet.py out.png columns [machine ...]"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import png
from machines import ABOUT

W, H, GAP = 320, 240, 8


def shrink(file):
    return png.scale(png.read(file), W, H)[2]


def main():
    out, cols, names = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    root = Path(__file__).resolve().parent.parent / "build" / "test"
    files = [sorted((root / n).glob("*.png"))[-1] for n in names or ABOUT]
    with ProcessPoolExecutor() as pool:
        shots = list(pool.map(shrink, files))
    grid_rows = -(-len(shots) // cols)
    width = cols * (W + GAP) + GAP
    blank = b"\x30" * (width * 3)
    rows = [blank] * GAP
    for r in range(grid_rows):
        line = shots[r * cols:(r + 1) * cols]
        for y in range(H):
            row = b"\x30" * GAP * 3
            for s in line:
                row += bytes(s[y]) + b"\x30" * GAP * 3
            rows.append(row.ljust(width * 3, b"\x30"))
        rows += [blank] * GAP
    png.write(Path(out), width, len(rows), rows)


if __name__ == "__main__":
    main()
