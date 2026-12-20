# Stream validation results from Python

[Quick start](../README.md#run-it-from-a-clone) · [Test report](release-review.md) · [All rules](catalog.md)

Use `iter_validate` for CPF, CNPJ, NF-e, IBGE, CNAB 240, GTIN and ISBN-13 when you can process results in order. The original `validate_many` returns a list. Both use the same native rules and preserve nulls and input order.

```python
from rattleblocks import iter_validate

def synthetic_rows():
    for _ in range(10_000):
        yield "10000098744"
        yield "10000098745"
        yield None

passed = rejected = missing = 0
for verdict in iter_validate("cpf", synthetic_rows(), batch_size=1_000):
    if verdict is None:
        missing += 1
    elif verdict:
        passed += 1
    else:
        rejected += 1

assert (passed, rejected, missing) == (10_000, 10_000, 10_000)
```

The iterator consumes a batch before its first yield. Memory depends on batch size, record width and what the caller retains. Calling `list` on the iterator retains all decisions. A malformed value or failed process in a later batch can raise after earlier results have been consumed. Stage output until completion if a downstream write must be atomic.

## Local memory experiment

```bash
python benchmarks/streaming.py --rows 2000000 --batch 10000 --repeats 3
```

| Consumer | Peak RSS per run in KiB | Median in MiB |
| --- | --- | ---: |
| `validate_many` | 31,256 · 32,288 · 32,168 | 31.4 |
| `iter_validate` | 16,164 · 16,424 · 16,536 | 16.0 |

Each run uses a new Python 3.12.16 process on x86-64 Linux, alternates method order and checks every result. The input generator cycles through one accepted synthetic CPF, one rejected value and one null. The two million rows represent three repeated cases. The median peak fell by 48.9% in this setup.

The [script](../benchmarks/streaming.py) reads `VmHWM` from `/proc/self/status`. The measurement includes the Python interpreter and excludes native child processes, Spark workers and external storage. It measures memory only. Hardware, allocator and batch sizes can change the result. [Earlier observations](../benchmarks/streaming-local.json).

During the [v0.8.0 ZIP replay](../benchmarks/v0.8.0/streaming.json), median peak Python RSS was 31.8 MiB for the list and 16.9 MiB for the iterator with the same row and batch counts. Discarding each result after use saved about 47% in that run.
