![Rattle BR Docs · One rule, many pipelines](docs/banner.svg)

# Rattle BR Docs

[**Try the interactive demo**](https://esdrasrocha.github.io/rattle-br-docs/#join) · [Browse 12 rules](docs/catalog.md) · [Download v0.6.0](https://github.com/esdrasrocha/rattle-br-docs/releases/tag/v0.6.0) · [Reproduce the results](docs/reproduce.md) · [Read the proofs](docs/verification.md)

**How can R$230 in orders turn into R$380 after a single `LEFT JOIN`?** A customer appears twice in the lookup table. Both of their orders now appear twice in the report.

| Customer | Original orders | Matches | Output rows | Reported total |
| --- | ---: | ---: | ---: | ---: |
| A | R$100 + R$50 | 2 | 4 | R$300 |
| B | R$80 | 0 | 1 | R$80 |
| **Total** | **R$230** | | **5** | **R$380** |

[Change the number of matches](https://esdrasrocha.github.io/rattle-br-docs/#join) or [run the SQLite experiment](examples/join.py). Rattle predicts the row count from key frequencies. SQLite runs the join and measures the money. The [proof](guard/proofs/Lib.antt) explains why at most one match per left key preserves the total row count.

> **Experimental research project.** The contracts cover specific functions under stated assumptions. Python, SQL, Spark and the business definition need separate review. Use synthetic data. This independent project has no production certification or official endorsement.

## Why I built it

I'm [Esdras Rocha](https://github.com/esdrasrocha), a data engineer in Brazil. I keep running into the same validation rules in SQL procedures, Python functions and Spark jobs. When one copy changes, which answer should a dashboard trust?

I started with Brazilian CPF and CNPJ check digits. My goal is a shared place where a team can **read a rule, inspect exactly what was proved, pin a version and reuse it across pipelines**. In this experimental [marketplace](https://esdrasrocha.github.io/rattle-br-docs/), each component has a contract, a test suite, an executable digest and a working example. All 12 run from Python. Eleven have PySpark adapters.

## Try it in Python

Use Python 3.10+ on Linux x86-64 with AVX2 and permission to run native executables. The 492 KiB wheel bundles five executables. Consumers can skip compiler setup. Review the [build assumptions](docs/verification.md#build-from-source) before installing.

```bash
python -m pip install "https://github.com/esdrasrocha/rattle-br-docs/releases/download/v0.6.0/rattle_br_docs-0.6.0-py3-none-linux_x86_64.whl#sha256=0cb548738a5d0802541a84b326b9591b3727295e51d88fc7a206dcfb02a8fbbd"
```

```python
from brdocs import validate_many
from brdocs.guard import left_join_rows

# Two orders for A with two matches, one order for B with none.
assert left_join_rows([(2, 2), (1, 0)]) == [4, 1]
assert validate_many("cpf", ["100.000.987-44", "10000098745", None]) == [True, False, None]
assert validate_many("cnpj", ["12.ABC.345/01DE-35", "11222333000181"]) == [True, True]
```

[All 12 examples](examples/cases.py) · [Offline catalog](https://github.com/esdrasrocha/rattle-br-docs/releases/download/v0.6.0/index.html) · [Versioned manifest](python/brdocs/catalog.json)

## Run the experiment yourself

From a fresh directory on a supported machine, clone the current examples and install the pinned wheel. After installation, the default suite works offline.

```bash
git clone --depth 1 --branch main https://github.com/esdrasrocha/rattle-br-docs.git
cd rattle-br-docs
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-demo.txt
python examples/join.py
python tools/reproduce.py
```

Expect `PASS v0.6.0 · 12 rules · 105 rows per rule`. To keep the inputs, [generate JSONL files](docs/reproduce.md) with expected results or [download 1,260 synthetic examples](https://github.com/esdrasrocha/rattle-br-docs/releases/download/v0.6.0/fixtures-v0.6.0.zip). Generating them only needs Python and the source tree.

## Choose a rule

| Scope | Cases | Question |
| --- | --- | --- |
| Brazil | [CPF and CNPJ](docs/catalog.md#brazil) | Do the check digits match, including alphanumeric CNPJ? |
| Brazil | [Bank customer checks](docs/banking.md) | Can a pipeline reuse CPF and keep each data quality finding? |
| Brazil | [NF-e, IBGE and CNAB 240](docs/catalog.md#brazil) | Does an invoice key, location or trailer count fit the supported profile? |
| Brazil | [Mega-Sena](docs/mega.md) | How many six-number subsets qualify for each prize tier? |
| Global | [Left join](docs/join.md) | Which keys would multiply the rows? |
| Global | [Cent allocation](docs/finance.md) | Can we divide principal or depreciation without losing a cent? |
| Global | [GTIN and ISBN-13](docs/catalog.md#global) | Can two standards reuse one checksum? |
| Global | [Password policy simulation](docs/password-policy.md) | Do three synthetic facts satisfy a decision rule? Python only. |

A passing checksum cannot establish registration or ownership. No real records were checked with Receita Federal. No authority, including Banco Central, CAIXA or GS1, validated these rules.

## Reuse in Spark

```python
from brdocs.spark import add_validation, left_join_impact

impact = left_join_impact(orders, customers, "customer_id")
if impact.where("extra_rows > 0").limit(1).count():
    raise ValueError("Customer lookup would multiply orders")

silver = add_validation(bronze, "cnpj", "cnpj")
```

Run the check and join against the same frozen inputs. The [join guide](docs/join.md) explains nulls and shuffle costs. The second example keeps the input and adds `cnpj_valid`, `cnpj_policy` and `cnpj_rule`. The [local PySpark example](examples/reuse_pyspark.py) writes a Parquet snapshot and reads it back for a second delivery. It reuses two CPF decisions, evaluates two inputs and keeps five history entries. [Run the example with PySpark 4.0.1](docs/pyspark.md#reproduce-locally).

## Evidence and limits

- **Formal checks** · [Rattle](https://github.com/anthropics/rattle) and AnTT check the contracts at build time. [17 deliberate mistakes](docs/verification.md#break-it-on-purpose) were rejected by the build, including a lost cent and a missed duplicate. The build used a pinned community compiler and cached upstream results.
- **Integration tests** · [30,000 synthetic rows](docs/reproduce.md) matched expected results across 12 rules. The join projection also agreed with SQLite across 256 seeded batches and with local Spark on the [edge cases](tests/spark_join.py).
- **Earlier local measurements** · [100 million synthetic bank records in 123.504 s](docs/banking.md), [1.05 million tickets in 0.993 s](docs/mega.md) and [100 million Spark rows from a repeated pool in 31.251 s](benchmarks/pipeline.md). Different inputs, timers and hardware make the numbers workload-specific. See [C and Python baselines](benchmarks/README.md).

## Help improve a rule

Can you find an input where our specification gives the wrong business answer? [Send a synthetic counterexample](https://github.com/esdrasrocha/rattle-br-docs/issues/new/choose), [design a contract](docs/catalog.md#design-a-new-component) or [contribute a test](CONTRIBUTING.md). The most useful review starts with the definition.

[Project story](docs/story.md) · [Roadmap](docs/roadmap.md) · [Release notes](CHANGELOG.md) · [MIT for original code](LICENSE). Upstream code and reference data retain their own terms.
