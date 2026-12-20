![RattleBlocks · One rule, many pipelines](docs/banner.svg)

# RattleBlocks

**[Try the live demo](https://esdrasrocha.github.io/rattleblocks/#join)** · [Download the demo ZIP](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/rattleblocks-0.8.0-demo.zip) · [Browse 13 rules](docs/catalog.md) · [Read the test report](docs/release-review.md)

**Three orders. R$230 in sales. How did the report reach R$380?** Customer A appears twice in the lookup table. The join repeats both of A’s orders. Remove the entire lookup table and the total returns to R$230, even though no order has a customer.

[Change the matches](https://esdrasrocha.github.io/rattleblocks/#join) to see why row count and customer coverage need separate checks. Then [build a pipeline](https://esdrasrocha.github.io/rattleblocks/#builder) that also validates CPF and CNPJ and catches a cent moving between days.

> **Independent research experiment.** Rattle and AnTT check specific mathematical contracts. Python and PySpark prepare the data and run the checks. Use synthetic data. No production certification, registry lookups or endorsement from Anthropic or Brazilian authorities.

## Start from a ZIP

Use Linux x86-64 with AVX2, Python 3.10+ and permission to run native executables. Review the [checksums](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/SHA256SUMS) and [build assumptions](docs/verification.md#build-from-source). On other platforms, try the browser demo.

Extract the **[demo ZIP](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/rattleblocks-0.8.0-demo.zip)** and open a terminal in the folder containing `requirements-offline.txt`. This path works offline without Git or the compiler. The wheel filename still uses the original package name `rattle_br_docs`. Import `rattleblocks` in new code.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index -r requirements-offline.txt
python -m rattleblocks doctor
python examples/pipeline.py
```

Expect two discrepancies, **Mon −1 cent** and **Tue +1 cent**, followed by `Corrected delivery passed`. Both discrepancies were intentional. [Downloaded the source or fixtures instead?](docs/reproduce.md#from-a-zip)

## Try it in Python

```python
from rattleblocks import audit_join, validate_many

assert validate_many("cpf", ["100.000.987-44", "10000098745", None]) == [True, False, None]
assert validate_many("cnpj", ["12.ABC.345/01DE-35", "11222333000181"]) == [True, True]

a, b = audit_join([(2, 2), (1, 0)])
assert a.projected_rows + b.projected_rows == 5
assert b.unmatched_rows == 1
```

| I want to… | Start here |
| --- | --- |
| Validate Brazilian records | [CPF, CNPJ, NF-e, IBGE and CNAB 240](docs/catalog.md#brazil) · [Bank checks](docs/banking.md) · [Mega-Sena](docs/mega.md) |
| Combine rules in a job | [Python and PySpark plan](docs/pipeline.md) · [Join coverage](docs/join.md) · [Reuse decisions](docs/pyspark.md) |
| Process a large input | [Streaming](docs/streaming.md) · [C and Python timings](benchmarks/README.md) · [SQL, HTTP, pandas and Spark](benchmarks/pipeline.md) |
| Review an assumption | [When a correct count hides a failure](docs/review.md) · [Proofs and rejected changes](docs/verification.md) |

## Run the experiment yourself

After installation, run `python tools/reproduce.py`. Expect `PASS v0.8.0 · 13 rules · 105 rows per rule`. See [all test commands](docs/reproduce.md) for the larger sample, optional PySpark setup and proof build. The [release review](docs/release-review.md) covers results, failures and limitations.

## Why I built it

I'm [Esdras Rocha](https://github.com/esdrasrocha), a data engineer in Brazil. I kept seeing copies of the same business rule in SQL procedures, Python functions and Spark jobs. When one copy changes, which answer should a dashboard trust?

I started with Brazilian check digits. My goal is a shared place where a team can read a rule, inspect the guarantee, pin its version and reuse it across pipelines. All 13 rules run from Python and 12 support PySpark. [The project story](docs/story.md) explains the first counterexample.

[Propose a synthetic counterexample](https://github.com/esdrasrocha/rattleblocks/issues/new/choose) · [Contribute](CONTRIBUTING.md) · [Roadmap](docs/roadmap.md) · [Changes](CHANGELOG.md) · [MIT for original code](LICENSE)
