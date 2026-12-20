# Compose a delivery check

[CPF and CNPJ](../../README.md) · [Guides](../README.md) · [Catalog](../catalog.md)

[Build a plan in the browser](https://esdrasrocha.github.io/rattleblocks/#builder) · [Run the example](../../examples/pipeline.py) · [Rattle functions](../../rattle/extra/guard/src/lib.rt) · [Proofs](../../rattle/extra/guard/proofs/Lib.antt)

Python composes the plan. The Rattle contract covers the comparison of each partition and the final decision over five supplied counts, not how Python or Spark compute them. See [what the proofs cover](#what-the-proofs-cover).

A delivery can preserve both the row count and the total while moving money between days. This synthetic example moves a cent from Monday to Tuesday.

| Day | Source | Target | Difference |
| --- | ---: | ---: | ---: |
| Mon | R$150.00 | R$149.99 | −1 cent |
| Tue | R$80.00 | R$80.01 | +1 cent |
| **Total** | **R$230.00** | **R$230.00** | **0 cents** |

A whole-batch comparison passes. Comparing each day catches both differences. Choose a partition key that reflects the business invariant.

## Python

Start in the [extracted demo with the wheel installed](../reproduce.md#from-a-zip). Run `python examples/pipeline.py` or paste the following into Python from that checkout. The browser builds the same example with optional checks. It uses only synthetic data and generates code locally. The first result should be `False`. The example below then repairs both differences. Other projects can supply their own input rows in place of the import from `examples.pipeline`.

```python
from examples.pipeline import source, target, reference
from rattleblocks import Pipeline

plan = Pipeline(
    documents={"person": "cpf", "firm": "cnpj"},
    join_key="customer",
    partition="day",
    cents="cents",
)
report = plan.run(source, target, reference)
assert not report.passed
assert [item.partition for item in report.mismatches] == ["Mon", "Tue"]

fixed = [{"day": row["day"], "cents": row["cents"]} for row in source]
assert plan.run(source, fixed, reference).passed
```

| Selected component | What the plan checks |
| --- | --- |
| `documents` | Map source fields to any of the [seven string rules](../catalog.md). Each null or failing value counts as one invalid field. Omit the mapping to skip this step. |
| `join_key` | Require exactly one match for each source row. Null keys have zero matches. Extra rows and missing matches are counted separately. Omit the key and the reference argument together to skip the lookup. |
| `partition` and `cents` | Compare counts and signed integer cents for the union of source and target partition labels. A missing side has zero rows and zero cents. |
| Final decision | Require at least one source row, zero invalid fields, zero unmatched rows, zero extra rows and zero mismatched partitions. |

The plan reads the datasets without applying a join or rewriting the target. It checks the documents on the source only. Invalid schema, overflow and execution failures raise errors. A failed check returns a report. Inspect `report.plan_id` and `report.build` alongside the report and your immutable snapshot IDs. The plan ID covers column choices and business policy IDs. It does not authenticate a stored decision.

## PySpark

With a [local Spark session](../pyspark.md#interactive-session), reuse the same plan and synthetic Python inputs.

```python
from rattleblocks.spark import run_pipeline, reconcile_frames

src = spark.createDataFrame(source)
dst = spark.createDataFrame(target)
ref = spark.createDataFrame(reference)
assert run_pipeline(plan, src, dst, ref) == report
assert reconcile_frames(src, dst, partition="day", cents="cents") == report.mismatches
```

Spark aggregates before sending partition summaries to the driver. The plan triggers multiple actions. Use immutable snapshots and account for shuffle costs. The local Python path keeps per-key counts in memory for the optional lookup. Raw source rows stay out of the report, but the report includes partition labels. Use non-sensitive labels such as a day or a region.

## Reconcile existing summaries

```python
from rattleblocks import Difference, reconcile_many

# Each tuple contains source count, source cents, target count, target cents.
assert reconcile_many([(1, -100, 1, -100), (2, 0, 1, 0), (1, 0, 1, 1), (1, 1, 2, 2)]) == [
    Difference.MATCH, Difference.ROWS, Difference.CENTS, Difference.ROWS | Difference.CENTS
]
```

**Limits.** Use nonempty string partition labels, simple column names and string lookup keys. Keep at most 10,000 distinct partition labels across both sides. This limit applies to summaries, not transaction rows. Use integer cents, including refunds, in one currency per partition. Individual amounts and final partition totals must fit signed 64 bits. Counts must fit unsigned 64 bits. The [join](join.md) has a separate unsigned 32-bit per-key bound. The adapter shifts each signed total by 2⁶³ after aggregation to preserve equality in unsigned arithmetic.

## What the proofs cover

- **Version compatibility.** The [v0.7.0 join definition](https://github.com/esdrasrocha/rattleblocks/blob/v0.7.0/guard/specs/Lib.antt) multiplies by one when there is no match. The [new expression](../../rattle/extra/guard/specs/Lib.antt) returns the left count for zero or one match. [`compatible-projection`](../../rattle/extra/guard/proofs/Lib.antt) proves both expressions agree on all natural count pairs. The actual function has contracts for both. [A regression test](../../tests/pipeline_test.py) pins the earlier definition. This covers one observable projection. It does not establish compatibility of every API or authorize reusing old database decisions.
- **Reconciliation.** `compatible-verdict` proves that zero reason bits means exactly that both supplied counts and both supplied totals agree. `merge-counts` proves the addition law for equal natural counts. The implementation checks the count and amount reason bits.
- **Composition.** Rattle checks the final decision against the five supplied counts. Python and Spark select fields, calculate summaries and pass them to the native executable. These steps are integration-tested. A proof of the entire distributed execution is outside this experiment.

**Counterexample.** Two rows worth 1 and 4 cents can be replaced by 2 and 3 cents in the same partition. Both checks pass. A row-level identity check would need stable keys and an explicit comparison of individual values.

[Python and SQLite tests](../../tests/pipeline_test.py) · [Spark comparison](../../tests/spark_pipeline.py) · [Rebuild and challenge the contracts](../verification.md)
