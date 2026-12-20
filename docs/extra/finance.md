# Financial arithmetic · Where did the last cent go?

[CPF and CNPJ](../../README.md) · [Guides](../README.md) · [Catalog](../catalog.md)

Divide 10,000 cents across three periods and round each share down. The total is 9,999. This component carries the remaining cent explicitly. It is a building block for two examples, principal amortization and straight-line depreciation.

```python
from rattleblocks import allocate_many

sac, asset = allocate_many([(10_000, 0, 3), (10_000, 1_000, 7)])
assert list(sac.amounts()) == [3334, 3333, 3333]
assert list(asset.amounts()) == [1286, 1286, 1286, 1286, 1286, 1285, 1285]
assert 10_000 - sum(asset.amounts()) == 1_000
```

Each input is a tuple of opening balance, residual balance and number of periods. Use nonnegative integer minor units. The native API accepts unsigned 64-bit values, requires a positive period count and rejects residuals above the opening balance. The Python adapter returns `None` on invalid rows. The local rounding policy allocates one additional cent in each of the first `r` periods. Other conventions may place it at the end. Version any change in policy.

For opening `P`, residual `F` and periods `n`, the [Rattle function](../../rattle/extra/finance/src/lib.rt) computes the quotient `q` and remainder `r` of `P − F` divided by `n`. The [AnTT proof](../../rattle/extra/finance/proofs/Lib.antt) uses Euclidean division. The contract establishes both identities for all inputs that meet the preconditions.

- `n × q + r + F = P`
- `0 ≤ r < n`

This compact representation avoids an exploded table. A change that drops the remainder fails the conservation proof. The [Python iterator](../../python/brdocs/finance.py) expands only when requested. Integration tests independently compare with `divmod`, sum the schedules and exercise values at the unsigned 64-bit limit.

For PySpark, run the Python example above and [create a local session](../pyspark.md#interactive-session) first.

```python
from rattleblocks.spark import add_allocation

df = spark.createDataFrame([(10_000, 0, 3)], "opening long, residual long, periods long")
plans = add_allocation(df)
row = plans.select("allocation.base", "allocation.extra").first()
assert (row.base, row.extra) == (3333, 1)
```

Spark inputs are signed integer columns. Invalid or missing inputs produce null plan fields. Store the original columns with the result. No floating-point calculations are used.

**Scope.** The SAC recipe distributes principal only. The depreciation recipe models equal periods and a fixed residual. Interest, dates, fees, impairment, tax rules and accounting policy remain outside the contract. A full Price schedule requires a separate versioned rate convention and a final-payment reconciliation. See [future work](../roadmap.md).
