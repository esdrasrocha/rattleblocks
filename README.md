# CPF and CNPJ validation with Rattle

[Download v0.4.0](https://github.com/esdrasrocha/rattle-br-docs/releases/tag/v0.4.0) · [Databricks notebook](examples/databricks.py) · [Rule catalog](docs/catalog.md) · [Benchmarks](benchmarks/pipeline.md) · [Proofs](docs/verification.md)

**Check Brazilian identifiers offline. Keep the decision and the rule version together.** Use the same small Python package in a batch job, an API or a Spark pipeline. The Linux wheel includes the native validator. Consumers need no Rattle compiler or proof files.

**Scope.** A positive result means the text passes this project's format, repetition and check-digit rules. No data was checked with Receita Federal. This experiment has no official endorsement and cannot establish issuance, ownership, existence or registration status.

## Try it in Python

Use Python 3.10+ on x86-64 Linux with AVX2 and permission to run native executables. The wheel is about 227 KiB. Review the [build assumptions](docs/verification.md#build-from-source) before deploying.

```bash
python -m pip install "https://github.com/esdrasrocha/rattle-br-docs/releases/download/v0.4.0/rattle_br_docs-0.4.0-py3-none-linux_x86_64.whl#sha256=73bffbce078a3cac5a5dd1a00a9039d186b07aa4c611257ecc5ee60cc06b2de2"
```

```python
from brdocs import validate_many

validate_many("cpf", ["100.000.987-44", "10000098745", None])
# [True, False, None]
validate_many("cnpj", ["12.ABC.345/01DE-35", "11222333000181", "12abc34501de36"])
# [True, True, False]
```

Keep IDs as strings. Pass an iterable of values in one call. The [adapter](python/brdocs/__init__.py) preserves order, rejects embedded CR/LF and starts a native process per nonempty batch of up to 10,000 records. A missing value stays missing. Execution failures raise errors.

## Store a versioned decision in Spark

```python
from brdocs.spark import add_validation

silver = add_validation(bronze, "cpf", "cpf")
silver = add_validation(silver, "cnpj", "cnpj")
```

Each original column stays intact. For CPF the job adds three fields.

| Field | Example | Meaning |
| --- | --- | --- |
| `cpf_valid` | `false` | The input failed a local check. A null input returns null. |
| `cpf_policy` | `brdocs/cpf/v1` | The business rule in force |
| `cpf_rule` | `brdocs/0.4.0/cpf/<sha256>` | Adapter, document kind and native executable digest |

Write these fields with the input and source key to a trusted snapshot. Other projects can read it directly. On the next delivery, [`can_reuse`](docs/databricks.md) checks for unchanged input, matching policy and matching build. The [notebook](examples/databricks.py) validates only new or changed rows and keeps historical decisions. Local Spark tested. Managed Databricks remains untested.

## Why Brazil makes a useful test

- **CPF** has eleven digits. Two linked modulo-11 calculations catch errors that a length check misses. Eleven zeros pass the arithmetic and fail the repetition rule.
- **CNPJ** supports numeric and [alphanumeric identifiers](https://www.gov.br/receitafederal/pt-br/acesso-a-informacao/acoes-e-programas/programas-e-atividades/cnpj-alfanumerico). The first twelve positions allow ASCII letters or digits, the final two are decimal digits. Stripping every non-digit destroys information.

[Python](benchmarks/reference.py), [C](benchmarks/reference.c), Rust and SQL can implement the formulas. This experiment uses [Rattle](https://github.com/anthropics/rattle) to check whether the implementation accepts **exactly** the inputs described in a mathematical specification. Reverse one comparison and the [build fails](docs/verification.md#break-it-on-purpose). The proof covers the Rattle library through its returned verdict. Python, Spark, storage and I/O rely on tests and operational controls.

## What the stopwatch showed

For 100 million rows, the batched Rattle path took **31.25 s** in one local Spark run, compared with 55.75 s for a pandas UDF, 64.89 s for Spark SQL and 80.69 s for a scalar Python UDF. All agreed with expected results. The experiment repeated a 10,000-row synthetic pool. Hardware, batching and implementation choices matter.

- [Spark, pandas, three Python libraries, a PostgreSQL procedure and a local HTTP API](benchmarks/pipeline.md)
- [Native programs and Python calls](benchmarks/README.md) · C was fastest among the standalone programs. A single ID favored the Python function. Rust was not timed.

## From data validation to formally verified data engineering

The goal is a catalog of reusable rules. Each entry should expose its inputs, version, proof scope, counterexamples and a small deployment artifact. Start with the [two published rules and two custom examples](docs/catalog.md). To contribute, [build a component](CONTRIBUTING.md) or [reproduce the proofs](docs/verification.md).

[MIT](LICENSE) for original project code. Upstream components retain their licenses. The wheel includes third-party notices.
