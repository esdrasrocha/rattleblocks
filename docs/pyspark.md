# Versioned decisions in PySpark

[Quick start](../README.md#run-it-from-a-clone) · [Test report](release-review.md) · [All rules](catalog.md)

[Run the local example](../examples/reuse_pyspark.py) to validate CPF and CNPJ in an initial delivery and reuse CPF decisions in the next one. This experiment uses PySpark 4.0.1 and two temporary Parquet snapshots. The script removes the snapshots on exit.

| Event | Second delivery | CPF result | Action |
| --- | --- | --- | --- |
| 1 | Same input | Pass | Reuse |
| 2 | Same input | Fail | Reuse |
| 3 | Null replaced by a value | Pass | Evaluate |
| 4 | New event | Fail | Evaluate |

To compose these checks with a join and reconciliation, see the [PySpark delivery example](pipeline.md#pyspark).

## Environment

The wheel and native executables require Linux x86-64 with AVX2, Python 3.10+ and permission to run subprocesses. The driver checks the native digest and sends the executable to workers. Each worker verifies the bytes, writes a temporary executable and processes a batch. Keep execution controls in place. All integration tests here used local Spark.

## Interactive session

After [installing the optional dependencies](#reproduce-locally), start Python in the extracted directory. Use this session for the examples in the guides. Stop it with `spark.stop()` when finished.

```python
from pyspark.sql import SparkSession

spark = (SparkSession.builder.master("local[2]")
         .appName("rattleblocks-demo")
         .config("spark.sql.shuffle.partitions", "2")
         .getOrCreate())
```

## Three versions answer three different questions

| Question | Recorded field | Change it when |
| --- | --- | --- |
| Which business definition applied? | `cpf_policy` | The accepted alphabet, parsing or decision semantics change. |
| Which software produced the flag? | `cpf_rule` | The adapter version, document kind or native SHA-256 changes. |
| When did this record receive a new decision? | `decision_version` in the example | A new evaluation is stored for this key. The pipeline assigns it. |

The first two identifiers come from the [package](../python/brdocs). Rattle checks code against a specification at build time. A database row has no attached mathematical proof. The job owns provenance, storage and version assignment.

## Reuse a prior result

For an immutable, trusted snapshot, readers can filter on `cpf_valid` under the approved policy and build. To reconcile the next delivery, left join by a unique stable key against the latest decision for each key. Use STRING inputs, BOOLEAN flags and exact string metadata from the original write.

```python
from pyspark.sql import functions as F
from rattleblocks.spark import can_reuse

eligible = can_reuse("cpf", F.col("new_cpf"), F.col("cpf"),
                     F.col("cpf_valid"), F.col("cpf_rule"), F.col("cpf_policy"))
```

The returned Spark expression checks exact UTF-8 input equality, flag nullability, policy and build. An unchanged rejection is reusable. Two null inputs preserve an unknown decision when metadata matches. A mask change, a new software build or missing metadata forces a fresh decision. For a custom approved executable, pass the same pinned `sha256=` to both helpers. Bump policy IDs for changed semantics.

Filter misses **before** calling `add_validation`, then union fresh decisions with hits. The [example](../examples/reuse_pyspark.py) shows this split. A conditional expression around a Python UDF can still run that UDF on every row. A join can take longer than recomputation, so measure both paths on your data.

## Keep history across projects

In the example, delivery 1 contains three records. Delivery 2 has four. Two results carry forward. Record 3 changes from null to a passing CPF, and record 4 is new. Five history entries preserve the original result for record 3.

For production, choose a unique, increasing evaluation version per key and document kind. Record the source snapshot and evaluation timestamp separately. Pin a version for each batch, including a new version for policy migrations. On retries, insert only absent keys for that version and reject conflicts. Select the latest eligible row per key before joining, with explicit handling of deletions. Never use an untrusted flag or a digest alone as proof of data integrity. Restrict access to identifiers, respect retention limits and keep raw IDs out of logs.

## Reproduce locally

Use the v0.8.0 release, Python 3.12 and Java 21. The example runs on two local Spark threads. Start in the extracted project directory with [the v0.8.0 wheel installed](../README.md#start-from-a-zip) and the environment active. These optional packages require a separate download. Run the Spark tests and large benchmarks one at a time.

```bash
python -m pip install pyspark==4.0.1 pandas==2.2.3 pyarrow==18.1.0
python examples/reuse_pyspark.py
```

The final line should read `Reused 2 decisions, evaluated 2 inputs, kept 5 history entries.`

Run `python tools/reproduce.py --spark` for the full local suite, including this example. Tests cover two partitions, small Arrow batches, a Parquet round trip, incorrect digests, invalid column types, 16 reuse cases and a [join projection](join.md) with duplicates, nulls and an empty input. Check join cardinality before joining against decision history when the lookup should have at most one match per key.
