"""Batch adapter for brcheck. The native executable owns the checksum rules."""
import hashlib
import json
import os
import subprocess
from collections.abc import Iterable, Iterator
from itertools import islice
from functools import lru_cache
from pathlib import Path

__version__ = "0.8.0"
# Bump a policy only when accepted inputs or decisions change.
RELEASE_SHA256 = "d04a9d9ef5db64657ce617cce4b2264b2456d7212afda88cd09c4fd4fac491d8"


def catalog():
    """Return a fresh copy of this wheel's rule and build manifest."""
    return json.loads(Path(__file__).with_name("catalog.json").read_bytes())


RULES = catalog()["rules"]
POLICY = {key: item["policy"] for key, item in RULES.items() if item["python"] == "rattleblocks.validate_many"}


@lru_cache(maxsize=1)
def _snapshot():
    data = Path(__file__).with_name("municipalities.txt").read_bytes()
    if hashlib.sha256(data).hexdigest() != RULES["ibge"]["snapshot_sha256"]:
        raise ValueError("IBGE snapshot digest mismatch")
    return data.replace(b"\n", b"") + b"\n"


def _bundled(name="brcheck", digest=RELEASE_SHA256):
    package = Path(__file__).resolve().parent
    path = package / "native" / name
    if not path.is_file():
        # Support source checkouts independently of the working directory.
        root = package.parents[1]
        if package.parent.name == "python" and (root / "lab").is_file():
            return (root / "out" / name).resolve(strict=True)
        raise FileNotFoundError("Install the Linux wheel or specify binary= for a local build")
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Bundled {name} does not match the pinned release")
    return path


def _check_kind(kind):
    if kind not in POLICY:
        raise ValueError(f"Choose a validation rule from {sorted(POLICY)}")


def _batch(binary, kind, rows):
    # Each non-null record must occupy exactly one line of the wire format.
    result = []
    positions = []
    data = bytearray(_snapshot() if kind == "ibge" else b"")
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
        raise RuntimeError("Native output lost record alignment")
    for i, label in zip(positions, labels):
        if label not in (b"VALID", b"INVALID"):
            raise RuntimeError("Unexpected native response")
        result[i] = label == b"VALID"
    return result


def iter_validate(kind: str, values: Iterable[str | None], *,
                  binary: str | os.PathLike | None = None,
                  batch_size: int = 10_000) -> Iterator[bool | None]:
    """Yield decisions in order, retaining one batch at a time. Later batches can fail."""
    _check_kind(kind)
    if isinstance(values, (str, bytes)):
        raise TypeError("Pass an iterable of records, e.g. [one_id]")
    if type(batch_size) is not int or batch_size < 1:
        raise ValueError("batch_size must be a positive integer")
    rule = RULES[kind]
    path = _bundled(rule["executable"], rule["sha256"]) if binary is None else Path(binary).resolve(strict=True)
    it = iter(values)
    while rows := list(islice(it, batch_size)):
        yield from _batch(path, kind, rows)


def validate_many(kind: str, values: Iterable[str | None], *,
                  binary: str | os.PathLike | None = None,
                  batch_size: int = 10_000) -> list[bool | None]:
    """Return one decision per input. None stays missing. CR/LF records fail closed."""
    return list(iter_validate(kind, values, binary=binary, batch_size=batch_size))
