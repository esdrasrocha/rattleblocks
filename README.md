![RattleBlocks · One rule, many pipelines](docs/banner.svg)

# RattleBlocks

An independent experiment in **reusable, formally specified rules for data engineering**, built with Rattle and AnTT. All 13 rules run in Python. Twelve also have PySpark adapters.

[**Download demo ZIP**](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/rattleblocks-0.8.0-demo.zip) · [Build a pipeline](https://esdrasrocha.github.io/rattleblocks/#builder) · [Try the interactive demo](https://esdrasrocha.github.io/rattleblocks/#join) · [Browse 13 rules](docs/catalog.md) · [Download v0.8.0](https://github.com/esdrasrocha/rattleblocks/releases/tag/v0.8.0) · [Reproduce the results](docs/reproduce.md) · [Read the proofs](docs/verification.md)

**How can R$230 in orders turn into R$380 after a single `LEFT JOIN`?** A customer appears twice in the lookup table. Both of their orders now appear twice in the report.

| Customer | Original orders | Matches | Output rows | Reported total |
| --- | ---: | ---: | ---: | ---: |
| A | R$100 + R$50 | 2 | 4 | R$300 |
| B | R$80 | 0 | 1 | R$80 |
| **Total** | **R$230** | | **5** | **R$380** |

[Change the number of matches](https://esdrasrocha.github.io/rattleblocks/#join) or [run the SQLite experiment](examples/join.py). Rattle predicts the row count from key frequencies. SQLite runs the join and measures the money. The [proof](guard/proofs/Lib.antt) explains why at most one match per left key preserves the total row count.

**Now remove every customer.** Three orders and R$230 still appear in the report. Every lookup failed. [See how one counterexample led to a second proof](docs/review.md) and try both checks in the demo.

> **Experimental research project.** The contracts cover specific functions under stated assumptions. Python, SQL, Spark and the business definition need separate review. Use synthetic data. This independent project has no production certification or official endorsement.

## Start from a ZIP

On Linux x86-64 with AVX2, Python 3.10+ and permission to run native programs, extract the [demo ZIP](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/rattleblocks-0.8.0-demo.zip). Open a terminal in the extracted folder containing this README. The demo includes the wheel and works offline. [Check its digest](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/SHA256SUMS) and review the [build assumptions](docs/verification.md#build-from-source) first.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-offline.txt
python -m rattleblocks doctor
python examples/pipeline.py
python tools/reproduce.py
```

A successful run ends with `PASS v0.8.0 · 13 rules · 105 rows per rule`. If you downloaded GitHub's **Source code (zip)**, use `requirements-demo.txt` instead. It downloads the same pinned wheel. [ZIP guide and optional PySpark tests](docs/reproduce.md#from-a-zip)

## Compose a delivery check

The [interactive builder](https://esdrasrocha.github.io/rattleblocks/#builder) turns your choices into Python. Try it with [two days of synthetic sales](examples/pipeline.py). One cent moved from Monday to Tuesday. The total stayed at R$230, yet both days are wrong.

```python
# From the release checkout with the wheel installed
from rattleblocks import Pipeline
from examples.pipeline import source, target, reference

plan = Pipeline(documents={"person": "cpf", "firm": "cnpj"},
                join_key="customer", partition="day", cents="cents")
report = plan.run(source, target, reference)
assert not report.passed
assert [item.partition for item in report.mismatches] == ["Mon", "Tue"]
```

[Run the same plan in PySpark](docs/pipeline.md#pyspark) · [See what the compatibility proof covers](docs/pipeline.md#what-the-proofs-cover)

## Why I built it

I'm [Esdras Rocha](https://github.com/esdrasrocha), a data engineer in Brazil. I keep running into the same validation rules in SQL procedures, Python functions and Spark jobs. When one copy changes, which answer should a dashboard trust?

I started with Brazilian CPF and CNPJ check digits. My goal is a shared place where a team can **read a rule, inspect exactly what was proved, pin a version and reuse it across pipelines**. In this experimental [marketplace](https://esdrasrocha.github.io/rattleblocks/), each component has a contract, a test suite, an executable digest and a working example. Seven rules focus on Brazil. The other six are global.

## Try it in Python

Use Python 3.10+ on Linux x86-64 with AVX2 and permission to run native executables. The 499 KiB wheel bundles five executables. Consumers can skip compiler setup. Review the [build assumptions](docs/verification.md#build-from-source) before installing.

```bash
python -m pip install "https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/rattle_br_docs-0.8.0-py3-none-linux_x86_64.whl#sha256=9eec92a47e9b0a714583593aa89c306c4c035576f99636b5fe3c1d917cd152aa"
```

```python
from rattleblocks import audit_join, validate_many

# Two orders for A with two matches, one order for B with none.
a, b = audit_join([(2, 2), (1, 0)])
assert a.projected_rows + b.projected_rows == 5
assert b.unmatched_rows == 1
assert validate_many("cpf", ["100.000.987-44", "10000098745", None]) == [True, False, None]
assert validate_many("cnpj", ["12.ABC.345/01DE-35", "11222333000181"]) == [True, True]
```

Run `python -m rattleblocks doctor` to check the installation and `python -m rattleblocks list` to inspect the catalog. The wheel keeps the distribution name `rattle-br-docs` so pip can upgrade earlier installs. Existing `brdocs` imports still work. [Migration and compatibility](CHANGELOG.md)

[All 13 examples](examples/cases.py) · [Offline catalog](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/index.html) · [Versioned manifest](python/brdocs/catalog.json)

## Run the experiment yourself

From a fresh directory on a supported machine, clone the release and install the pinned wheel. After installation, the default suite works offline.

```bash
git clone --depth 1 --branch v0.8.0 https://github.com/esdrasrocha/rattleblocks.git
cd rattleblocks
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-demo.txt
python examples/pipeline.py
python tools/reproduce.py
```

Expect `PASS v0.8.0 · 13 rules · 105 rows per rule`. To keep the inputs, [generate JSONL files](docs/reproduce.md) with expected results or [download 1,365 synthetic examples](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/fixtures-v0.8.0.zip). Generating them only needs Python and the source tree.

## Choose a rule

| Scope | Cases | Question |
| --- | --- | --- |
| Brazil | [CPF and CNPJ](docs/catalog.md#brazil) | Do the check digits match, including alphanumeric CNPJ? |
| Brazil | [Bank customer checks](docs/banking.md) | Can a pipeline reuse CPF and keep each data quality finding? |
| Brazil | [NF-e, IBGE and CNAB 240](docs/catalog.md#brazil) | Does an invoice key, location or trailer count fit the supported profile? |
| Brazil | [Mega-Sena](docs/mega.md) | How many six-number subsets qualify for each prize tier? |
| Global | [Batch reconciliation](docs/pipeline.md) | Does every partition preserve counts and integer cents? |
| Global | [Left join](docs/join.md) | Which keys would multiply orders or leave them unmatched? |
| Global | [Cent allocation](docs/finance.md) | Can we divide principal or depreciation without losing a cent? |
| Global | [GTIN and ISBN-13](docs/catalog.md#global) | Can two standards reuse one checksum? |
| Global | [Password policy simulation](docs/password-policy.md) | Do three synthetic facts satisfy a decision rule? Python only. |

A passing checksum cannot establish registration or ownership. No real records were checked with Receita Federal. No authority, including Banco Central, CAIXA or GS1, validated these rules.

## Reuse in Spark

For a report that requires exactly one customer per order, check both conditions before writing.

```python
from rattleblocks.spark import add_validation, left_join_impact

impact = left_join_impact(orders, customers, "customer_id", coverage=True)
if impact.where("extra_rows > 0 OR unmatched_rows > 0").limit(1).count():
    raise ValueError("Expected exactly one customer per order")

silver = add_validation(bronze, "cnpj", "cnpj")
```

Run the check and join against the same frozen inputs. The [join guide](docs/join.md) explains nulls and shuffle costs. The second example keeps the input and adds `cnpj_valid`, `cnpj_policy` and `cnpj_rule`. The [local PySpark example](examples/reuse_pyspark.py) writes a Parquet snapshot and reads it back for a second delivery. It reuses two CPF decisions, evaluates two inputs and keeps five history entries. [Run the example with PySpark 4.0.1](docs/pyspark.md#reproduce-locally).

## Evidence and limits

- **Formal checks** · [Rattle](https://github.com/anthropics/rattle) and AnTT check the contracts at build time. [20 deliberate mistakes](docs/verification.md#break-it-on-purpose) were rejected by the build, including a lost cent and a missed duplicate. The build used a pinned community compiler and cached upstream results.
- **Integration tests** · [32,500 synthetic rows](docs/reproduce.md) matched expected results across 13 rules. The join projection also agreed with SQLite across 256 seeded batches and with local Spark on the [edge cases](tests/spark_join.py).
- **Python memory** · [Streaming 2 million synthetic CPF inputs](docs/streaming.md) reduced median peak memory of the Python process from 31.4 to 16.0 MiB across three runs per method. The input cycles through three values. Use `iter_validate` to consume a batch at a time.
- **Earlier local measurements** · [100 million synthetic bank records in 123.504 s](docs/banking.md), [1.05 million tickets in 0.993 s](docs/mega.md) and [100 million Spark rows from a repeated pool in 31.251 s](benchmarks/pipeline.md). Different inputs, timers and hardware make the numbers workload-specific. See [C and Python baselines](benchmarks/README.md).

## Help improve a rule

Can you find an input where our specification gives the wrong business answer? [Send a synthetic counterexample](https://github.com/esdrasrocha/rattleblocks/issues/new/choose), [design a contract](docs/catalog.md#design-a-new-component) or [contribute a test](CONTRIBUTING.md). The most useful review starts with the definition.

[Community questions and counterexamples](docs/review.md) · [Project story](docs/story.md) · [Roadmap](docs/roadmap.md) · [Release notes](CHANGELOG.md) · [MIT for original code](LICENSE). Upstream code and reference data retain their own terms.
