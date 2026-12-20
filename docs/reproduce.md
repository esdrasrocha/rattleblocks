# Reproduce v0.6.0

Use the main branch for the latest local PySpark example. The wheel stays pinned to v0.6.0. The data generator needs only Python 3.10+ and the [tagged source](https://github.com/esdrasrocha/rattle-br-docs/tree/v0.6.0). Running the native code requires Linux x86-64 with AVX2, an executable filesystem and subprocess permission. Windows users can try a compatible x86-64 Linux installation under WSL. The [interactive demo](https://esdrasrocha.github.io/rattle-br-docs/#join) runs offline after downloading the release HTML.

## 1. Generate a dataset

Run from the repository root. The target must be a new directory. These commands work before installing the package.

```bash
python3 tools/fixtures.py generate out/sample
python3 tools/fixtures.py generate out/companies --rule cnpj --rows 10000 --seed 42
```

The first command creates 105 rows for each of the 12 rules. [The generator](../tools/fixtures.py) writes one JSONL file per rule plus `manifest.json` with the version, seed, policies, row count and SHA-256 digests. Each line contains a zero-based row index, an input and an expected result. Tickets also carry the draw. A typical join row looks like this.

```json
{"row":2,"input":[2,2],"expected":4}
```

Use the same tag, interpreter version, seed and row count for repeatable files. The default seed is `20261220`. Each rule has its own random stream. The same rule can be generated on its own. Some examples deliberately repeat boundary cases. Synthetic identifiers may coincidentally match real ones. Never use them to contact people or query public registries.

## 2. Check the answers

Install the wheel with the [README commands](../README.md#run-the-experiment-yourself). The default runner checks package identity, every native executable digest, the offline catalog, examples, adapter tests, recorded SQL runs and temporary fixtures. It leaves your generated files intact.

```bash
python tools/fixtures.py replay out/sample
python tools/fixtures.py replay out/companies
python tools/reproduce.py --rows 2500
```

The last command ran here with Python 3.12. All 30,000 synthetic rows matched. Replay checks output length, order, values and file digests in batches. A checksum can reveal an accidental edit relative to a trusted manifest. It cannot authenticate the manifest itself. The generator and implementation may share a mistaken assumption. Read the [independent SQL check](../tests/guards.py) and [document reference](../tests/check.py) alongside the examples.

**Prefer a download?** Get [fixtures-v0.6.0.zip](https://github.com/esdrasrocha/rattle-br-docs/releases/download/v0.6.0/fixtures-v0.6.0.zip) from the release. Compare its digest to [SHA256SUMS](https://github.com/esdrasrocha/rattle-br-docs/releases/download/v0.6.0/SHA256SUMS) and extract into a fresh folder.

```bash
python -m zipfile -e fixtures-v0.6.0.zip out/download
python tools/fixtures.py replay out/download
```

## 3. Test the integration or rebuild the proof

| Goal | Start here | Additional setup |
| --- | --- | --- |
| Run local PySpark | [Spark guide](pyspark.md#reproduce-locally) and `python tools/reproduce.py --spark --rows 2500` | Java 21, PySpark, pandas, PyArrow |
| See exactly what the compiler checks | [Verification guide](verification.md) and `./lab test` | Pinned compiler and Bazel |
| Watch a change fail | [Negative experiments](verification.md#break-it-on-purpose) and `./lab negative` | Same setup, 17 isolated mutations |
| Add a new rule | [Templates](catalog.md#design-a-new-component) and [review checklist](../CONTRIBUTING.md) | Python for generation, compiler for verification |

## 4. Scale up deliberately

The default suite never starts a database server or a 100-million-row job. Larger runs have their own generators. Use a scratch checkout and keep new measurements separate from historical files.

| Scenario | Input generator and command |
| --- | --- |
| Native bank screening | [C stream and checker](../benchmarks/bank_stream.c) called by [bank.py](../benchmarks/bank.py). Run `python3 benchmarks/bank.py` after a native build with GCC available. |
| Mega-Sena | [mega.py](../benchmarks/mega.py) builds a balanced pool of ticket sizes and hit counts. Run `python3 benchmarks/mega.py` after a native build. |
| CPF and CNPJ | [Native and Python recipes](../benchmarks/README.md) give the seeds, batch sizes and repetition counts. |
| Local Spark, pandas, PostgreSQL, Python libraries and HTTP | [Pipeline recipes](../benchmarks/pipeline.md#reproduce) include dependencies, smaller runs, local services and larger repeated pools. |

## Troubleshooting

- **Unsupported platform or AVX2 missing** · Use the generator or recorded demo. Installation of a matching wheel alone cannot establish CPU support.
- **Checksum or version mismatch** · Recreate a clean environment with the exact release tag and [pinned dependency](../requirements-demo.txt). Check that `PYTHONPATH` does not select another copy.
- **Dataset path already exists** · Pick a fresh directory. Generation refuses to replace earlier runs.
- **Permission denied on a worker** · Ask the platform team whether the runtime permits native subprocesses. Keep platform controls intact.
