#!/usr/bin/env python3
"""Record each machine with sound and check it plays the ROM's tune.

usage: tune.py [machine ...]"""
import array
import json
import math
import sys
import wave
from concurrent.futures import ProcessPoolExecutor

import run
from machines import MACHINES

SILENT = {"cd2650", "channelf", "ql", "vt102", "zx81", "ts1000"}
RATE = 48000
SEMITONES = [0, 2, 4, 5, 7, 9, 10, 12]      # above D


def expected():
    """The tune as (semitone above D, length in quavers)."""
    listing = json.loads((run.ROOT / "build" / "listing.json").read_text())
    at = min(entry[0] for entry in listing if entry[2] == "tune")
    tune = run.IMAGE[at:run.IMAGE.index(0, at)]
    return [(SEMITONES[n & 7], n >> 3) for n in tune]


def pitch(s):
    """Fundamental frequency of samples `s` by autocorrelation, or None."""
    mean = sum(s) / len(s)
    s = [v - mean for v in s]
    energy = sum(v * v for v in s)
    if energy / len(s) < 2000:
        return None
    n = len(s) // 2
    lags = range(RATE // 4 // 1500, RATE // 4 // 60)
    score = [sum(s[i] * s[i + lag] for i in range(n)) for lag in lags]
    best = max(score)
    for i in range(1, len(score) - 1):
        if score[i] > 0.85 * best and score[i - 1] <= score[i] >= score[i + 1]:
            a, b, c = score[i - 1:i + 2]
            shift = 0.5 * (a - c) / (a - 2 * b + c) if a - 2 * b + c else 0
            return RATE / 4 / (lags[i] + shift)
    return None


def heard(path):
    """The notes in a recording as (frequency, start time)."""
    with wave.open(str(path)) as w:
        channels = w.getnchannels()
        data = array.array("h", w.readframes(w.getnframes()))
    mono = [sum(data[i:i + channels]) for i in range(0, len(data), channels)]
    mono = [sum(mono[i:i + 4]) / 4 for i in range(0, len(mono) - 3, 4)]
    step, size = 120, 480                    # 10ms and 40ms
    notes, run_of = [], []
    for at in range(0, len(mono) - size, step):
        f = pitch(mono[at:at + size])
        same = run_of and f and abs(math.log2(f / run_of[0])) < 0.045
        if run_of and not same:
            if len(run_of) >= 6:
                notes.append((sorted(run_of)[len(run_of) // 2],
                              at * 4 / RATE - len(run_of) * 0.01))
            run_of = []
        if f:
            run_of.append(f)
    return notes


def intervals(notes):
    """(semitones, time since the last change) for each change of pitch.
    `notes` are (semitone, start)."""
    out, (pitch, start) = [], notes[0]
    for p, s in notes[1:]:
        if round(p - pitch):
            out.append((round(p - pitch), s - start))
            pitch, start = p, s
    return out


def longest_match(got, want):
    """The number of changes that match in a row, and seconds a quaver."""
    best, tempo = 0, 0
    for g in range(len(got)):
        for w in range(len(want)):
            n = 0
            while (g + n < len(got) and w + n < len(want)
                   and got[g + n][0] == want[w + n][0]):
                n += 1
            if n > best:
                best = n
                # The first may be cut short.
                tempo = (sum(t for _, t in got[g + 1:g + n])
                         / max(1, sum(t for _, t in want[w + 1:w + n])))
    return best, tempo


def check(name):
    """Return a report and whether the tune is right."""
    problems = run.run(name, wav=True)
    if problems:
        return ", ".join(problems), False
    notes = heard(run.OUT / name / "sound.wav")
    if not notes:
        return "silent", False
    got = intervals([(12 * math.log2(f), at) for f, at in notes])
    at, score = 0, []
    for semitone, quavers in expected() * 2:
        score.append((semitone, at))
        at += quavers
    middle = sorted(f for f, _ in notes)[len(notes) // 2]
    good, tempo = longest_match(got, intervals(score))
    # Some sound chips hum at power-on, which is one more change of pitch.
    return (f"{good:3} of {len(got):3} pitch changes match, {tempo:.2f}s a "
            f"quaver, middle note {middle:4.0f}Hz",
            good >= 8 and good >= len(got) - 1)


if __name__ == "__main__":
    names = sys.argv[1:] or [m for m in MACHINES if m not in SILENT]
    failed = 0
    with ProcessPoolExecutor(6) as pool:
        for name, (report, good) in zip(names, pool.map(check, names)):
            print(f"{name:10} {report}{'' if good else '  FAILED'}")
            failed += not good
    sys.exit(f"{failed} of {len(names)} failed" if failed else 0)
