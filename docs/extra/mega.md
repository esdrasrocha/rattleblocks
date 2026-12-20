# Case study · Brazilian Mega-Sena

[CPF and CNPJ](../../README.md) · [Guides](../README.md) · [Catalog](../catalog.md)

A ticket is an unordered set of 6–20 distinct numbers between 1 and 60. A draw contains exactly six distinct numbers in the same range. See the official [CAIXA rules and prize counts](https://loterias.caixa.gov.br/Paginas/Mega-Sena.aspx) and [draw procedure](https://loterias.caixa.gov.br/Paginas/regras-sorteios.aspx). No ticket purchase, prediction, official validation or payout is involved.

```python
from rattleblocks import score_many

draw = [1, 2, 3, 4, 5, 6]
tickets = [[1, 2, 3, 4, 5, 6, 7], [1, 1, 2, 3, 4, 5], None]
print(score_many(draw, tickets))
```

A ticket with seven numbers and six hits contains one six-hit subset and six five-hit subsets. A ticket with twenty numbers and six hits has 1,365 four-hit subsets, 84 five-hit subsets and one six-hit subset. Invalid tickets have `valid=False` with missing counts. Missing tickets stay missing. A bad draw stops the batch.

For a ticket with `n` numbers and `h` hits, the number of six-number subsets containing exactly `k` hits is `C(h,k) × C(n−h,6−k)`. The program evaluates the three closed forms directly. A ticket with twenty numbers would otherwise require enumerating 38,760 subsets.

For PySpark, run the Python example above and [create a local session](../pyspark.md#interactive-session) first.

```python
from rattleblocks.spark import add_mega

df = spark.createDataFrame([(t,) for t in tickets], "numbers array<int>")
scored = add_mega(df, "numbers", draw, draw_id="synthetic-001")
winning_tickets = scored.filter("mega.valid AND mega.hits >= 4")
assert winning_tickets.count() == 1
```

Use an integer array column and one contest per call. A ticket count, a person count and a count of winning subsets are different aggregates. Store the ticket, contest ID, draw numbers, policy and software identity together. A changed draw always requires rescoring.

## Proof and measurements

[Typed Rattle constructors and scoring](../../rattle/extra/mega/src/lib.rt) enforce the [specification](../../rattle/extra/mega/specs/Lib.antt) on sorted arrays. Internal zeros pad the ticket on the left. Draws have no padding. [Wire decoding, sorting and output](../../rattle/extra/megacli/src/main.rt) are tested separately. The specification encodes the tier formulas. Its correspondence with independent enumeration was checked for all 105 size/hit pairs across 813,960 subsets. We also tested 10,000 seeded tickets, 13 malformed tickets, 14 bad draws and two rejected mutations.

[ZIP replay](../../benchmarks/v0.8.0/mega.json) · [Earlier timing](../../benchmarks/mega-local.json) · [Reproduce](../../benchmarks/mega.py) · [Independent tests](../../tests/mega.py)

A single native process scored 1,050,000 synthetic rows in a median 1.634 seconds in the ZIP replay and 0.993 seconds in the earlier experiment. Each median covers three warmed runs. A 10,500-row pool repeated 100 times evenly covers all 105 cases. The timer includes process launch, pipe I/O, parsing, sorting, scoring and output capture. Preparation and byte-for-byte verification are outside the timer. This says nothing about CAIXA's internal infrastructure, publication delays or settlement process.
