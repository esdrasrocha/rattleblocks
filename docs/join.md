# Predict a left join before materializing it

[Quick start](../README.md#run-it-from-a-clone) · [Test report](release-review.md) · [All rules](catalog.md)

[Change the match count](https://esdrasrocha.github.io/rattleblocks/#join) · [Run the example](../examples/join.py) · [Inspect the proof](../guard/proofs/Lib.antt) · [Policy manifest](../python/brdocs/catalog.json)

A daily sales report expects one row per order. The customer table has two versions of customer A. Joining on the customer ID alone repeats both orders for A. No SQL error occurs. To protect this report, a data engineer can make the expected relationship explicit and stop the write if any order would be repeated.

## The smallest useful model

For a given left key, let `L` be its number of orders and `R` its number of matching customer records. An unmatched order survives once. Otherwise it contributes one row for every match.

$$
\text{output rows} = L \times \max(1,R)
$$

The two groups in the opening example are A with `(2, 2)` and B with `(1, 0)`. Their projected counts are four and one. The [SQLite demo](../examples/join.py) holds orders constant and varies the number of matches for A. Money is stored as integer cents.

| Matches for A | Predicted rows | SQLite rows | SQLite sum |
| ---: | ---: | ---: | ---: |
| 0 | 3 | 3 | R$230 |
| 1 | 3 | 3 | R$230 |
| 2 | 5 | 5 | R$380 |
| 3 | 7 | 7 | R$530 |
| 4 | 9 | 9 | R$680 |

The site replays [recorded observations](join-demo.json). Run `python tools/join_demo.py --check` after installing the wheel to compare every displayed value with a fresh execution.

B has no customer match in this table. Select **Include one match for B** for the other five cases. [Why a correct total can conceal missing customers](review.md).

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

With an existing [Spark session](pyspark.md#interactive-session), try the following on synthetic data.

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
| Per key | [Rattle](../guard/src/lib.rt) checks the exact [formula](../guard/specs/Lib.antt), preservation for zero or one match, and growth when a positive group has multiple matches. |
| All groups | [AnTT](../guard/proofs/Lib.antt) proves by induction over any finite list of count pairs that at most one match per group preserves the total. Exactly one match per group also implies zero unmatched rows. The theorems use natural numbers. |
| Grouping and execution | [256 seeded SQLite comparisons](../tests/guards.py) and [local Spark tests](../tests/spark_join.py) exercise actual joins, null keys, empty input and keys present only on the right. |
| Business meaning | A unique but incorrect customer still passes. Missing customers pass the repetition-only check and fail the mandatory lookup check. Revenue, correct key selection and version history require their own checks. |

The Spark adapter covers one top-level key with matching integer or string types and ordinary [SQL equality](https://spark.apache.org/docs/latest/sql-ref-null-semantics.html). Nulls have zero matches. A right-only duplicate has no effect. Null-safe equality, composite keys, range joins and post-join filters are outside this profile. The adapter groups both inputs and joins the counts. This can add significant shuffle work. A plain SQL check for duplicate keys may be cheaper. Measure both on the intended workload.

**Try breaking it.** The [negative test](../tests/negative.sh) lets two matches through as if there were one. The unchanged contract rejects that implementation.
