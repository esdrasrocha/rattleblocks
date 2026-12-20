# Versioned decisions in PySpark and Databricks

[Import the source notebook](../examples/databricks.py) for a small two-delivery example. The transformations ran on local PySpark 4.0.1. The Databricks installation, permissions and Delta writes still need a cluster test.

## Install once per environment

1. Download the [v0.5.0 wheel](https://github.com/esdrasrocha/rattle-br-docs/releases/tag/v0.5.0), verify the digest against the [pinned install command](../README.md#try-it-in-python) and place it in an approved read-only volume. The same file works in multiple projects.
2. Use dedicated Linux x86-64 compute with AVX2, Python 3.10+, pandas and PyArrow on driver and workers. Install the wheel as a cluster library or edit the notebook's `%pip` path. Restart Python after notebook installation.
3. Run the synthetic smoke test first. The driver verifies the binary digest and sends the bytes to workers. Workers verify it, write a temporary executable and call it in batches. A runtime that blocks subprocesses or execution in temporary directories cannot use this adapter. Keep those controls in place.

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
from brdocs.spark import can_reuse

eligible = can_reuse("cpf", F.col("new_cpf"), F.col("cpf"),
                     F.col("cpf_valid"), F.col("cpf_rule"), F.col("cpf_policy"))
```

The returned Spark expression checks exact UTF-8 input equality, flag nullability, policy and build. An unchanged rejection is reusable. Two null inputs preserve an unknown decision when metadata matches. A mask change, a new software build or missing metadata forces a fresh decision. For a custom approved executable, pass the same pinned `sha256=` to both helpers. Bump policy IDs for changed semantics.

Filter misses **before** calling `add_validation`, then union fresh decisions with hits. The [notebook](../examples/databricks.py) shows this split. A conditional expression around a Python UDF can still run that UDF on every row. A join can take longer than recomputation, so measure both paths on your data.

## Keep history across projects

In the example, delivery 1 contains three records. Delivery 2 has four. Two results carry forward. Record 3 changes from null to a passing CPF, and record 4 is new. Five history entries preserve the original result for record 3.

For production, choose a unique, increasing evaluation version per key and document kind. Record the source snapshot and evaluation timestamp separately. Pin a version for each batch, including a new version for policy migrations. On retries, insert only absent keys for that version and reject conflicts. Select the latest eligible row per key before joining, with explicit handling of deletions. Never use an untrusted flag or a digest alone as proof of data integrity. Restrict access to identifiers, respect retention limits and keep raw IDs out of logs.

## Reproduce locally

Use a Linux environment with Java 21 and the [release wheel](../README.md#try-it-in-python). From a checkout of this release, run the following commands to use the packaged executable as the test fixture. If you already built the project, keep your local executable.

```bash
python -m pip install pyspark==4.0.1 pandas==2.2.3 pyarrow==18.1.0
mkdir -p out
test -e out/brcheck || cp "$(python -c 'from brdocs import _bundled; print(_bundled())')" out/brcheck
python tests/python_adapter.py
python tests/spark_local.py
```

Tests include two partitions, small Arrow batches, a Parquet round trip, incorrect digests, invalid column types and 16 reuse cases.
