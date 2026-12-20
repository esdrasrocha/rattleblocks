"""Counts and policy metadata only. No raw keys or passwords in the native protocol."""
from enum import Enum
from itertools import islice
from pathlib import Path
import subprocess

from . import RULES, _bundled

RULE = RULES["left_join"]


class Blocklist(Enum):
    UNAVAILABLE = 0
    CLEAR = 1
    BLOCKED = 2


def _encode(row, mode):
    if not isinstance(row, (tuple, list)) or len(row) != (2 if mode == "join" else 3):
        raise TypeError("Expected a row of two counts or three policy facts")
    for count in row[:2 if mode == "join" else 1]:
        if type(count) is not int or not 0 <= count <= 4294967295:
            raise ValueError("Counts must be unsigned 32-bit integers")
    if mode == "join":
        return f"{row[0]}|{row[1]}\n"
    size, mfa_only, status = row
    if type(mfa_only) is not bool or not isinstance(status, Blocklist):
        raise TypeError("Use a boolean and a Blocklist status")
    return f"{size}|{int(mfa_only)}|{status.value}\n"


def _compute(rows, mode, batch_size, executable=None):
    if type(batch_size) is not int or batch_size < 1 or isinstance(rows, (str, bytes)):
        raise ValueError("Pass a collection of rows and a positive batch size")
    rule = RULE if mode == "join" else RULES["password_policy"]
    path = _bundled("brguard", rule["sha256"]) if executable is None else Path(executable).resolve(strict=True)
    source = iter(rows)
    while batch := list(islice(source, batch_size)):
        data = "".join(_encode(row, mode) for row in batch).encode("ascii")
        reply = subprocess.run([path, mode], input=data, capture_output=True, check=True, timeout=60)
        lines = reply.stdout.split(b"\n")
        if lines.pop() or len(lines) != len(batch):
            raise RuntimeError("Lost guard row alignment")
        for line in lines:
            if not line.isdigit() or int(line) >= 2**64 or (mode == "policy" and line not in (b"0", b"1")):
                raise RuntimeError("Unexpected guard response")
            yield int(line)


def left_join_rows(counts, *, batch_size=10_000):
    """Project counts per key from (left rows, matching right rows). SQL NULL keys have zero matches."""
    return list(_compute(counts, "join", batch_size))


def password_policy(facts, *, batch_size=10_000):
    """Evaluate (code point count, MFA-only flag, Blocklist status). Synthetic metadata only."""
    return [bool(value) for value in _compute(facts, "policy", batch_size)]
