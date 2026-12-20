# Reproduce v0.8.0

Use the matching v0.8.0 checkout and wheel. The data generator needs only Python 3.10+ and the [tagged source](https://github.com/esdrasrocha/rattleblocks/tree/v0.8.0). Running the native code requires Linux x86-64 with AVX2, an executable filesystem and subprocess permission. Windows users can try a compatible x86-64 Linux installation under WSL. The [interactive demo](https://esdrasrocha.github.io/rattleblocks/#join) runs offline after downloading the release HTML.

For the short demo, install the release wheel and run `python examples/pipeline.py`. Try the [interactive builder](https://esdrasrocha.github.io/rattleblocks/#builder) with the same sample.

## From a ZIP

| Download | Contents | Install command from the extracted folder |
| --- | --- | --- |
| [Demo ZIP](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/rattleblocks-0.8.0-demo.zip) | Source, offline catalog, tests, generator and pinned Linux wheel | `python -m pip install -r requirements-offline.txt` |
| [Source code ZIP](https://github.com/esdrasrocha/rattleblocks/archive/refs/tags/v0.8.0.zip) | Tagged source, examples and tests | `python -m pip install -r requirements-demo.txt` with internet access |
| [Fixtures ZIP](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/fixtures-v0.8.0.zip) | 1,365 synthetic rows and answers only | Extract separately and replay with either installation |

Extract the entire archive. Use the directory containing `README.md` and `tools/` as your working directory. Create and activate a virtual environment as shown in the [quick start](../README.md#start-from-a-zip). Keep the source folder and the downloaded wheel together in the demo. Only the optional proof build needs a Rattle compiler.

| Command | Expected observation |
| --- | --- |
| `python -m rattleblocks doctor` | Five native files, the IBGE snapshot and two smoke checks pass |
| `python -m rattleblocks list` | 13 components and their policy IDs |
| `python examples/cases.py` | 13 working examples |
| `python examples/join.py` | Ten Rattle projections agree with SQLite |
| `python examples/pipeline.py` | Two discrepancies, then a successful corrected delivery |
| `python tools/reproduce.py` | All suites and 105 generated rows per rule pass |
| `python tools/reproduce.py --rows 2500` | 32,500 synthetic outputs agree |
| `python tools/reproduce.py --spark` | After [installing optional Spark dependencies](pyspark.md#reproduce-locally), local integration and decision reuse also pass |

Open `docs/index.html` in a browser for the catalog. Run the builder snippets from the extracted root, where `examples.pipeline` is importable. The optional browser check uses Node.js, Playwright and Chromium. Run `node tests/market.cjs` with Playwright available to Node. Set `CHROMIUM_PATH` for a custom executable.

The developer-only proof build requires [separate setup](verification.md). If the extraction utility stripped execute permissions, run `chmod +x lab setup-community` after reviewing the files. The optional benchmarks and proof builds are independent of the default reproduction suite.

## 1. Generate a dataset

Run from the repository root. The target must be a new directory. These commands work before installing the package.

```bash
python3 tools/fixtures.py generate out/sample
python3 tools/fixtures.py generate out/companies --rule cnpj --rows 10000 --seed 42
```

The first command creates 105 rows for each of the 13 rules. [The generator](../tools/fixtures.py) writes one JSONL file per rule plus `manifest.json` with the version, seed, policies, row count and SHA-256 digests. Each line contains a zero-based row index, an input and an expected result. Tickets also carry the draw. A typical join row looks like this.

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

The last command ran here with Python 3.12. All 32,500 synthetic rows matched. Replay checks output length, order, values and file digests in batches. A checksum can reveal an accidental edit relative to a trusted manifest. It cannot authenticate the manifest itself. The generator and implementation may share a mistaken assumption. Read the [independent SQL check](../tests/guards.py) and [document reference](../tests/check.py) alongside the examples.

**Prefer a download?** Get [fixtures-v0.8.0.zip](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/fixtures-v0.8.0.zip) from the release. Compare its digest to [SHA256SUMS](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/SHA256SUMS) and extract into a fresh folder.

```bash
python -m zipfile -e fixtures-v0.8.0.zip out/download
python tools/fixtures.py replay out/download
```

## 3. Test the integration or rebuild the proof

| Goal | Start here | Additional setup |
| --- | --- | --- |
| Run local PySpark | [Spark guide](pyspark.md#reproduce-locally) and `python tools/reproduce.py --spark --rows 2500` | Java 21, PySpark, pandas, PyArrow |
| See exactly what the compiler checks | [Verification guide](verification.md) and `./lab test` | Pinned compiler and Bazel |
| Watch a change fail | [Negative experiments](verification.md#break-it-on-purpose) and `./lab negative` | Same setup, 20 isolated mutations |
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
