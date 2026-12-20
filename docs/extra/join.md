# Predict a left join before materializing it

[CPF and CNPJ](../../README.md) · [Guides](../README.md) · [Catalog](../catalog.md)

[Change the match count](https://esdrasrocha.github.io/rattleblocks/#join) · [Run the example](../../examples/join.py) · [Inspect the proof](../../rattle/extra/guard/proofs/Lib.antt) · [Policy manifest](../../python/brdocs/catalog.json)

Three orders worth R$100, R$50 and R$80 went into a query. The sales report came back with R$380. Every order had a valid amount. Every line of SQL ran successfully.

I designed that example around a problem I care about in data engineering. A team expects a customer table to have one row per customer. A second version of a customer appears, and suddenly a perfectly ordinary join counts two orders twice.

## The smallest useful model

For a given left key, let `L` be its number of orders and `R` its number of matching customer records. An unmatched order survives once. Otherwise it contributes one row for every match.

$$
\text{output rows} = L \times \max(1,R)
$$

## The counterexample

Choose **0** matches for A and leave **Include one match for B** unchecked. All three orders survive. The report still totals R$230. Every customer lookup failed.

The row-count contract promises that a left join with at most one match per group preserves row count. It works exactly as written. A finance team might also expect every order to point to a customer. Even checking the sum would miss this failure.

| Matches for A | Matches for B | SQL rows | Sum | Orders without a customer | No repetition | Complete coverage |
| ---: | ---: | ---: | ---: | ---: | --- | --- |
| 0 | 0 | 3 | R$230 | 3 | Pass | Fail |
| 1 | 0 | 3 | R$230 | 1 | Pass | Fail |
| 1 | 1 | 3 | R$230 | 0 | Pass | Pass |
| 2 | 1 | 5 | R$380 | 0 | Fail | Pass |
| 2 | 0 | 5 | R$380 | 1 | Fail | Fail |

The [ten recorded cases](../join-demo.json) cover both settings for B and zero through four matches for A. A has two orders and B has one. SQLite computes the output count, sum in cents and missing matches using a non-null right key. Rattle computes the two counts from frequencies. [Local PySpark](../../tests/spark_join.py) independently checks missing rows with a left anti join.

## Use the counts in Python

```python
from rattleblocks import audit_join, left_join_rows

projected = left_join_rows([(2, 2), (1, 0)])
assert sum(projected) == 5
audit = audit_join([(2, 2), (1, 0)])
assert sum(row.projected_rows for row in audit) == 5
assert sum(row.unmatched_rows for row in audit) == 1
```

The native program receives counts only. The caller owns key normalization and grouping. Counts per group must fit unsigned 32-bit integers. Each product fits an unsigned 64-bit integer. Sum in a type with enough room for the whole dataset.

## Stop a PySpark write

With an existing [Spark session](../pyspark.md#interactive-session), try the following on synthetic data.

```python
from rattleblocks.spark import left_join_impact

orders = spark.createDataFrame([("A", 10000), ("A", 5000), ("B", 8000)],
                               "customer_id string, cents long")
customers = spark.createDataFrame([("A",), ("A",), ("C",)], "customer_id string")
impact = left_join_impact(orders, customers, "customer_id")
impact.orderBy("join_key").show(truncate=False)
assert impact.where("extra_rows > 0").count() == 1
```

To enforce a many-to-one contract, check the result before joining the same frozen snapshots. The duplicate customer should stop the write. The example catches that expected exception so you can continue to the coverage check.

```python
def checked_join(orders, customers):
    counts = left_join_impact(orders, customers, "customer_id")
    if counts.where("extra_rows > 0").limit(1).count():
        raise ValueError("Expected at most one matching customer per order")
    return orders.join(customers, "customer_id", "left")

try:
    checked_join(orders, customers)
except ValueError as error:
    assert str(error) == "Expected at most one matching customer per order"
else:
    raise AssertionError("Duplicate customer went undetected")
```

For a **mandatory** reference lookup, request the additional count. One order lacks a match even though two extra rows appear elsewhere. The adapter reports both independently.

```python
audit = left_join_impact(orders, customers, "customer_id", coverage=True)
assert audit.where("unmatched_rows > 0").count() == 1
violations = audit.where("extra_rows > 0 OR unmatched_rows > 0")
```

With `coverage=True`, retain `coverage_policy` alongside the other identifiers. The default output schema remains unchanged. Keep the input snapshot IDs, `join_policy` and `join_rule` if you store the decision. A change on either side can invalidate it. A duplicate may represent legitimate history. Choose the applicable version using the business effective date before joining. Arbitrarily dropping one row can hide a defect.

## Where the proof ends

| Layer | Evidence |
| --- | --- |
| Per key | [Rattle](../../rattle/extra/guard/src/lib.rt) checks the exact [formula](../../rattle/extra/guard/specs/Lib.antt), preservation for zero or one match, and growth when a positive group has multiple matches. |
| All groups | [AnTT](../../rattle/extra/guard/proofs/Lib.antt) proves by induction over any finite list of count pairs that at most one match per group preserves the total. Exactly one match per group also implies zero unmatched rows. The `refines-unique` lemma lets `preserves-with-coverage` reuse `preserves-total`. The theorems use natural numbers. |
| Grouping and execution | [256 seeded SQLite comparisons](../../tests/guards.py) and [local Spark tests](../../tests/spark_join.py) exercise actual joins, null keys, empty input and keys present only on the right. |
| Business meaning | A unique but incorrect customer still passes. Missing customers pass the repetition-only check and fail the mandatory lookup check. Revenue, correct key selection and version history require their own checks. |

The Spark adapter covers one top-level key with matching integer or string types and ordinary [SQL equality](https://spark.apache.org/docs/latest/sql-ref-null-semantics.html). Nulls have zero matches. A right-only duplicate has no effect. Null-safe equality, composite keys, range joins and post-join filters are outside this profile. The adapter groups both inputs and joins the counts. This can add significant shuffle work. A plain SQL check for duplicate keys may be cheaper. Measure both on the intended workload.

## Reproduce the checks

Install the [pinned wheel](../reproduce.md#from-a-zip). Run these commands from the repository root.

```bash
python examples/join.py
python tools/join_demo.py --check
python tests/guards.py
python tests/compatibility.py
```

The [compatibility check](../../tests/compatibility.py) regenerates 1,260 rows, compares their byte hashes and policy IDs with the [v0.6.0 sample manifest](../../tests/baseline-v0.6.0.json) and checks each answer with this wheel. The reference manifest came from the [previous release](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.6.0/fixtures-v0.6.0.zip). This is finite regression evidence. General compatibility of arbitrary contracts remains open. A changed software build still invalidates a cached decision in the [reuse example](../pyspark.md).

For a deeper test, [set up the compiler](../verification.md) and run `./lab negative`. One change silently drops missing rows. The other skips a duplicate. Both must be rejected by their respective contracts.

**What could still go wrong?** Two customers could exchange IDs and pass both checks. Ask which independent data could establish the right relationship. [Try a second counterexample with equal totals across days](pipeline.md).
