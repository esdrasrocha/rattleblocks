# Validate once at ingestion and reuse a Delta snapshot

[Import the example notebook](../examples/databricks.py) as Databricks source. It uses synthetic data and performs no table writes by default. The Python package contains an adapter. The native Rattle executable performs the document checks.

**Test status.** Tested locally with Linux x86-64, Java 21, Python 3.12.16, PySpark 4.0.1, pandas 2.2.3 and PyArrow 18.1.0. The [integration test](../tests/spark_local.py) used two partitions and Arrow batches of two rows. It wrote and read a local Parquet snapshot. A managed Databricks cluster, Unity Catalog permissions and Delta writes still need a workspace smoke test.

## Prepare the cluster

1. Use classic dedicated compute on Linux x86-64 with AVX2, Python 3.10+ and compatible pandas/PyArrow packages. Workers must allow native subprocesses and execution from private temporary directories. Check this with the cluster owner. Standard and serverless compute are outside the tested scope. Where native execution is blocked, keep the validator in an approved upstream job and load its results into Delta.
2. Download and verify the [v0.3.0 release](https://github.com/esdrasrocha/rattle-br-docs/releases/tag/v0.3.0) or [build from source](../README.md#rebuild-and-check-the-proofs). Extract `out/brcheck` and `dist/rattle_br_docs-0.3.0-py3-none-any.whl`. Upload both to a versioned [Unity Catalog volume](https://docs.databricks.com/aws/en/volumes). Restrict write access to the deployment process.
3. Set the two paths in the notebook. [Install the wheel](https://docs.databricks.com/aws/en/libraries/volume-libraries) with `%pip` and restart Python in a separate cell. Pin the approved binary digest in job configuration. A digest computed from the same mutable path at runtime cannot establish trust.
4. Run the three-row assertion before using a real table. A failure to execute, a digest mismatch or a broken response aborts the task. An infrastructure failure must never be stored as an invalid document.

## A minimal job

```python
from brdocs.spark import add_validation

checked = add_validation(
    bronze, "tax_id", "cnpj",
    binary="/Volumes/main/default/brdocs/v0_3_0/brcheck",
    sha256="d04a9d9ef5db64657ce617cce4b2264b2456d7212afda88cd09c4fd4fac491d8",
)
# Pick a new, restricted destination for this first write.
checked.write.format("delta").mode("errorifexists").saveAsTable("main.default.checked_companies")
```

The driver reads the binary once when building the transformation. Its bytes travel with a [scalar iterator Pandas UDF](https://spark.apache.org/docs/latest/api/python/tutorial/sql/arrow_pandas.html). Each worker iterator checks the digest and stages a private copy. Each Arrow batch is split into groups of up to 10,000 records per process. The wrapper sends text over stdin and receives ordered decisions. It never collects the whole dataset on the driver.

| Input or output | Meaning |
| --- | --- |
| `tax_id` | Original STRING, including leading zeros. The adapter rejects numeric columns. |
| `tax_id_valid` | Nullable BOOLEAN. True for a match, false for a rejected value, null for a missing input. |
| `tax_id_rule` | Adapter version, document kind and native binary SHA-256, such as `brdocs/0.3.0/cnpj/<digest>`. |

A later job can read the persisted result without installing Rattle or the wheel.

```python
from pyspark.sql import functions as F

approved = "brdocs/0.3.0/cnpj/d04a9d9ef5db64657ce617cce4b2264b2456d7212afda88cd09c4fd4fac491d8"
gold = (spark.table("main.default.checked_companies")
        .filter((F.col("tax_id_rule") == approved) & F.col("tax_id_valid"))
        .select("company_id"))
```

## Keep the result trustworthy

- Read a controlled snapshot. Keep the original identifier and its verdict together. The rule ID identifies the validator and cannot detect an edited identifier or a forged flag.
- On updates, check new or changed strings and rows with an old or missing rule ID. When merging, use a stable row key and null-safe equality for the exact input string. A record key by itself is insufficient. Recompute if trust in the source or adapter is lost.
- DataFrames are lazy. Two actions on the original plan can run the validator twice. Spark retries can also repeat work. A committed table is the reuse boundary. This design makes no exactly-once execution promise.
- Treat missing values separately. Reject embedded CR or LF to preserve line framing. Keep raw identifiers in restricted storage and publish only the columns downstream consumers need.
- Use representative data to measure end-to-end time and compute cost. The local benchmark omits Spark scheduling, Arrow transfer, storage and cluster startup. No AI service or proof checker runs on each worker.

## Reproduce locally

After obtaining the native executable in `out/brcheck`, run these commands from the project root in a virtual environment with Java 21. Use the installed Spark libraries on Databricks.

```bash
python -m pip install . pyspark==4.0.1 pandas==2.2.3 pyarrow==18.1.0
python tests/spark_local.py
```
