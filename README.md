![Rattle BR Docs · One rule, many pipelines](docs/banner.svg)

# Rattle BR Docs · Verified components for data engineering

[**Explore the rule marketplace**](https://esdrasrocha.github.io/rattle-br-docs/) · [Install v0.5.0](https://github.com/esdrasrocha/rattle-br-docs/releases/tag/v0.5.0) · [Examples](examples/cases.py) · [Proofs](docs/verification.md) · [Roadmap](docs/roadmap.md)

What happens when a bank receives 100 million customer records, a lottery ticket has twenty numbers or a loan leaves one cent unallocated? This project turns each problem into a small [Rattle](https://github.com/anthropics/rattle) component with a mathematical contract, tests and a versioned artifact.

**Seven Brazilian cases and three global components.** One 433 KiB Linux wheel includes the native executables. Consumers need no compiler, proof assistant or API key. Browse the [catalog in Markdown](docs/catalog.md) or download the [offline marketplace](https://github.com/esdrasrocha/rattle-br-docs/releases/download/v0.5.0/index.html).

## Try it in Python

Use x86-64 Linux with AVX2, Python 3.10+ and permission to execute native processes. Read the [toolchain assumptions](docs/verification.md#build-from-source) before use.

```bash
python -m pip install "https://github.com/esdrasrocha/rattle-br-docs/releases/download/v0.5.0/rattle_br_docs-0.5.0-py3-none-linux_x86_64.whl#sha256=3252c66c25c81825062db84431417554f6ebb8652ef475c5021b9aedafc3fc4b"
```

```python
from brdocs import catalog, validate_many
from brdocs.finance import allocate_many

print(catalog()["rules"].keys())
assert validate_many("cpf", ["100.000.987-44", "10000098745", None]) == [True, False, None]
assert validate_many("cnpj", ["12.ABC.345/01DE-35", "11222333000181"]) == [True, True]
assert validate_many("ibge", ["41:4106902", "42:4106902"]) == [True, False]

plan = allocate_many([(10_000, 0, 3)])[0]
assert list(plan.amounts()) == [3334, 3333, 3333]
```

## Pick a case

| Scope | Components | What makes the problem interesting |
| --- | --- | --- |
| Brazil | [CPF and CNPJ](docs/catalog.md) | Preserve leading zeros and alphanumeric company IDs across two check digits. |
| Brazil | [Bank customer screening](docs/banking.md) | Combine CPF, name reference, municipality and income evidence. Keep every finding. |
| Brazil | [NF-e, IBGE and CNAB 240](docs/catalog.md) | Reuse the CNPJ constructor, pin a reference table and reconcile file totals. |
| Brazil | [Mega-Sena](docs/mega.md) | Count winning six-number subsets without enumerating every combination. |
| Global | [GTIN and ISBN-13](docs/catalog.md) | Share one checksum across retail and books with an additional prefix check. |
| Global | [Cent allocation](docs/finance.md) | Preserve principal and residual exactly for SAC principal and depreciation examples. |

## Reuse in Spark

```python
from brdocs.spark import add_validation, add_bank

silver = add_validation(bronze, "cnpj", "cnpj")
screened = add_bank(joined_customers, reference_version="synthetic-v1")
```

The first call preserves the source and adds `cnpj_valid`, `cnpj_policy` and `cnpj_rule`. Persist them together under a stable key. [The notebook](examples/databricks.py) shows how to keep history and use `can_reuse` to recheck only changed inputs or stale versions. Composite rules also depend on their reference snapshot or draw. [Cluster guide](docs/databricks.md) · [Machine-readable manifest](python/brdocs/catalog.json).

## Reproduce the experiments

| Local experiment | Volume | Elapsed | Evidence |
| --- | ---: | ---: | --- |
| Native bank screening with input generation and result checks | 100 million distinct synthetic CPF bases | 123.504 s | [One timed run](docs/banking.md) |
| Native Mega-Sena scoring | 1.05 million synthetic tickets | 0.993 s | [Median of three](docs/mega.md) |
| Earlier local Spark experiment with CPF/CNPJ | 100 million rows from a repeated pool | 31.251 s | [One run per path](benchmarks/pipeline.md) |

All three agreed with the expected outputs. Different workloads and timers make the rows unsuitable for direct speed comparisons. [C and Python comparisons](benchmarks/README.md) · [PostgreSQL, local HTTP, pandas and Spark](benchmarks/pipeline.md). No managed Databricks run or production records were used.

## Break a proof on purpose

Change `[amount / periods, amount % periods]` to `[amount / periods, 0]` in a temporary copy. The [financial contract](finance/src/lib.rt) requires `periods × base + extra + residual = opening`. The build rejects the lost cent. [Run all 15 negative experiments](docs/verification.md#break-it-on-purpose) or [generate a new contract](docs/catalog.md#design-a-new-component).

**Research scope.** Proofs cover specified Rattle functions. Python, Spark, external data, CLI framing and storage require separate tests. No Receita Federal, Banco Central, CAIXA, GS1 or other authority verified or endorsed these results. Offline checks cannot establish registration, ownership, compliance, entitlement or authenticity. Upstream is an experimental research release. [MIT](LICENSE) applies to original code. Upstream software and data retain their own terms.
