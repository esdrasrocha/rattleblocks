"""Local, end-to-end CPython vs. Python calling the compiled Rattle CLI."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import random
import statistics
import string
from time import perf_counter_ns

from reference import WEIGHTS, python_check


def suffix(kind, base):
    """Generate test data using an independent right-to-left loop."""
    for _ in range(2):
        total = sum((ord(c) - 48) * (2 + (i % 8 if kind == "cnpj" else i))
                    for i, c in enumerate(reversed(base)))
        r = total % 11
        base += str(0 if r < 2 else 11 - r)
    return base


def samples(kind, size, seed):
    rng = random.Random(seed)
    rows, expected = [], []
    for i in range(size):
        alphabet = string.digits
        if kind == "cnpj" and (i // 4) % 2:
            alphabet += string.ascii_uppercase
        base = "".join(rng.choices(alphabet, k=9 if kind == "cpf" else 12))
        s = suffix(kind, base)
        if i % 2:
            s = s[:-1] + str((int(s[-1]) + 1) % 10)
        if i % 4 >= 2:
            if kind == "cpf":
                s = f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}"
            else:
                s = f"{s[:2]}.{s[2:5]}.{s[5:8]}/{s[8:12]}-{s[12:]}"
        rows.append(s.lower() if i % 16 >= 8 else s)
        expected.append(i % 2 == 0)
    return rows, expected


def measure(kind, size, args):
    from brdocs import validate_many
    rows, expected = samples(kind, size, args.seed)
    tasks = {
        "python": lambda: [python_check(kind, s) for s in rows],
        "rattle": lambda: validate_many(kind, rows, binary=args.binary, batch_size=args.batch),
    }
    times = {name: [] for name in tasks}
    for i in range(args.repeats + 1):
        for name in (list(tasks) if i % 2 == 0 else list(reversed(tasks))):
            start = perf_counter_ns()
            actual = tasks[name]()
            elapsed = perf_counter_ns() - start
            if actual != expected:
                raise AssertionError(f"{kind} {name} disagrees with the corpus")
            if i:
                times[name].append(elapsed)
    med = {key: statistics.median(ns) / 1e6 for key, ns in times.items()}
    return dict(kind=kind, rows=size, median_ms=med, python_over_rattle=med["python"] / med["rattle"],
                samples_ns=times)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--binary", type=Path, default=Path("python/brdocs/native/brcheck"))
    p.add_argument("--rows", type=int, default=100_000)
    p.add_argument("--batch", type=int, default=10_000)
    p.add_argument("--repeats", type=int, default=9)
    p.add_argument("--seed", type=int, default=20261220)
    args = p.parse_args()
    if min(args.rows, args.batch, args.repeats) < 1:
        p.error("rows, batch and repeats must be positive")
    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), platform.machine())
    print(json.dumps(dict(python=platform.python_version(), cpu=cpu, machine=platform.machine(),
                          sha256=sha256(args.binary.read_bytes()).hexdigest(),
                          batch=args.batch, seed=args.seed, repeats=args.repeats,
                          results=[measure(k, n, args) for n in [1, args.rows] for k in WEIGHTS]),
                     indent=2))


if __name__ == "__main__":
    main()
