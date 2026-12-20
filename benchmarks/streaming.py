"""Measure peak RSS of the Python consumer on Linux, with one process per sample."""
import argparse
from itertools import cycle, islice
import json
import platform
from pathlib import Path
from statistics import median
import subprocess
import sys

from rattleblocks import __version__, iter_validate, validate_many


def sample(mode, rows, batch):
    data = islice(cycle(("10000098744", "10000098745", None)), rows)
    run = iter_validate if mode == "stream" else validate_many
    results = run("cpf", data, batch_size=batch)
    expected = islice(cycle((True, False, None)), rows)
    for actual, wanted in zip(results, expected, strict=True):
        if actual is not wanted:
            raise RuntimeError("Different decision")
    status = Path("/proc/self/status").read_text().splitlines()
    return int(next(s for s in status if s.startswith("VmHWM:")).split()[1])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", type=int, default=2_000_000)
    p.add_argument("--batch", type=int, default=10_000)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--worker", choices=["stream", "list"], help=argparse.SUPPRESS)
    a = p.parse_args()
    if min(a.rows, a.batch, a.repeats) <= 0:
        p.error("All counts must be positive")
    if a.worker:
        print(sample(a.worker, a.rows, a.batch))
        sys.exit()
    runs = {"list": [], "stream": []}
    for rep in range(a.repeats):
        for mode in (list(runs) if rep % 2 == 0 else list(reversed(runs))):
            command = [sys.executable, __file__, "--worker", mode, "--rows", str(a.rows),
                       "--batch", str(a.batch)]
            runs[mode].append(int(subprocess.check_output(command)))
    print(json.dumps(dict(version=__version__, python=platform.python_version(),
                          platform=platform.system(), arch=platform.machine(), rows=a.rows,
                          batch=a.batch, peak_python_rss_kib=runs,
                          median_kib={k: median(v) for k,v in runs.items()}), indent=2))
