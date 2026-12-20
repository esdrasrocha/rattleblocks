![RattleBlocks · One rule, many pipelines](docs/banner.svg)

# RattleBlocks

[Run it from a clone](#run-it-from-a-clone) · [Compile it](#compile-it-with-rattle) · [What is proved](#what-is-proved-and-what-is-only-tested) · [Known limits](#known-limits) · [Reuse experiment](experiments/README.md)

RattleBlocks validates Brazilian CPF and CNPJ numbers, including the CNPJ format with letters. The rule is written once in [Rattle](https://github.com/anthropics/rattle), with a contract that is checked against a written specification when the code is built. Python and PySpark call the compiled executable.

> **Independent research experiment.** The proofs cover the calculation, not the pipeline around it. Use synthetic data. A valid number does not show that a person or company exists. No production certification, registry lookups or endorsement from Anthropic or Brazilian authorities.

## Run it from a clone

You need Linux x86-64 with AVX2, Git, Python 3.10 or newer with `venv`, and permission to run native executables. The Rattle compiler is not required for this part. These commands were run on a fresh clone with Python 3.11, 3.12 and 3.13.

```bash
git clone https://github.com/esdrasrocha/rattleblocks.git
cd rattleblocks
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
python -m rattleblocks doctor
python examples/validate.py
python tools/reproduce.py
```

| Command | What you should see |
| --- | --- |
| `python -m rattleblocks doctor` | `OK · 1 native file · CPF and CNPJ examples` |
| `python examples/validate.py` | One line per sample value, then `CPF and CNPJ examples passed` |
| `python tools/reproduce.py` | A last line reading `PASS v0.9.0 · 2 rules · 105 rows per rule` |

`pip install .` installs the Python package together with [brcheck](python/brdocs/native), the executable that the v0.8.0 release built from the Rattle sources in `digits`, `documents` and `cli`. Those sources have not changed since. pip downloads setuptools to build the package, and the package has no dependencies of its own. It checks the SHA-256 of the executable before each use.

The executable does not run on macOS, Windows or ARM. WSL 2 on an x86-64 PC is a Linux environment, but nobody has tested it.

## Try it in Python

```python
from rattleblocks import iter_validate, validate_many

assert validate_many("cpf", ["100.000.987-44", "10000098745", None]) == [True, False, None]
assert validate_many("cnpj", ["12.ABC.345/01DE-35", "11222333000181"]) == [True, True]

# A large input can be checked as a stream, one batch at a time.
stream = iter_validate("cnpj", iter(["12ABC34501DE35", "12ABC34501DE36"]), batch_size=10_000)
assert list(stream) == [True, False]
```

Keep identifiers as strings so leading zeros survive. `None` stays `None`. In PySpark, [add_validation](docs/pyspark.md) adds three columns: the decision, the identifier of the executable that made it and the identifier of the rule.

## Compile it with Rattle

The Rattle code lives in three folders: [digits](digits/src/lib.rt) holds the check-digit arithmetic, [documents](documents/src/lib.rt) holds the parser, the `Cpf` and `Cnpj` types and the verdict, and [cli](cli/src/main.rt) is the command-line wrapper. Building them checks every contract and writes `out/brcheck`.

```bash
./setup-community --trust-community-build
source ./out-env.sh
./lab test
```

`./lab test` compiles the three crates, runs 9,030 reference cases against the fresh executable and reports whether it is byte-identical to the one in `python/brdocs/native`. `./lab negative` applies six deliberate defects and expects the build to refuse each one.

Plan for 16 GiB of memory and about 20 GB of disk. The setup script downloads a prebuilt compiler published by a third party, so read the [verification guide](docs/verification.md) before you run it. The shipped executable was built this way. The clone commands above need none of it.

## What is proved, and what is only tested

A contract says that a Rattle function returns exactly what its [specification](documents/specs/Lib.antt) says, for every input the contract covers.

| Part | What the contract states |
| --- | --- |
| Arithmetic | Each pair of check digits agrees with the [explicit weight rows](digits/specs/Lib.antt). |
| Text and masks | The parser trims the text, checks the exact length and punctuation, and normalizes each character. |
| Decision | A value is accepted exactly when it meets the alphabet, repetition and check-digit rules. Every other input is refused. |
| Types | A `Cpf` or `Cnpj` value can only be built from valid input, so later code can reuse it without checking again. |
| Formatting | Parsing the canonical mask recovers the original values, leading zeros included. |
| Verdict | The returned bytes are exactly `VALID` or `INVALID`. |

No proof covers any of the following.

- **The command-line wrapper.** It reads lines and prints verdicts in Rattle's Rust dialect, without functional contracts.
- **The adapters.** Python and PySpark prepare the inputs, start the executable and read its answers.
- **The match between the specification and the official rule.** The specification follows the [Receita Federal manual](https://www.gov.br/receitafederal/pt-br/centrais-de-conteudo/publicacoes/documentos-tecnicos/cnpj/manual-dv-cnpj.pdf) for CNPJ and the [Treasury protocol](https://cdn.tesouro.gov.br/sistemas-internos/apex/producao/sistemas/thot/arquivos/publicacoes/31906_1049829/Protocolo_arrecadacao_GRU.pdf?v=3983#page=8) for CPF. A mistake shared by the specification and the code passes the proof.
- **Your data.** The rule says whether a text is well formed. It says nothing about who holds the number.

The tests add evidence of a different kind. A [separately written oracle](tests/check.py) checks 9,030 CPF and CNPJ strings against the executable. A [C program](benchmarks/reference.c) and a [Python function](benchmarks/reference.py) written for comparison give the same answers on those strings. Six deliberate defects in the code are [refused at build time](docs/verification.md#break-it-on-purpose).

## How the proofs were checked

The shipped executable was built with a prebuilt Rattle compiler published by a third party, [rattleup](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496), and with precomputed proof results for Rattle's own libraries. That build checked this project's own code. Building the whole toolchain from the official source needs about 32 GiB of memory and has not been done for this project. Read the result as checked with a third-party toolchain. The [verification guide](docs/verification.md) lists the assumptions and the rebuild commands.

## Known limits

The input behaviours listed here were observed with the shipped executable.

- **Platform.** Linux x86-64 with AVX2 only. Each call starts a native process, so check values in batches.
- **No reuse across versions.** [can_reuse](docs/pyspark.md) accepts a stored decision only for the same input bytes, the same rule identifier and the same executable. The [reuse experiment](experiments/README.md) shows a way around this for one rule change.
- **Whitespace.** Outer spaces, tabs and form feeds are trimmed. A vertical tab, a non-breaking space or a line break inside a value makes it invalid. Python's `str.strip()` removes more.
- **Malformed text.** A string that cannot be encoded as UTF-8, such as a lone surrogate, raises `UnicodeEncodeError` and stops the whole batch.
- **Speed.** This is not a performance project. In the [recorded runs](benchmarks/README.md) the C reference was faster than the Rattle executable.
- **No outside review.** Nobody outside the project has compared the specification with the official rule texts.

## Guides

| I want to… | Start here |
| --- | --- |
| Rebuild the executable and read the proofs | [Proofs, assumptions and rejected changes](docs/verification.md) |
| Use it from PySpark | [PySpark and stored decisions](docs/pyspark.md) |
| See a rule change handled with a proof | [Reuse experiment: CNPJ with letters](experiments/README.md) |
| See the timings | [C, Rattle and Python](benchmarks/README.md) |

Versions up to v0.8.0 carried eleven more rules, from NF-e keys to join checks. They remain under the [v0.8.0 tag](https://github.com/esdrasrocha/rattleblocks/tree/v0.8.0).

## Why I built it

I'm [Esdras Rocha](https://github.com/esdrasrocha), a data engineer in Brazil. I kept seeing copies of the same business rule in SQL procedures, Python functions and Spark jobs. When one copy changes, which answer should a dashboard trust?

I started with Brazilian check digits. My goal is a shared place where a team can read a rule, inspect the guarantee, pin its version and reuse it across pipelines.

[Propose a synthetic counterexample](https://github.com/esdrasrocha/rattleblocks/issues/new/choose) · [Contribute](CONTRIBUTING.md) · [Changes](CHANGELOG.md) · [MIT for original code](LICENSE)
