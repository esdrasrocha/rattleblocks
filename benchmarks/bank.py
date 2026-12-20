"""Stream unique synthetic customer keys into Rattle. Verify every response in order."""
import hashlib
import json
from pathlib import Path
import platform
import subprocess as sp
import tempfile
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "out/brdata"
FOLDER = ROOT / "python/brdocs"


def measure(fixture, n):
    manifest = json.loads((FOLDER / "catalog.json").read_bytes())
    codes = (FOLDER / "municipalities.txt").read_bytes()
    if hashlib.sha256(codes).hexdigest() != manifest["rules"]["ibge"]["snapshot_sha256"]:
        raise ValueError("Unapproved lookup")
    start = perf_counter()
    with sp.Popen([PROGRAM, "bank_pf"], stdin=sp.PIPE, stdout=sp.PIPE) as scorer:
        scorer.stdin.write(codes.replace(b"\n", b"") + b"\n")
        scorer.stdin.flush()
        with sp.Popen([fixture, "check", str(n)], stdin=scorer.stdout) as check:
            scorer.stdout.close()
            try:
                sp.run([fixture, "generate", str(n)], stdout=scorer.stdin, check=True)
            finally:
                scorer.stdin.close()
            if scorer.wait() or check.wait():
                raise RuntimeError("Incomplete or incorrect stream")
    return dict(rows=n, seconds=perf_counter() - start, mismatches=0)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        fixture = Path(tmp) / "fixture"
        sp.run(["gcc", "-std=c17", "-O3", "-Wall", "-Wextra", "-Werror",
                ROOT / "benchmarks/bank_stream.c", "-o", fixture], check=True)
        measure(fixture, 10000)
        times = [measure(fixture, n) for n in (1_000_000, 10_000_000, 100_000_000)]
    cpu = next(x.split(":", 1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
               if x.startswith("model name"))
    print(json.dumps(dict(cpu=cpu, machine=platform.machine(), warmup=10000,
                          sha256=hashlib.sha256(PROGRAM.read_bytes()).hexdigest(),
                          results=times), indent=2))
