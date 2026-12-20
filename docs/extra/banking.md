# Case study · 100 million synthetic bank records

[CPF and CNPJ](../../README.md) · [Guides](../README.md) · [Catalog](../catalog.md)

A data team receives an individual customer snapshot. Which records need another look, and why? This Brazilian example composes the existing CPF constructor with an IBGE lookup and evidence checks. Every row can carry several findings. There is no transaction, credit decision, account blocking or live registry access.

## Run a batch

```python
from rattleblocks import assess_many, Finding

rows = [
    ("10000098744", "Demo Person", "Demo Person", "41:4106902", True),
    ("10000098745", "Demo", "Demo Person", "42:4106902", False),
]
flags = assess_many(rows)
assert flags[0] == Finding.CLEAR
assert flags[1] == 57
assert flags[1] & Finding.NAME_DIFFERS
```

Use a trusted one-to-one reference join before the call. The columns are CPF, reported name, independently sourced full name, numeric UF and municipality joined with `:`, and a Boolean indicating income evidence. Input names are compared exactly after outer ASCII trimming. A legitimate spelling difference may require review. A missing reference is a separate finding. Word counts cannot establish a full legal name.

| Bit value | Finding |
| ---: | --- |
| 1 | Missing or structurally invalid CPF |
| 2 | Missing reported name |
| 4 | Missing reference name |
| 8 | Different names when both are present |
| 16 | Missing or inconsistent UF/municipality, or absent code in the pinned IBGE snapshot |
| 32 | Missing income evidence flag or false flag |
| 64 | Malformed transport row, returned alone |

A zero mask means no listed findings. Truthful evidence, actual residence, CPF ownership and registry status are outside the model.

For PySpark, run the Python example above and [create a local session](../pyspark.md#interactive-session) first.

```python
from rattleblocks.spark import add_bank

joined = spark.createDataFrame(
    rows, "cpf string, name string, reference_name string, location string, income_evidence boolean"
)
screened = add_bank(joined, reference_version="synthetic-v1")
review = screened.filter("bank_findings <> 0")
assert [r.bank_findings for r in review.collect()] == [57]
```

Default columns are `cpf`, `name`, `reference_name`, `location` and `income_evidence`. Keep `bank_findings`, `bank_reference`, `bank_policy` and `bank_rule` with the controlled snapshot. Recompute if any input, reference snapshot, policy or build changes. Store evidence under access controls. Use only synthetic examples in public issues.

## Which parts relate to the Banco Central do Brasil?

[Circular 3,978, articles 16 and 18](https://normativos.bcb.gov.br/Lists/Normativos/Attachments/50905/Circ_3978_v6_L.pdf) addresses identification, including full name and CPF for natural persons in the ordinary domestic case, and qualification including residence and financial capacity. The circular also sets verification duties and includes exceptions. This limited example targets domestic individuals with a CPF.

Exact name comparison, the municipality format, the evidence flag and the bit values are local demonstration choices. No rule here is a declaration of compliance. No institution or authority supplied or endorsed the test data. A future legal-entity policy would need separate rules for beneficial ownership and applicable exceptions. Article 25 uses a risk-based threshold subject to a ceiling. Do not hard-code a universal 25% cutoff.

## Evidence

The [Rattle contracts](../../rattle/extra/quality/src/lib.rt) check the findings formula, normalized UF and candidate equality, and reuse the [CPF parser](../../rattle/documents/src/lib.rt). The [native CLI](../../rattle/extra/datacli/src/main.rt) performs framing, lookup and name comparison. [Tests](../../tests/quality.py) cover all 64 Boolean combinations and malformed rows. Local Spark covers nulls and combined flags. No claim is made about the correctness of an upstream join.

| Synthetic rows | Earlier run (s) | v0.8.0 replay (s) | Mismatches per run |
| ---: | ---: | ---: | ---: |
| 1,000,000 | 1.311 | 1.596 | 0 |
| 10,000,000 | 14.772 | 13.719 | 0 |
| 100,000,000 | 123.504 | 152.565 | 0 |

[ZIP replay](../../benchmarks/v0.8.0/bank.json) · [Earlier run](../../benchmarks/bank-local.json) · [Runner](../../benchmarks/bank.py) · [Independent generator and checker](../../benchmarks/bank_stream.c)

Each column reports one timed run per size after a 10,000-row warm-up on Linux x86-64, AMD EPYC 9V74. One native Rattle process, a concurrent C generator and a C result checker communicate through pipes. The timer includes generating distinct nine-digit bases, validation and checking every mask in order, including missing or extra lines. There are eight evenly repeated synthetic scenarios. Names and municipalities have low cardinality. No registry, distributed shuffle, data lake I/O or managed cluster is measured. The large run used 100 million synthetic keys, not a population of real customers.

Run `python3 benchmarks/bank.py` with GCC after [preparing the executables](../reproduce.md#4-scale-up-deliberately). The test streams data without retaining a customer file.
