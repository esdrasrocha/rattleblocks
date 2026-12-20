# Reproduce v0.8.0

[Quick start](../README.md#run-it-from-a-clone) · [Test report](release-review.md) · [All rules](catalog.md)

Use the matching v0.8.0 checkout and wheel. The data generator needs only Python 3.10+ and the [tagged source](https://github.com/esdrasrocha/rattleblocks/tree/v0.8.0). Running the native code requires Linux x86-64 with AVX2, an executable filesystem and subprocess permission. Windows users can try a compatible x86-64 Linux installation under WSL. The [CPF and CNPJ demo](https://esdrasrocha.github.io/rattleblocks/#documents) works offline from `docs/index.html` on main. The original release HTML opens with the join example.

For CPF and CNPJ alone, use the [native CLI](../README.md#run-it-from-a-clone). The remaining instructions cover the optional Python package and the full catalog. The release ZIP keeps its original README. This guide includes the follow-up [test report](release-review.md) and revised instructions.

## From a ZIP

| Source | Contents | Install command from the project folder |
| --- | --- | --- |
| Git clone of `main` | Current guides and tests with the v0.8.0 rules | `python -m pip install -r requirements-demo.txt` with internet access |
| [Demo ZIP](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/rattleblocks-0.8.0-demo.zip) | Source, offline catalog, tests, generator and pinned Linux wheel | `python -m pip install --no-index -r requirements-offline.txt` |
| [Source code ZIP](https://github.com/esdrasrocha/rattleblocks/archive/refs/tags/v0.8.0.zip) | Tagged source, examples and tests | `python -m pip install -r requirements-demo.txt` with internet access |
| [Fixtures ZIP](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/fixtures-v0.8.0.zip) | 1,365 synthetic rows and answers only | Extract separately and replay with either installation |

For the release assets, put [SHA256SUMS](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/SHA256SUMS) next to the downloaded files and run `sha256sum --check --ignore-missing SHA256SUMS` on Linux. Confirm an `OK` line for each file you plan to use. GitHub generates the source ZIP separately. It has no entry in this manifest.

Extract the entire archive. Use the directory containing `README.md` and `tools/` as your working directory. Create and activate a virtual environment as shown in the [quick start](../README.md#start-from-a-zip). Keep the source folder and the downloaded wheel together in the demo. The native quick start extracts only `brcheck`. Install the Python wheel using the matching command in the table before running the suite below. Only the optional proof build needs a Rattle compiler. A Git clone installs the same way as the source ZIP. Clone `main` for the current guides and tests, or add `--depth 1 --branch v0.8.0` for the tagged files.

The offline installation covers the core Python demo. Use the following checklist in order. The last command needs extra software.

| Command | Expected observation |
| --- | --- |
| `python -m rattleblocks doctor` | Five native files, the IBGE snapshot and two smoke checks pass |
| `python -m rattleblocks list` | 13 components and their policy IDs |
| `python examples/cases.py` | 13 working examples |
| `python examples/join.py` | Ten Rattle projections agree with SQLite |
| `python examples/pipeline.py` | Two discrepancies, then a successful corrected delivery |
| `python tools/reproduce.py` | Core suites and 105 generated rows per rule pass |
| `python tools/reproduce.py --rows 2500` | 32,500 synthetic outputs agree |
| `python tools/reproduce.py --spark` | After [installing optional Spark dependencies](pyspark.md#reproduce-locally), local integration and decision reuse also pass |

Open `docs/index.html` in a browser for the catalog. Run the builder snippets from the extracted root, where `examples.pipeline` is importable. The optional browser check uses Node.js, Playwright and Chromium. Run `node tests/market.cjs` with Playwright available to Node. Set `CHROMIUM_PATH` for a custom browser. After the [native setup](../README.md#run-it-from-a-clone), run `BRCHECK=./out/brcheck node tests/market.cjs` to compare all nine recorded document results against the native CLI.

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

Use the [installation for your ZIP](#from-a-zip). The default runner checks package identity, every native executable digest, the offline catalog, examples, adapter tests, recorded SQL runs and temporary fixtures. It leaves your generated files intact.

```bash
python tools/fixtures.py replay out/sample
python tools/fixtures.py replay out/companies
python tools/reproduce.py --rows 2500
```

The last command ran here with Python 3.12, and later on a clone with Python 3.11 and 3.13. All 32,500 synthetic rows matched. Replay also prints the number of distinct inputs per rule. Several generators cycle through a few cases: at 2,500 rows, `ibge` and `cnab240` hold 8 distinct inputs each, `password_policy` 36 and `left_join` 105. Replay checks output length, order, values and file digests in batches. A checksum can reveal an accidental edit relative to a trusted manifest. It cannot authenticate the manifest itself. The generator and implementation may share a mistaken assumption. Read the [independent SQL check](../tests/guards.py) and [document reference](../tests/check.py) alongside the examples.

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

The default suite never starts a database server or a 100-million-row job. Use a scratch directory and run large jobs sequentially. The scripts below expect executables under `out/`. Either run `./lab build` with the pinned toolchain or use the installed v0.8.0 wheel as follows. This benchmark-only recipe uses internal helpers and refuses to replace a different build.

```bash
python - <<'PYTHON'
from pathlib import Path
from shutil import copy2
from brdocs import RULES, _bundled

folder = Path("out")
folder.mkdir(exist_ok=True)
for name, digest in {(r["executable"], r["sha256"]) for r in RULES.values()}:
    src = _bundled(name, digest)
    dst = folder / name
    if dst.exists():
        if dst.read_bytes() != src.read_bytes():
            raise SystemExit(f"Different build at {dst}")
    else:
        copy2(src, dst)
    print(dst)
PYTHON
```

| Scenario | Input generator and command |
| --- | --- |
| Native bank screening | [C stream and checker](../benchmarks/bank_stream.c) called by [bank.py](../benchmarks/bank.py). Run `python3 benchmarks/bank.py` with GCC available. |
| Mega-Sena | [mega.py](../benchmarks/mega.py) builds a balanced pool of ticket sizes and hit counts. Run `python3 benchmarks/mega.py` after preparing the executables. |
| CPF and CNPJ | [Native and Python recipes](../benchmarks/README.md) give the seeds, batch sizes and repetition counts. |
| Local Spark, pandas, PostgreSQL, Python libraries and HTTP | [Pipeline recipes](../benchmarks/pipeline.md#reproduce) include dependencies, smaller runs, local services and larger repeated pools. |

## 5. Repeat the installation audit

The following two test scripts were added to [main](https://github.com/esdrasrocha/rattleblocks) after the release. Run these commands from a reviewed copy of main. The archive check needs only Python with venv and pip on a supported host. It verifies the demo ZIP digest, creates a temporary directory with spaces in its name and performs nine checks in a fresh environment with pip indexes and cache disabled.

```bash
python3 tests/archive.py /path/to/rattleblocks-0.8.0-demo.zip
```

Compare the output to the [recorded report](../benchmarks/v0.8.0/archive.json). With the wheel installed in your active environment, run `python tests/guides.py` to execute the Python examples in the README and Markdown guides. Add `--spark` after [installing the optional dependencies](pyspark.md#reproduce-locally). Review the code blocks before running them.

## Troubleshooting

- **Unsupported platform or AVX2 missing** · Use the generator or recorded demo. Installation of a matching wheel alone cannot establish CPU support.
- **Checksum or version mismatch** · Recreate a clean environment with the exact release tag and [pinned dependency](../requirements-demo.txt). Check that `PYTHONPATH` does not select another copy.
- **Dataset path already exists** · Pick a fresh directory. Generation refuses to replace earlier runs.
- **Permission denied on a worker** · Ask the platform team whether the runtime permits native subprocesses. Keep platform controls intact.
