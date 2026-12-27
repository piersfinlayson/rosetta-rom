#!/usr/bin/env python3
"""Boot build/rosetta_xmas.bin on machines in MAME and take a snapshot of each.

usage: run.py [machine ...]"""
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from machines import MACHINES, reset_address

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "test"
IMAGE = (ROOT / "build" / "rosetta_xmas.bin").read_bytes()
# Without this SDL starts the real display and macOS switches Space, even with
# -video none.
ENV = {**os.environ, "SDL_VIDEODRIVER": "dummy"}
MISSING = re.compile(r"^(.+?) NOT FOUND \(", re.M)
# Dumps of chips that have to work for the machine to run, for example the
# C64's address decoder.
DUMPS = {file.name: file
         for folder in os.environ.get("ROSETTA_DUMPS", "").split(os.pathsep)
         if folder for file in Path(folder).iterdir()}


def listxml(system):
    return subprocess.run(["mame", "-listxml", system], capture_output=True,
                          text=True, env=ENV).stdout


def rom_sizes(xml):
    return {m[0]: int(m[1]) for m in
            re.findall(r'<rom name="([^"]+)"[^>]*? size="(\d+)"', xml)}


def first_cpu(xml):
    return ":" + re.search(r'<chip type="cpu" tag="([^"]+)"', xml).group(1)


def mame(system, work, seconds, script, args=(), env=()):
    """Run MAME headless and return its output. ROMs the image doesn't replace
    are blank files."""
    roms = work / "roms" / system
    roms.mkdir(parents=True, exist_ok=True)
    cmd = ["mame", system, "-rompath", str(work / "roms"), "-video", "none",
           "-sound", "none", "-nothrottle", "-noreadconfig", "-skip_gameinfo",
           "-seconds_to_run", str(seconds), "-snapshot_directory", str(work),
           "-snapview", "native", "-cfg_directory", str(work),
           "-nvram_directory", str(work), "-autoboot_script",
           str(ROOT / "test" / script), "-autoboot_delay", "0", *args]
    for _ in range(6):
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=work,
                           env={**ENV, **dict(env)})
        log = r.stdout + r.stderr
        missing = MISSING.findall(log)
        if not missing:
            break
        sizes = rom_sizes(listxml(system))
        for f in missing:
            (roms / f).write_bytes(bytes(sizes.get(f, 8192)))
    (work / "log.txt").write_text(" ".join(cmd) + "\n" + log)
    return log


def run(name, wav=False):
    """Boot a machine and return a list of what went wrong."""
    m = MACHINES[name]
    dumps = m.get("dumps", [])
    absent = [d for d in dumps if d not in DUMPS]
    if absent:
        return [f"requires a dump of {d} in ROSETTA_DUMPS" for d in absent]
    work = OUT / name
    roms = work / "roms" / m["system"]
    roms.mkdir(parents=True, exist_ok=True)
    for old in work.glob("*.png"):
        old.unlink()
    for file, data in m.get("media", {}).items():
        (work / file).write_bytes(data)
    for file in dumps:
        (roms / file).write_bytes(DUMPS[file].read_bytes())
    for file, cut in m["roms"].items():
        (roms / file).write_bytes(cut(IMAGE))
    args = m.get("args", [])
    if wav:
        args = [*args, "-wavwrite", str(work / "sound.wav")]
    log = mame(m["system"], work, 12, "snap.lua", args,
               {"SNAP_CPU": first_cpu(listxml(m["system"])),
                "SNAP_POKE": m.get("poke", ""),
                "SNAP_RESET": str(reset_address(name))})
    shots = list(work.glob("*.png"))
    restarts = re.search(r"^RESTARTS (\d+)", log, re.M)
    problems = []
    if not restarts:
        problems.append("didn't run")
    elif int(restarts[1]):
        problems.append(f"restarted {restarts[1]} times")
    if len({s.read_bytes() for s in shots}) < 2:
        problems.append("lights don't change")
    return problems


if __name__ == "__main__":
    names = sys.argv[1:] or list(MACHINES)
    failed = 0
    with ThreadPoolExecutor(6) as pool:
        for name, problems in zip(names, pool.map(run, names)):
            print(f"{name:10} {', '.join(problems) or 'ok'}")
            failed += bool(problems)
    sys.exit(f"{failed} of {len(names)} failed" if failed else 0)
