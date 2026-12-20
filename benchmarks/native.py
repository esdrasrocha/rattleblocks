"""Time the three standalone processes from launch to captured output."""
import argparse
from hashlib import sha256
import itertools
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
from time import perf_counter_ns

from compare import samples

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from check import cases

FLAGS = ["-std=c17", "-O3", "-Wall", "-Wextra", "-Werror"]


def corpus(pairs):
    data = bytearray()
    labels = bytearray()
    for s, ok in pairs:
        data.extend(s.encode("utf-8") + b"\n")
        labels.extend(b"VALID\n" if ok else b"INVALID\n")
    return bytes(data), bytes(labels)


def timed(cmd, kind, data, expected):
    start = perf_counter_ns()
    response = subprocess.run([*cmd, kind], input=data, stdout=subprocess.PIPE,
                              check=True, timeout=120)
    ns = perf_counter_ns() - start
    if response.stdout != expected:
        raise AssertionError(f"{cmd[0]} produced different decisions for {kind}")
    return ns


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=20261220)
    parser.add_argument("--repeats", type=int, default=9)
    args = parser.parse_args()
    if min(args.rows, args.repeats) < 1:
        parser.error("rows and repeats must be positive")
    binary = ROOT / "python/brdocs/native/brcheck"
    c_binary = ROOT / "out/brcheck-c"
    c_binary.parent.mkdir(exist_ok=True)
    subprocess.run(["gcc", *FLAGS, ROOT / "benchmarks/reference.c", "-o", c_binary], check=True)
    commands = {"rattle": [binary], "c": [c_binary],
                "python": [sys.executable, ROOT / "benchmarks/reference.py"]}
    results = []
    for kind in ["cpf", "cnpj"]:
        fixtures = corpus(cases(kind))
        for cmd in commands.values():
            timed(cmd, kind, *fixtures)
        data, expected = corpus(zip(*samples(kind, args.rows, args.seed)))
        times = {name: [] for name in commands}
        for cmd in commands.values():
            timed(cmd, kind, data, expected)
        for order in itertools.islice(itertools.cycle(itertools.permutations(commands)), args.repeats):
            for name in order:
                times[name].append(timed(commands[name], kind, data, expected))
        results.append(dict(kind=kind, rows=args.rows, input_sha256=sha256(data).hexdigest(),
                            output_sha256=sha256(expected).hexdigest(),
                            median_ms={k: statistics.median(v) / 1e6 for k, v in times.items()},
                            samples_ns=times))
    cpu = next((s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                if s.startswith("model name")), platform.machine())
    print(json.dumps(dict(python=platform.python_version(), cpu=cpu, machine=platform.machine(),
                          gcc=subprocess.check_output(["gcc", "-dumpfullversion"], text=True).strip(),
                          flags=FLAGS, seed=args.seed, repeats=args.repeats,
                          binary_sha256=sha256(binary.read_bytes()).hexdigest(), results=results),
                     indent=2))


if __name__ == "__main__":
    main()
