"""Offline findings on a Brazilian domestic natural-person sample. No customer approvals."""
from enum import IntFlag
from itertools import islice
from pathlib import Path
import subprocess

from . import RULES, _bundled, _snapshot

RULE = RULES["bank_pf"]


class Finding(IntFlag):
    CLEAR = 0
    CPF_INVALID_OR_MISSING = 1
    NAME_MISSING = 2
    REFERENCE_MISSING = 4
    NAME_DIFFERS = 8
    LOCATION_UNCONFIRMED = 16
    INCOME_EVIDENCE_MISSING = 32
    MALFORMED = 64


def _line(row):
    if not isinstance(row, (tuple, list)) or len(row) != 5:
        return ""
    values = ["" if field is None else field for field in row[:4]]
    if any(not isinstance(x, str) or any(c in x for c in "|\r\n") for x in values):
        return ""
    if row[4] is not None and type(row[4]) is not bool:
        return ""
    return "|".join([*values, "1" if row[4] else "0"])


def _run(path, lines):
    data = _snapshot() + ("\n".join(lines) + "\n").encode()
    out = subprocess.run([path, "bank_pf"], input=data, capture_output=True, timeout=60, check=True)
    codes = out.stdout.split(b"\n")
    if codes.pop() or len(codes) != len(lines) or any(
        not code.isdigit() or int(code) > 64 for code in codes
    ):
        raise RuntimeError("Malformed bank response")
    return [Finding(int(code)) for code in codes]


def assess_many(rows, *, batch_size=10_000, binary=None):
    """Rows contain CPF, reported name, reference name, UF:IBGE and income evidence (bool)."""
    if type(batch_size) is not int or batch_size < 1 or isinstance(rows, (str, bytes)):
        raise ValueError("Pass rows and a positive batch size")
    path = _bundled("brdata", RULE["sha256"]) if binary is None else Path(binary).resolve(strict=True)
    rows = iter(rows)
    results = []
    while batch := list(islice(rows, batch_size)):
        results.extend(_run(path, [_line(r) for r in batch]))
    return results
