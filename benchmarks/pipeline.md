# How much time does validation take in a pipeline?

The tables on this page preserve earlier experiments. The [v0.8.0 replay](../docs/release-review.md#local-spark-replay) includes a failed first attempt and the completed run. [Spark observations](v0.8.0/pipeline.json) · [Python libraries](v0.8.0/libraries.json) · [SQL and HTTP](v0.8.0/boundaries.json).

These measurements use generated inputs and local services. No production data, registry checks, external API or remote cluster participated. Compare paths within each experiment. The host was shared, and timings depend on CPU scheduling, serialization, data shape, runtime and batch size. Formal verification supplies a correctness argument against a specification. It cannot predict execution time.

## 1. Spark SQL or a UDF?

Elapsed seconds per action, including joining the input and aggregating the decisions. Each row is one document. Half are CPF and half CNPJ. Every method produced zero mismatches on every measured size.

| Rows | Spark SQL expressions | Scalar Python UDF | pandas UDF | Rattle via pandas UDF |
| ---: | ---: | ---: | ---: | ---: |
| 1,000,000 | 2.303 | 1.365 | 1.301 | 0.970 |
| 10,000,000 | 8.228 | 8.090 | 6.427 | 4.243 |
| 100,000,000 | 64.887 | 80.686 | 55.753 | 31.251 |

[Runner](pipeline.py) · [Raw observations](pipeline-local.json)

- **Host.** Linux x86-64, AMD EPYC 9V74, affinity of 9 logical CPUs, Spark 4.0.1 `local[6]`, Java 21, CPython 3.12.16, pandas 2.2.3, PyArrow 18.1.0. Twelve partitions per document kind, 10,000 records per Arrow batch, adaptive execution disabled.
- **Input.** A range joins a broadcast pool of 5,000 rows per kind. Those 10,000 positions repeat throughout each run. They include masked, compact, numeric, alphanumeric, broken and missing inputs (10% null). The pool measures throughput with repetition. It does not represent 100 million distinct identifiers.
- **Protocol.** Each path first checked 9,027 fixtures and six extra missing or malformed records, then warmed up on 100,000 rows. One measured action per method and size, in seeded shuffled order. A null-safe comparison against the expected flag forces evaluation. A plain `count()` could skip the validator. Startup, compilation, disk reads and storage writes are outside the timer.
- **Implementations.** SQL uses native Spark expressions. Both Python variants use the same function, with a Python loop inside the pandas UDF. Rattle processes Arrow batches through the native CLI. This run used the earlier adapter and the same native SHA-256 shipped in v0.4.0. The action consumed only the verdict. It did not time storing metadata or joining prior decisions.

Treat small differences as exploratory. Repeat on your cluster with representative cardinality, skew and real I/O before choosing a path.

## 2. How do existing Python packages compare?

100,000 seeded rows, half per kind. Half use masks and half have an altered final digit. The pandas timer covers results for two in-memory Series. The Spark timer covers a warmed aggregation on cached inputs in `local[4]`. One timed sample per cell.

| Package | pandas (s) | PySpark (s) | Disagreements |
| --- | ---: | ---: | ---: |
| validate-docbr 2.0.1 | 0.719 | 0.890 | 0 |
| pycpfcnpj 1.9 | 0.718 | 0.803 | 0 |
| python-stdnum 2.2 | 0.745 | 0.776 | 0 |
| brdocs 0.4.0 | 0.078 | 0.478 | 0 |

[Runner](libraries.py) · [Raw observations](libraries-local.json)

The first three paths use `Series.map` or scalar Python UDFs. The project uses `validate_many` or a batched pandas UDF. Batching and integration overhead contribute to the gap. The corpus cannot establish that the libraries agree on every malformed input.

## 3. What happens when a job makes one call per ID?

Median milliseconds for 2,000 compact uppercase documents, 1,000 per kind, across three rounds. Every response was checked in order. Compare the two columns within a row to isolate the effect of fewer calls.

| Local path | 2,000 individual calls | Two batches of 1,000 |
| --- | ---: | ---: |
| PostgreSQL 16.2 stored procedure | 184.00 | 14.86 |
| HTTP/1.1 JSON API | 472.79 | 4.31 |
| Python adapter calling Rattle | 1,537.14 | 5.47 |

[Runner](boundaries.py) · [Stored procedure](procedure.sql) · [All samples](boundaries-local.json)

PostgreSQL executes a PL/pgSQL function through a temporary procedure on a persistent connection in one transaction. The synthetic, loopback HTTP endpoint calls the Python reference over a persistent serial connection. The Rattle adapter checks the packaged executable and launches a process per call. API and database setup are excluded. There is no internet latency or remote authentication per request. The procedure accepts a narrower input format. This is a simulation of repeated calls, with no claim about production systems in Brazil.

**Practical takeaway.** Group inputs before crossing a process, HTTP or database boundary. Even the fastest bulk path can be slow if each identifier starts a process. For single-value latency, see the [standalone comparison](README.md).

## Reproduce

Start with the [release wheel](../docs/reproduce.md#from-a-zip), a checkout of this release, Python 3.12 and Java 21 on compatible Linux. Run as a regular user. The boundary test starts disposable services on loopback only. The Spark runner accepts a local executable so contributors can test other builds. Check its digest in the results. [Prepare the executables](../docs/reproduce.md#4-scale-up-deliberately) first. Allow each job to finish before starting the next.

```bash
python -m pip install -r benchmarks/requirements.txt
python benchmarks/pipeline.py --sizes 1000000 --output out/small.json
python benchmarks/pipeline.py --sizes 1000000 10000000 100000000 --repeats 1
python benchmarks/libraries.py > out/libraries.json
python benchmarks/boundaries.py > out/boundaries.json
```

Increase `--repeats` for more samples. Use a fresh output filename when keeping previous runs.
