"""Independent subset enumeration and wire-level tests of the compiled Rattle CLI."""
from collections import Counter
from itertools import combinations
from math import comb
from pathlib import Path
import random
import subprocess

BINARY = Path(__file__).resolve().parents[1] / "out/brmega"
DRAW = (1, 2, 3, 4, 5, 60)


def wire(values):
    return "".join(f"{x:02d}" for x in values)


def run(draw, rows, status=0):
    p = subprocess.run([BINARY, draw], input="".join(row + "\n" for row in rows),
                       capture_output=True, text=True, timeout=30)
    if p.returncode != status:
        raise AssertionError((draw, p.returncode, p.stderr[:200]))
    return p.stdout.splitlines()


def expected(ticket, draw):
    hits = len(set(ticket).intersection(draw))
    misses = len(ticket) - hits
    return (hits, *(comb(hits, k) * comb(misses, 6 - k) for k in (4, 5, 6)))


def main():
    rng = random.Random(20261220)
    pool = sorted(set(range(1, 61)).difference(DRAW))
    rows, results = [], []
    subsets = 0
    for n in range(6, 21):
        for h in range(7):
            ticket = rng.sample(DRAW, h) + rng.sample(pool, n - h)
            rng.shuffle(ticket)
            hist = Counter(len(set(sub).intersection(DRAW)) for sub in combinations(ticket, 6))
            subsets += sum(hist.values())
            counts = (h, hist[4], hist[5], hist[6])
            assert counts == expected(ticket, DRAW)
            rows.append(wire(ticket))
            results.append(" ".join(map(str, counts)))
    assert run(wire(DRAW[::-1]), rows) == results
    print(f"All {len(rows)} size/hit pairs agreed with {subsets} explicit subsets")
    invalid = ["", "123", "01 02 03 04 05 60", "01020304050x", "0102030405０６",
               wire(range(1, 6)), wire(range(1, 22)), "010203040500", "010203040561",
               "010203040501", "010203040599", "0102030405601", wire([1]*20)]
    assert run(wire(DRAW), invalid) == ["INVALID"] * len(invalid)
    for bad in invalid + [wire(range(1, 8))]:
        assert run(bad, rows[:1], 2) == []
    for _ in range(10):
        draw = rng.sample(range(1, 61), 6)
        tickets = [rng.sample(range(1, 61), rng.randint(6, 20)) for _ in range(1000)]
        actual = run(wire(draw), map(wire, tickets))
        assert actual == [" ".join(map(str, expected(t, draw))) for t in tickets]
    print("13 malformed tickets, 14 invalid draws and 10,000 seeded tickets passed")


if __name__ == "__main__":
    main()
