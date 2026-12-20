"""Measure native Mega-Sena scoring over prepared streams with exact output checks."""
import hashlib
import json
from math import comb
from pathlib import Path
import platform
import random
from statistics import median
import subprocess
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "out/brmega"
DRAW = {1, 2, 3, 4, 5, 60}


def prepare():
    rng = random.Random(20261220)
    rows, expected = [], []
    # Equal representation of all sizes and hit counts. Not a sample of players.
    other = sorted(set(range(1, 61)) - DRAW)
    for i in range(10500):
        n, h = 6 + (i // 7) % 15, i % 7
        ticket = rng.sample(sorted(DRAW), h) + rng.sample(other, n - h)
        rng.shuffle(ticket)
        rows.append("".join(f"{a:02}" for a in ticket) + "\n")
        counts = [comb(h, k) * comb(n - h, 6 - k) for k in (4, 5, 6)]
        expected.append(" ".join(map(str, [h, *counts])) + "\n")
    return "".join(rows).encode(), "".join(expected).encode()


def main():
    pool, gold = prepare()
    data, expected = pool * 100, gold * 100
    samples = []
    for i in range(4):
        start = perf_counter()
        output = subprocess.run([PROGRAM, "010203040560"], input=data, capture_output=True,
                                timeout=120, check=True).stdout
        seconds = perf_counter() - start
        if output != expected:
            raise RuntimeError("Unexpected verdict or incomplete output")
        if i:
            samples.append(seconds)
    cpu = next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
               if x.startswith("model name"))
    print(json.dumps(dict(rows=data.count(b"\n"), seed=20261220, pool=10500, warmups=1,
                          sha256=hashlib.sha256(PROGRAM.read_bytes()).hexdigest(),
                          cpu=cpu, machine=platform.machine(), samples_seconds=samples,
                          median_seconds=median(samples), mismatches=0), indent=2))


if __name__ == "__main__":
    main()
