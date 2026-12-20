![RattleBlocks · One rule, many pipelines](docs/banner.svg)

# RattleBlocks

**[Try the live demo](https://esdrasrocha.github.io/rattleblocks/#join)** · [Run it from a clone](#run-it-from-a-clone) · [Browse 13 rules](docs/catalog.md) · [What is proved](#what-is-proved-and-what-is-only-tested) · [Known limits](#known-limits)

RattleBlocks is an experiment in writing a data rule once and reusing it across pipelines. Each of its 13 rules is a small function in [Rattle](https://github.com/anthropics/rattle) whose contract is checked against a written specification when the code is built. Python and PySpark call the compiled result. The rules cover CPF and CNPJ check digits, other Brazilian and global identifiers, left-join row counts, cent allocation and a delivery reconciliation check.

> **Independent research experiment.** The proofs cover specific calculations, not the pipeline around them. Use synthetic data. No production certification, registry lookups or endorsement from Anthropic or Brazilian authorities.

**Three orders. R$230 in sales. How did the report reach R$380?** Customer A appears twice in the lookup table, so the join repeats both of A's orders. Remove the entire lookup table and the total returns to R$230, even though no order has a customer. [Change the matches](https://esdrasrocha.github.io/rattleblocks/#join) to see why row count and customer coverage need separate checks.

## Run it from a clone

You need Linux x86-64 with AVX2, Git, Python 3.10 or newer with `venv`, and permission to run native executables. The Rattle compiler is not required. These commands were run on a fresh clone with Python 3.11, 3.12 and 3.13.

```bash
git clone https://github.com/esdrasrocha/rattleblocks.git
cd rattleblocks
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-demo.txt
python -m rattleblocks doctor
python examples/pipeline.py
python tools/reproduce.py
```

| Command | What you should see |
| --- | --- |
| `python -m rattleblocks doctor` | `OK · 5 native files · IBGE snapshot · CPF and left join examples` |
| `python examples/pipeline.py` | Two discrepancies, `Mon CENTS -1` and `Tue CENTS 1`, then `Corrected delivery passed`. Both are intentional. |
| `python tools/reproduce.py` | A last line reading `PASS v0.8.0 · 13 rules · 105 rows per rule` |

[requirements-demo.txt](requirements-demo.txt) installs one file, the v0.8.0 wheel from this repository's GitHub release. pip rejects the download unless its SHA-256 matches the pinned value. The wheel carries the five compiled executables and has no other dependencies. Its file name still uses the original package name `rattle_br_docs`. Import `rattleblocks` in new code.

The `main` branch holds newer guides and tests than the v0.8.0 tag, with the same rules. `tools/reproduce.py` stops if the checkout and the installed wheel describe different rules.

The executables do not run on macOS, Windows or ARM. Use the [browser demo](https://esdrasrocha.github.io/rattleblocks/#join) there. WSL 2 on an x86-64 PC is a Linux environment, but nobody has tested it. For larger samples, the optional PySpark run and the fixture generator, see [all test commands](docs/reproduce.md).

## Try it in Python

```python
from rattleblocks import audit_join, validate_many

assert validate_many("cpf", ["100.000.987-44", "10000098745", None]) == [True, False, None]
assert validate_many("cnpj", ["12.ABC.345/01DE-35", "11222333000181"]) == [True, True]

a, b = audit_join([(2, 2), (1, 0)])
assert a.projected_rows + b.projected_rows == 5
assert b.unmatched_rows == 1
```

All 13 rules run from Python and 12 have a PySpark adapter. `python examples/cases.py` runs one example per rule.

## What is proved, and what is only tested

A contract says that a Rattle function returns exactly what its specification says, for every input the contract covers. The rules differ in where that contract starts.

| The contract starts at | Rules | What it states |
| --- | --- | --- |
| The input text | `cpf`, `cnpj` | Trimming, masks, the accepted alphabet, repeated-digit rejection, both check digits, the formatting round trip and the returned `VALID` or `INVALID` |
| Values already parsed | `nfe`, `ibge`, `cnab240`, `gtin`, `isbn13`, `bank_pf`, `mega_sena` | The arithmetic or comparison on normalized values. A command-line wrapper reads the text first. That wrapper has no contract and is covered by tests only. |
| Counts and amounts the caller supplies | `left_join`, `reconcile`, `allocation`, `password_policy` | Output and unmatched rows per join key, count and cent differences per partition, exact division with the remainder conserved, and a fail-closed decision |

No proof covers any of the following.

- **The adapters.** Python and PySpark prepare the inputs, start the executables and read their answers. Tests cover this path.
- **The command-line wrappers.** They use Rattle's Rust dialect and carry no functional contracts.
- **The match between a specification and the real rule.** Most specifications are written at the same level as the code. A mistake shared by both passes the proof.
- **Your data.** A proved count identity says nothing about whether the counts came from the right snapshot or the right join key.

The tests add evidence of a different kind. A [separately written oracle](tests/check.py) checks 9,030 CPF and CNPJ strings against the executable. [SQLite](tests/guards.py) is compared with the join model. Twenty deliberate defects in the code are [rejected at build time](docs/verification.md#break-it-on-purpose). Those defects change the implementation and leave the specifications as they are.

## How the proofs were checked

The release executables were built with a prebuilt Rattle compiler published by a third party, [rattleup](https://github.com/mikamika06/rattleup/releases/tag/rattle-3237c1496), and with precomputed proof results for Rattle's own libraries. That build checked this project's own code. Building the whole toolchain from the official source needs about 32 GiB of memory and has not been done for this project. Read the result as checked with a third-party toolchain. The [verification guide](docs/verification.md) lists the assumptions and the rebuild commands.

## Known limits

The input behaviours listed here were observed with the v0.8.0 wheel.

- **Platform.** Linux x86-64 with AVX2 only. Each call starts a native process, so check values in batches.
- **No reuse across releases.** [`can_reuse`](docs/pyspark.md) accepts a stored decision only for the same input bytes, the same policy and the same executable. Every new release therefore recomputes everything. The [reuse experiment](experiments/README.md) shows a way around this for one rule change.
- **Whitespace.** Outer spaces, tabs and form feeds are trimmed. A vertical tab, a non-breaking space or a line break inside a value makes it invalid. Python's `str.strip()` removes more.
- **Malformed text.** A string that cannot be encoded as UTF-8, such as a lone surrogate, raises `UnicodeEncodeError` and stops the whole batch.
- **CNAB 240.** The contract covers the count identity only. Lot numbers are not checked: a file whose lots are numbered 1 and 1, or 5 and 3, passes.
- **GTIN and ISBN.** Arithmetic only. `00000000` is a valid GTIN-8 here.
- **NF-e.** The month must be 01 to 12. The year is not checked, so `00` passes.
- **Reconciliation.** [`reconcile`](docs/pipeline.md) compares one row count and one sum per partition. Two edits that cancel inside the same partition go unnoticed.
- **Generated fixtures.** A row count overstates coverage. Of 2,500 generated rows per rule, `ibge` and `cnab240` hold 8 distinct inputs each, `password_policy` 36 and `left_join` 105. The replay prints the distinct count.
- **Speed.** This is not a performance project. In the [recorded runs](benchmarks/README.md) the C reference was faster than the Rattle executable, and each Spark timing is a single run on one machine.
- **No outside review.** Nobody outside the project has compared the specifications with the official rule texts. The [review of v0.8.0](docs/release-review.md) is the project's own.

## Guides

| I want to… | Start here |
| --- | --- |
| Validate Brazilian records | [CPF, CNPJ, NF-e, IBGE and CNAB 240](docs/catalog.md#brazil) · [Bank checks](docs/banking.md) |
| Guard a join or a delivery | [Join coverage](docs/join.md) · [Delivery check](docs/pipeline.md) · [When a correct count hides a failure](docs/review.md) |
| Use it from PySpark or on a large input | [PySpark and stored decisions](docs/pyspark.md) · [Streaming](docs/streaming.md) |
| See a rule change handled with a proof | [Reuse experiment: CNPJ with letters](experiments/README.md) |
| Repeat the tests | [All test commands](docs/reproduce.md) · [Self-review of v0.8.0](docs/release-review.md) |
| Rebuild the proofs | [Proofs, assumptions and rejected changes](docs/verification.md) |
| See the timings | [C and Python](benchmarks/README.md) · [SQL, HTTP, pandas and Spark](benchmarks/pipeline.md) |

Two rules are demonstrations outside data engineering: [Mega-Sena](docs/mega.md) scoring and a [password policy](docs/password-policy.md). They ship in the v0.8.0 wheel, so they stay in its manifest.

## Start from a ZIP

The **[demo ZIP](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/rattleblocks-0.8.0-demo.zip)** works offline, without Git. It holds the v0.8.0 source and the same wheel. Compare it with the [checksums](https://github.com/esdrasrocha/rattleblocks/releases/download/v0.8.0/SHA256SUMS), extract it and open a terminal in the folder containing `requirements-offline.txt`.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --no-index -r requirements-offline.txt
python -m rattleblocks doctor
python examples/pipeline.py
```

The ZIP keeps the README of the v0.8.0 tag. [Downloaded the source or fixtures instead?](docs/reproduce.md#from-a-zip)

## Why I built it

I'm [Esdras Rocha](https://github.com/esdrasrocha), a data engineer in Brazil. I kept seeing copies of the same business rule in SQL procedures, Python functions and Spark jobs. When one copy changes, which answer should a dashboard trust?

I started with Brazilian check digits. My goal is a shared place where a team can read a rule, inspect the guarantee, pin its version and reuse it across pipelines. [The project story](docs/story.md) explains the first counterexample.

[Propose a synthetic counterexample](https://github.com/esdrasrocha/rattleblocks/issues/new/choose) · [Contribute](CONTRIBUTING.md) · [Roadmap](docs/roadmap.md) · [Changes](CHANGELOG.md) · [MIT for original code](LICENSE)
