# Performance experiments

The tables below preserve earlier measurements. For the fresh v0.8.0 ZIP run, see the [audit](../docs/release-review.md), [native samples](v0.8.0/native.json) and [adapter samples](v0.8.0/compare.json). [Prepare the executables](../docs/reproduce.md#4-scale-up-deliberately) before running the commands. Single-record latency and batch throughput answer different questions.

See [Spark, Python packages, PostgreSQL and HTTP](pipeline.md) for end-to-end pipeline measurements.

## Standalone programs

```bash
python3 benchmarks/native.py --rows 100000 --repeats 9 --seed 20261220
```

Run from the project root with `out/brcheck`, Python 3.10+ and GCC available. The [runner](native.py) compiles [C](reference.c) with GCC 14.2.0 on the recorded host using `-std=c17 -O3 -Wall -Wextra -Werror`. It launches the [Rattle CLI](../rattle/cli/src/main.rt), C executable and [CPython script](reference.py) as separate processes. Each reads the same byte stream and must produce byte-for-byte identical output. The Rattle process runs directly, without the Python adapter. Python orchestrates timing for all three.

| Program | 100,000 CPFs | 100,000 CNPJs |
| --- | ---: | ---: |
| C | 12.66 ms | 23.22 ms |
| Rattle | 37.50 ms | 60.26 ms |
| CPython | 310.33 ms | 426.38 ms |

Recorded medians from [the nine individual samples](native-local.json). The runner checks every fixture in [tests/check.py](../tests/check.py), 9,027 when these medians were recorded, warms up once per mode and rotates through permutations of execution order. Each timed sample includes process startup, reading stdin, validation, normal output buffering, writing stdout and collecting the response. Corpus generation, compilation and equality checks are outside the timer. The host was shared and timing varied across runs. This measures complete programs, including their I/O choices. It cannot isolate pure arithmetic speed.

## Calling from a Python application

Both paths take the same in-memory list of strings and return a list of decisions. The Python reference uses precompiled mask patterns and weighted sums in CPython. The other path includes Python encoding, subprocess startup, pipes, the native Rattle CLI and result decoding. The timer excludes generating the corpus, compilation and checking the outputs.

| Workload | Pure Python | Python calling Rattle | Faster in this run |
| --- | ---: | ---: | --- |
| 1 CPF | 0.008 ms | 0.518 ms | Python |
| 1 CNPJ | 0.008 ms | 0.545 ms | Python |
| 100,000 CPFs | 233.51 ms | 94.43 ms | Rattle path, 2.47× |
| 100,000 CNPJs | 268.53 ms | 81.73 ms | Rattle path, 3.29× |

The [raw timings](local.json) record nine measured rounds, one warm-up per workload, alternating execution order and the median wall time. The host reported an AMD EPYC 9V74, Linux x86-64 and CPython 3.12.16. Single-record measurements are especially sensitive to noise and process startup.

For each 100,000-row dataset, 50% of rows have the final check digit changed and 50% use masks. The CNPJ generator alternates digit-only and alphanumeric alphabets in groups of four. The generator works from right to left, independently of the Python baseline's explicit weight rows. Every timed run must return the expected decision for every record. Both paths also run against the project's fixtures in [the adapter tests](../tests/python_adapter.py).

### Reproduce the adapter comparison

Run from the repository root with the Python adapter installed and `out/brcheck` available.

```bash
python tests/python_adapter.py
python benchmarks/compare.py --rows 100000 --batch 10000 --repeats 9 --seed 20261220
```

Change the batch size and repeat on your own hardware. The numbers describe these two Python application paths in this local environment. They say nothing about Spark SQL, vectorized Python, Rust or other CPUs. The proof establishes conformance to the written specification. It does not predict throughput.
