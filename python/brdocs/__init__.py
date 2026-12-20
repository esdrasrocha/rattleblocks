"""Batch adapter for brcheck. The native executable owns the checksum rules."""
import hashlib
import os
import subprocess
from collections.abc import Iterable
from itertools import islice
from pathlib import Path

__version__ = "0.4.0"
# Bump a policy only when accepted inputs or decisions change.
POLICY = {"cpf": "brdocs/cpf/v1", "cnpj": "brdocs/cnpj/v1"}
RELEASE_SHA256 = "d04a9d9ef5db64657ce617cce4b2264b2456d7212afda88cd09c4fd4fac491d8"


def _bundled():
    package = Path(__file__).resolve().parent
    path = package / "native/brcheck"
    if not path.is_file():
        # Support source checkouts independently of the working directory.
        root = package.parents[1]
        if package.parent.name == "python" and (root / "lab").is_file():
            return (root / "out/brcheck").resolve(strict=True)
        raise FileNotFoundError("Install the Linux wheel or specify binary= for a local build")
    if hashlib.sha256(path.read_bytes()).hexdigest() != RELEASE_SHA256:
        raise ValueError("Bundled brcheck does not match the pinned release")
    return path


def _check_kind(kind):
    if kind not in ("cpf", "cnpj"):
        raise ValueError("kind must be 'cpf' or 'cnpj'")


def _batch(binary, kind, rows):
    # Each non-null record must occupy exactly one line of the wire format.
    result = []
    positions = []
    data = bytearray()
    for i, value in enumerate(rows):
        if value is None:
            result.append(None)
            continue
        if not isinstance(value, str):
            raise TypeError("Expected str or None. Keep identifiers as strings.")
        result.append(False)
        if "\n" in value or "\r" in value:
            continue
        positions.append(i)
        data.extend(value.encode("utf-8"))
        data.append(10)
    if not positions:
        return result

    proc = subprocess.run([binary, kind], input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, timeout=60, check=True)
    labels = proc.stdout.split(b"\n")
    if labels.pop() != b"" or len(labels) != len(positions):
        raise RuntimeError("brcheck output lost record alignment")
    for i, label in zip(positions, labels):
        if label not in (b"VALID", b"INVALID"):
            raise RuntimeError("Unexpected brcheck response")
        result[i] = label == b"VALID"
    return result


def validate_many(kind: str, values: Iterable[str | None], *,
                  binary: str | os.PathLike | None = None,
                  batch_size: int = 10_000) -> list[bool | None]:
    """Return one decision per input. None stays missing. CR/LF records fail closed."""
    _check_kind(kind)
    if isinstance(values, (str, bytes)):
        raise TypeError("Pass an iterable of records, e.g. [one_id]")
    if type(batch_size) is not int or batch_size < 1:
        raise ValueError("batch_size must be a positive integer")
    path = _bundled() if binary is None else Path(binary).resolve(strict=True)
    it = iter(values)
    result = []
    while rows := list(islice(it, batch_size)):
        result.extend(_batch(path, kind, rows))
    return result
