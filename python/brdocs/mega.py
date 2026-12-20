"""Batch bridge to the verified Mega-Sena library. Never queries a live draw."""
from itertools import islice
from numbers import Integral
from pathlib import Path
import subprocess
from typing import NamedTuple

from . import _bundled, catalog

RULE = catalog()["rules"]["mega_sena"]


class Score(NamedTuple):
    valid: bool
    hits: int | None
    quadra: int | None
    quina: int | None
    sena: int | None


INVALID = Score(False, None, None, None, None)


def _wire(values):
    if not isinstance(values, (tuple, list)) or len(values) > 20:
        return ""
    if any(isinstance(x, bool) or not isinstance(x, Integral) or not 1 <= x <= 99
           for x in values):
        return ""
    return "".join(f"{int(x):02d}" for x in values)


def _batch(path, draw, tickets):
    wire = "".join(_wire(row) + "\n" for row in tickets)
    proc = subprocess.run([path, draw], input=wire.encode("ascii"), capture_output=True,
                          timeout=60)
    if proc.returncode == 2 and proc.stderr.strip() == b"Invalid draw":
        raise ValueError("Draw must contain six distinct integers from 1 through 60")
    proc.check_returncode()
    lines = proc.stdout.split(b"\n")
    if lines.pop() or len(lines) != len(tickets):
        raise RuntimeError("brmega response lost alignment")
    for row, line in zip(tickets, lines):
        if line == b"INVALID":
            yield None if row is None else INVALID
            continue
        parts = line.split(b" ")
        if (row is None or len(parts) != 4 or not all(x.isdigit() for x in parts)
                or int(parts[0]) > 6):
            raise RuntimeError("Invalid brmega response")
        yield Score(True, *map(int, parts))


def score_many(draw, tickets, *, batch_size=10_000, binary=None):
    """One list/tuple of integers per ticket. None is missing. Invalid draws fail the batch."""
    if type(batch_size) is not int or batch_size < 1 or isinstance(tickets, (str, bytes)):
        raise ValueError("Pass ticket rows and a positive integer batch size")
    path = _bundled("brmega", RULE["sha256"]) if binary is None else Path(binary).resolve(strict=True)
    encoded = _wire(draw)
    if len(encoded) != 12:
        raise ValueError("Draw must contain six integers from 1 through 60")
    it = iter(tickets)
    result = []
    while batch := list(islice(it, batch_size)):
        result.extend(_batch(path, encoded, batch))
    if not result:
        list(_batch(path, encoded, []))  # An empty delivery must still reject a bad draw.
    return result
