"""Exact allocation in integer minor units. No rates, fees or interest."""
from itertools import islice
from pathlib import Path
import subprocess
from typing import NamedTuple

from . import RULES, _bundled

RULE = RULES["allocation"]


class Plan(NamedTuple):
    base: int
    extra: int
    periods: int
    residual: int

    def amounts(self):
        """Give one extra minor unit to each of the first extra periods."""
        for i in range(self.periods):
            yield self.base + (i < self.extra)


def _run(path, lines):
    proc = subprocess.run([path], input=("\n".join(lines) + "\n").encode(), timeout=60,
                          capture_output=True, check=True)
    output = proc.stdout.split(b"\n")
    if output.pop() or len(output) != len(lines):
        raise RuntimeError("Lost allocation row alignment")
    for line, data in zip(lines, output):
        if data == b"INVALID":
            yield None
            continue
        parts = data.split()
        if len(parts) != 2 or not all(token.isdigit() for token in parts):
            raise RuntimeError("Bad allocation reply")
        q, r = map(int, parts)
        opening, residual, n = map(int, line.split("|"))
        if not (0 <= r < n and q * n + r + residual == opening):
            raise RuntimeError("Allocation invariant violated in transit")
        yield Plan(q, r, n, residual)


def _encode(row):
    if not isinstance(row, (list, tuple)) or len(row) != 3:
        return ""
    if any(type(v) is not int or not 0 <= v < 2**64 for v in row):
        return ""
    return "|".join(map(str, row))


def allocate_many(rows, *, batch_size=10000, binary=None):
    """Each row is (opening cents, residual cents, period count). Invalid rows give None."""
    if type(batch_size) is not int or batch_size < 1 or isinstance(rows, (str, bytes)):
        raise ValueError("Pass rows and a positive batch size")
    path = _bundled("brmoney", RULE["sha256"]) if binary is None else Path(binary).resolve(strict=True)
    it = iter(rows)
    result = []
    while batch := list(islice(it, batch_size)):
        result.extend(_run(path, [_encode(row) for row in batch]))
    return result
